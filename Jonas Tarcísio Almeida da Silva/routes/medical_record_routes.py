from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database import db
from models.medical_record import MedicalRecord
from models.patient import Patient
from models.professional import Professional
from models.audit_log import AuditLog
from datetime import datetime

medical_record_bp = Blueprint('medical_records', __name__)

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

@medical_record_bp.route('', methods=['GET'])
@jwt_required()
def get_medical_records():
    """Lista todos os prontuários com paginação e filtros"""
    try:
        # Parâmetros de paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('page', 10, type=int)
        
        # Filtros
        patient_id = request.args.get('patient_id', type=int)
        professional_id = request.args.get('professional_id', type=int)
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        # Query base
        query = MedicalRecord.query
        
        # Aplicar filtros
        if patient_id:
            query = query.filter(MedicalRecord.patient_id == patient_id)
        if professional_id:
            query = query.filter(MedicalRecord.professional_id == professional_id)
        if date_from:
            query = query.filter(MedicalRecord.created_at >= datetime.strptime(date_from, '%Y-%m-%d'))
        if date_to:
            query = query.filter(MedicalRecord.created_at <= datetime.strptime(date_to, '%Y-%m-%d'))
        
        # Ordenar por data de criação
        query = query.order_by(MedicalRecord.created_at.desc())
        
        # Paginação manual (compatível com SQLAlchemy 2.0+)
        total = query.count()
        offset = (page - 1) * per_page
        medical_records = query.offset(offset).limit(per_page).all()
        
        # Calcular informações de paginação
        total_pages = (total + per_page - 1) // per_page
        has_next = page < total_pages
        has_prev = page > 1
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'list_medical_records', 'medical_record', None, True)
        
        return jsonify({
            'medical_records': [record.to_dict() for record in medical_records],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': total_pages,
                'has_next': has_next,
                'has_prev': has_prev
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'list_medical_records', 'medical_record', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@medical_record_bp.route('/<int:record_id>', methods=['GET'])
@jwt_required()
def get_medical_record(record_id):
    """Obtém detalhes de um prontuário específico"""
    try:
        medical_record = MedicalRecord.query.get_or_404(record_id)
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_medical_record', 'medical_record', record_id, True)
        
        return jsonify({
            'medical_record': medical_record.to_dict()
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_medical_record', 'medical_record', record_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@medical_record_bp.route('', methods=['POST'])
@jwt_required()
def create_medical_record():
    """Cria um novo prontuário"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Validações obrigatórias
        required_fields = ['patient_id', 'professional_id', 'chief_complaint']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Campo obrigatório: {field}'}), 400
        
        # Verificar se paciente existe
        patient = Patient.query.get(data['patient_id'])
        if not patient:
            return jsonify({'error': 'Paciente não encontrado'}), 404
        
        # Verificar se profissional existe
        professional = Professional.query.get(data['professional_id'])
        if not professional:
            return jsonify({'error': 'Profissional não encontrado'}), 404
        
        # Criar prontuário
        medical_record = MedicalRecord(
            patient_id=data['patient_id'],
            professional_id=data['professional_id'],
            appointment_id=data.get('appointment_id'),
            chief_complaint=data['chief_complaint'],
            history_of_present_illness=data.get('history_of_present_illness'),
            past_medical_history=data.get('past_medical_history'),
            family_history=data.get('family_history'),
            social_history=data.get('social_history'),
            vital_signs=data.get('vital_signs'),
            physical_examination=data.get('physical_examination'),
            laboratory_results=data.get('laboratory_results'),
            imaging_results=data.get('imaging_results'),
            diagnosis=data.get('diagnosis'),
            differential_diagnosis=data.get('differential_diagnosis'),
            treatment_plan=data.get('treatment_plan'),
            medications_prescribed=data.get('medications_prescribed'),
            clinical_evolution=data.get('clinical_evolution'),
            complications=data.get('complications'),
            follow_up_plan=data.get('follow_up_plan'),
            is_confidential=data.get('is_confidential', True),
            access_level=data.get('access_level', 'restricted')
        )
        
        db.session.add(medical_record)
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'create_medical_record', 'medical_record', medical_record.id, True)
        
        return jsonify({
            'message': 'Prontuário criado com sucesso',
            'medical_record': medical_record.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'create_medical_record', 'medical_record', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@medical_record_bp.route('/<int:record_id>', methods=['PUT'])
@jwt_required()
def update_medical_record(record_id):
    """Atualiza um prontuário"""
    try:
        medical_record = MedicalRecord.query.get_or_404(record_id)
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Campos que podem ser atualizados
        updatable_fields = [
            'chief_complaint', 'history_of_present_illness', 'past_medical_history',
            'family_history', 'social_history', 'vital_signs', 'physical_examination',
            'laboratory_results', 'imaging_results', 'diagnosis', 'differential_diagnosis',
            'treatment_plan', 'medications_prescribed', 'clinical_evolution',
            'complications', 'follow_up_plan', 'is_confidential', 'access_level'
        ]
        
        # Atualizar campos
        for field in updatable_fields:
            if field in data:
                setattr(medical_record, field, data[field])
        
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'update_medical_record', 'medical_record', record_id, True)
        
        return jsonify({
            'message': 'Prontuário atualizado com sucesso',
            'medical_record': medical_record.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'update_medical_record', 'medical_record', record_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@medical_record_bp.route('/<int:record_id>', methods=['DELETE'])
@jwt_required()
def delete_medical_record(record_id):
    """Desativa um prontuário (soft delete)"""
    try:
        medical_record = MedicalRecord.query.get_or_404(record_id)
        
        # Soft delete - apenas desativa
        medical_record.is_active = False
        
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'delete_medical_record', 'medical_record', record_id, True)
        
        return jsonify({
            'message': 'Prontuário desativado com sucesso'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'delete_medical_record', 'medical_record', record_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@medical_record_bp.route('/patient/<int:patient_id>', methods=['GET'])
@jwt_required()
def get_patient_medical_records(patient_id):
    """Lista prontuários de um paciente específico"""
    try:
        patient = Patient.query.get_or_404(patient_id)
        
        # Parâmetros de paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        # Query base
        query = MedicalRecord.query.filter_by(patient_id=patient_id)
        
        # Ordenar por data de criação
        query = query.order_by(MedicalRecord.created_at.desc())
        
        # Paginação manual (compatível com SQLAlchemy 2.0+)
        total = query.count()
        offset = (page - 1) * per_page
        medical_records = query.offset(offset).limit(per_page).all()
        
        # Calcular informações de paginação
        total_pages = (total + per_page - 1) // per_page
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_patient_medical_records', 'medical_record', patient_id, True)
        
        return jsonify({
            'patient': patient.name,
            'medical_records': [record.to_dict() for record in medical_records],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': total_pages
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_patient_medical_records', 'medical_record', patient_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@medical_record_bp.route('/search', methods=['GET'])
@jwt_required()
def search_medical_records():
    """Busca prontuários por diferentes critérios"""
    try:
        query = request.args.get('q', '')
        search_type = request.args.get('type', 'diagnosis')  # diagnosis, symptoms, treatment
        
        if not query:
            return jsonify({'error': 'Termo de busca não fornecido'}), 400
        
        # Query base
        records_query = MedicalRecord.query
        
        # Aplicar filtro de busca
        if search_type == 'diagnosis':
            records_query = records_query.filter(MedicalRecord.diagnosis.ilike(f'%{query}%'))
        elif search_type == 'symptoms':
            records_query = records_query.filter(MedicalRecord.chief_complaint.ilike(f'%{query}%'))
        elif search_type == 'treatment':
            records_query = records_query.filter(MedicalRecord.treatment_plan.ilike(f'%{query}%'))
        else:
            records_query = records_query.filter(
                MedicalRecord.diagnosis.ilike(f'%{query}%') |
                MedicalRecord.chief_complaint.ilike(f'%{query}%') |
                MedicalRecord.treatment_plan.ilike(f'%{query}%')
            )
        
        # Limitar resultados
        medical_records = records_query.limit(20).all()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'search_medical_records', 'medical_record', None, True)
        
        return jsonify({
            'medical_records': [record.to_dict() for record in medical_records],
            'total_found': len(medical_records)
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'search_medical_records', 'medical_record', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500 