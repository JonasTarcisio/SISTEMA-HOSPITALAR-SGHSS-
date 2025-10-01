from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database import db
from models.hospital_bed import HospitalBed
from models.patient import Patient
from models.audit_log import AuditLog
from datetime import datetime, timedelta
import json

hospital_bed_bp = Blueprint('hospital_beds', __name__)

def log_audit(user_id, user_type, username, action, resource_type=None, resource_id=None, is_successful=True, error_message=None):
    """Função para registrar logs de auditoria"""
    try:
        audit_log = AuditLog(
            user_id=user_id,
            user_type=user_type,
            username=username,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent'),
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            is_successful=is_successful,
            error_message=error_message,
            session_id=request.headers.get('X-Session-ID'),
            request_id=request.headers.get('X-Request-ID'),
            lgpd_compliant=True,
            data_category='health',
            retention_period=2555  # 7 anos
        )
        db.session.add(audit_log)
        db.session.commit()
    except Exception as e:
        print(f"Erro ao registrar log de auditoria: {e}")

@hospital_bed_bp.route('', methods=['GET'])
@jwt_required()
def get_hospital_beds():
    """Lista todos os leitos com paginação e filtros"""
    try:
        # Parâmetros de paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        # Filtros
        bed_type = request.args.get('bed_type')
        specialty = request.args.get('specialty')
        status = request.args.get('status')
        floor = request.args.get('floor')
        wing = request.args.get('wing')
        
        # Query base
        query = HospitalBed.query
        
        # Aplicar filtros
        if bed_type:
            query = query.filter(HospitalBed.bed_type == bed_type)
        if specialty:
            query = query.filter(HospitalBed.specialty.ilike(f'%{specialty}%'))
        if status:
            query = query.filter(HospitalBed.status == status)
        if floor:
            query = query.filter(HospitalBed.floor == floor)
        if wing:
            query = query.filter(HospitalBed.wing == wing)
        
        # Ordenar por número do leito
        query = query.order_by(HospitalBed.bed_number)
        
        # Paginação
        hospital_beds = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'list_hospital_beds', 'hospital_bed', None, True)
        
        return jsonify({
            'hospital_beds': [bed.to_dict() for bed in hospital_beds.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': hospital_beds.total,
                'pages': hospital_beds.pages,
                'has_next': hospital_beds.has_next,
                'has_prev': hospital_beds.has_prev
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'list_hospital_beds', 'hospital_bed', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@hospital_bed_bp.route('/<int:bed_id>', methods=['GET'])
@jwt_required()
def get_hospital_bed(bed_id):
    """Obtém detalhes de um leito específico"""
    try:
        hospital_bed = HospitalBed.query.get_or_404(bed_id)
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_hospital_bed', 'hospital_bed', bed_id, True)
        
        return jsonify({
            'hospital_bed': hospital_bed.to_dict(),
            'occupation_days': hospital_bed.calculate_occupation_days()
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_hospital_bed', 'hospital_bed', bed_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@hospital_bed_bp.route('', methods=['POST'])
@jwt_required()
def create_hospital_bed():
    """Cria um novo leito"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Validações obrigatórias
        required_fields = ['bed_number', 'room_number', 'floor', 'wing', 'bed_type']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Campo obrigatório: {field}'}), 400
        
        # Verificar se número do leito já existe
        existing_bed = HospitalBed.query.filter_by(bed_number=data['bed_number']).first()
        if existing_bed:
            return jsonify({'error': 'Número do leito já existe'}), 409
        
        # Converter equipment de lista para JSON string
        equipment = data.get('equipment', '')
        if isinstance(equipment, list):
            equipment = json.dumps(equipment, ensure_ascii=False)
        
        # Criar leito
        hospital_bed = HospitalBed(
            bed_number=data['bed_number'],
            room_number=data['room_number'],
            floor=data['floor'],
            wing=data['wing'],
            bed_type=data['bed_type'],
            specialty=data.get('specialty'),
            equipment=equipment,
            status=data.get('status', 'available'),
            daily_rate=data.get('daily_rate'),
            insurance_coverage=data.get('insurance_coverage', False)
        )
        
        db.session.add(hospital_bed)
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'create_hospital_bed', 'hospital_bed', hospital_bed.id, True)
        
        return jsonify({
            'message': 'Leito criado com sucesso',
            'hospital_bed': hospital_bed.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'create_hospital_bed', 'hospital_bed', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@hospital_bed_bp.route('/<int:bed_id>', methods=['PUT'])
@jwt_required()
def update_hospital_bed(bed_id):
    """Atualiza um leito"""
    try:
        hospital_bed = HospitalBed.query.get_or_404(bed_id)
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Campos que podem ser atualizados
        updatable_fields = [
            'room_number', 'floor', 'wing', 'bed_type', 'specialty', 'equipment',
            'daily_rate', 'insurance_coverage', 'maintenance_notes'
        ]
        
        # Atualizar campos
        for field in updatable_fields:
            if field in data:
                if field == 'equipment' and isinstance(data[field], list):
                    # Converter equipment de lista para JSON string
                    setattr(hospital_bed, field, json.dumps(data[field], ensure_ascii=False))
                else:
                    setattr(hospital_bed, field, data[field])
        
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'update_hospital_bed', 'hospital_bed', bed_id, True)
        
        return jsonify({
            'message': 'Leito atualizado com sucesso',
            'hospital_bed': hospital_bed.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'update_hospital_bed', 'hospital_bed', bed_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@hospital_bed_bp.route('/<int:bed_id>/admit', methods=['POST'])
@jwt_required()
def admit_patient(bed_id):
    """Admite um paciente em um leito"""
    try:
        hospital_bed = HospitalBed.query.get_or_404(bed_id)
        data = request.get_json()
        
        if not data or 'patient_id' not in data:
            return jsonify({'error': 'ID do paciente é obrigatório'}), 400
        
        # Verificar se leito está disponível
        if not hospital_bed.is_available():
            return jsonify({'error': 'Leito não está disponível'}), 409
        
        # Verificar se paciente existe
        patient = Patient.query.get(data['patient_id'])
        if not patient:
            return jsonify({'error': 'Paciente não encontrado'}), 404
        
        # Verificar se paciente já está internado em outro leito
        existing_admission = HospitalBed.query.filter_by(
            current_patient_id=data['patient_id'],
            status='occupied'
        ).first()
        if existing_admission:
            return jsonify({'error': 'Paciente já está internado em outro leito'}), 409
        
        # Admitir paciente
        hospital_bed.current_patient_id = data['patient_id']
        hospital_bed.status = 'occupied'
        hospital_bed.admission_date = datetime.now()
        hospital_bed.expected_discharge_date = datetime.now() + timedelta(days=data.get('expected_days', 7))
        
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'admit_patient', 'hospital_bed', bed_id, True)
        
        return jsonify({
            'message': 'Paciente admitido com sucesso',
            'hospital_bed': hospital_bed.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'admit_patient', 'hospital_bed', bed_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@hospital_bed_bp.route('/<int:bed_id>/discharge', methods=['POST'])
@jwt_required()
def discharge_patient(bed_id):
    """Alta um paciente de um leito"""
    try:
        hospital_bed = HospitalBed.query.get_or_404(bed_id)
        
        # Verificar se leito está ocupado
        if not hospital_bed.is_occupied():
            return jsonify({'error': 'Leito não está ocupado'}), 409
        
        # Dar alta ao paciente
        hospital_bed.actual_discharge_date = datetime.now()
        hospital_bed.status = 'available'
        hospital_bed.current_patient_id = None
        
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'discharge_patient', 'hospital_bed', bed_id, True)
        
        return jsonify({
            'message': 'Paciente dado alta com sucesso',
            'hospital_bed': hospital_bed.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'discharge_patient', 'hospital_bed', bed_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@hospital_bed_bp.route('/<int:bed_id>/maintenance', methods=['POST'])
@jwt_required()
def schedule_maintenance(bed_id):
    """Agenda manutenção para um leito"""
    try:
        hospital_bed = HospitalBed.query.get_or_404(bed_id)
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Verificar se leito está disponível
        if not hospital_bed.is_available():
            return jsonify({'error': 'Leito não está disponível para manutenção'}), 409
        
        # Agendar manutenção
        hospital_bed.status = 'maintenance'
        hospital_bed.last_maintenance_date = datetime.now()
        hospital_bed.next_maintenance_date = datetime.now() + timedelta(days=data.get('maintenance_days', 1))
        hospital_bed.maintenance_notes = data.get('maintenance_notes', 'Manutenção agendada')
        
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'schedule_maintenance', 'hospital_bed', bed_id, True)
        
        return jsonify({
            'message': 'Manutenção agendada com sucesso',
            'hospital_bed': hospital_bed.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'schedule_maintenance', 'hospital_bed', bed_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@hospital_bed_bp.route('/available', methods=['GET'])
@jwt_required()
def get_available_beds():
    """Lista leitos disponíveis"""
    try:
        # Filtros
        bed_type = request.args.get('bed_type')
        specialty = request.args.get('specialty')
        
        # Query base
        query = HospitalBed.query.filter_by(status='available')
        
        # Aplicar filtros
        if bed_type:
            query = query.filter(HospitalBed.bed_type == bed_type)
        if specialty:
            query = query.filter(HospitalBed.specialty.ilike(f'%{specialty}%'))
        
        # Ordenar por número do leito
        available_beds = query.order_by(HospitalBed.bed_number).all()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_available_beds', 'hospital_bed', None, True)
        
        return jsonify({
            'available_beds': [bed.to_dict() for bed in available_beds],
            'total_available': len(available_beds)
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_available_beds', 'hospital_bed', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@hospital_bed_bp.route('/occupied', methods=['GET'])
@jwt_required()
def get_occupied_beds():
    """Lista leitos ocupados"""
    try:
        # Query base
        query = HospitalBed.query.filter_by(status='occupied')
        
        # Ordenar por data de admissão
        occupied_beds = query.order_by(HospitalBed.admission_date.desc()).all()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_occupied_beds', 'hospital_bed', None, True)
        
        return jsonify({
            'occupied_beds': [bed.to_dict() for bed in occupied_beds],
            'total_occupied': len(occupied_beds)
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_occupied_beds', 'hospital_bed', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@hospital_bed_bp.route('/statistics', methods=['GET'])
@jwt_required()
def get_bed_statistics():
    """Obtém estatísticas dos leitos"""
    try:
        # Contar leitos por status
        total_beds = HospitalBed.query.count()
        available_beds = HospitalBed.query.filter_by(status='available').count()
        occupied_beds = HospitalBed.query.filter_by(status='occupied').count()
        maintenance_beds = HospitalBed.query.filter_by(status='maintenance').count()
        
        # Contar leitos por tipo
        bed_types = db.session.query(
            HospitalBed.bed_type,
            db.func.count(HospitalBed.id)
        ).group_by(HospitalBed.bed_type).all()
        
        # Calcular taxa de ocupação
        occupancy_rate = (occupied_beds / total_beds * 100) if total_beds > 0 else 0
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_bed_statistics', 'hospital_bed', None, True)
        
        return jsonify({
            'statistics': {
                'total_beds': total_beds,
                'available_beds': available_beds,
                'occupied_beds': occupied_beds,
                'maintenance_beds': maintenance_beds,
                'occupancy_rate': round(occupancy_rate, 2),
                'bed_types': dict(bed_types)
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_bed_statistics', 'hospital_bed', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500 