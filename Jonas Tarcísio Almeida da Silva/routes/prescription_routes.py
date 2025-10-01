from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database import db
from models.prescription import Prescription
from models.patient import Patient
from models.professional import Professional
from models.audit_log import AuditLog
from datetime import datetime, timedelta
import hashlib
import json

prescription_bp = Blueprint('prescriptions', __name__)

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

def generate_digital_signature(prescription_data):
    """Gera assinatura digital para prescrição"""
    try:
        # Criar string com dados da prescrição
        medications = prescription_data.get('medications', '')
        if isinstance(medications, list):
            medications = str(medications)
        
        signature_string = f"{prescription_data['patient_id']}{prescription_data['professional_id']}{prescription_data['prescription_date']}{medications}"
        
        # Gerar hash SHA-256
        signature_hash = hashlib.sha256(signature_string.encode()).hexdigest()
        
        return signature_hash
    except Exception as e:
        print(f"Erro ao gerar assinatura digital: {e}")
        return None

@prescription_bp.route('', methods=['GET'])
@jwt_required()
def get_prescriptions():
    """Lista todas as prescrições com paginação e filtros"""
    try:
        # Parâmetros de paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        # Filtros
        patient_id = request.args.get('patient_id', type=int)
        professional_id = request.args.get('professional_id', type=int)
        prescription_type = request.args.get('prescription_type')
        status = request.args.get('status')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        # Query base
        query = Prescription.query
        
        # Aplicar filtros
        if patient_id:
            query = query.filter(Prescription.patient_id == patient_id)
        if professional_id:
            query = query.filter(Prescription.professional_id == professional_id)
        if prescription_type:
            query = query.filter(Prescription.prescription_type == prescription_type)
        if status:
            query = query.filter(Prescription.status == status)
        if date_from:
            query = query.filter(Prescription.prescription_date >= datetime.strptime(date_from, '%Y-%m-%d'))
        if date_to:
            query = query.filter(Prescription.prescription_date <= datetime.strptime(date_to, '%Y-%m-%d'))
        
        # Ordenar por data de prescrição
        query = query.order_by(Prescription.prescription_date.desc())
        
        # Paginação manual (compatível com SQLAlchemy 2.0+)
        total = query.count()
        offset = (page - 1) * per_page
        prescriptions = query.offset(offset).limit(per_page).all()
        
        # Calcular informações de paginação
        total_pages = (total + per_page - 1) // per_page
        has_next = page < total_pages
        has_prev = page > 1
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'list_prescriptions', 'prescription', None, True)
        
        return jsonify({
            'prescriptions': [prescription.to_dict() for prescription in prescriptions],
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
        log_audit(None, None, None, 'list_prescriptions', 'prescription', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@prescription_bp.route('/<int:prescription_id>', methods=['GET'])
@jwt_required()
def get_prescription(prescription_id):
    """Obtém detalhes de uma prescrição específica"""
    try:
        prescription = Prescription.query.get_or_404(prescription_id)
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_prescription', 'prescription', prescription_id, True)
        
        return jsonify({
            'prescription': prescription.to_dict(),
            'is_valid': prescription.is_valid(),
            'is_expired': prescription.is_expired()
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_prescription', 'prescription', prescription_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@prescription_bp.route('', methods=['POST'])
@jwt_required()
def create_prescription():
    """Cria uma nova prescrição"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Validações obrigatórias
        required_fields = ['patient_id', 'professional_id', 'prescription_type']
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
        
        # Definir data de prescrição
        prescription_date = datetime.now()
        
        # Definir data de validade (padrão: 30 dias)
        validity_days = data.get('validity_days', 30)
        if 'validity_date' in data:
            try:
                # Se validity_date for fornecida, calcular validity_days
                validity_date = datetime.strptime(data['validity_date'], '%Y-%m-%d')
                validity_days = (validity_date - prescription_date).days
            except ValueError:
                return jsonify({'error': 'Formato de data inválido para validity_date'}), 400
        
        valid_until = prescription_date + timedelta(days=validity_days)
        
        # Converter listas para JSON strings
        
        # Processar medications
        medications = data.get('medications', '')
        if isinstance(medications, list):
            medications = json.dumps(medications, ensure_ascii=False)
        
        # Processar exams_requested (mapear de 'exams' se existir)
        exams_requested = data.get('exams_requested', '')
        if 'exams' in data and isinstance(data['exams'], list):
            exams_requested = json.dumps(data['exams'], ensure_ascii=False)
        elif isinstance(exams_requested, list):
            exams_requested = json.dumps(exams_requested, ensure_ascii=False)
        
        # Processar procedures
        procedures = data.get('procedures', '')
        if isinstance(procedures, list):
            procedures = json.dumps(procedures, ensure_ascii=False)
        
        # Mapear campos adicionais do Postman
        notes = data.get('notes', '')
        if notes and not data.get('observations'):
            data['observations'] = notes
        
        # Gerar assinatura digital
        digital_signature_hash = generate_digital_signature({
            'patient_id': data['patient_id'],
            'professional_id': data['professional_id'],
            'prescription_date': prescription_date.isoformat(),
            'medications': medications
        })
        
        # Criar prescrição
        prescription = Prescription(
            patient_id=data['patient_id'],
            professional_id=data['professional_id'],
            appointment_id=data.get('appointment_id'),
            prescription_type=data['prescription_type'],
            prescription_date=prescription_date,
            valid_until=valid_until,
            medications=medications,
            dosage_instructions=data.get('dosage_instructions'),
            administration_route=data.get('administration_route'),
            frequency=data.get('frequency'),
            duration=data.get('duration'),
            exams_requested=exams_requested,
            exam_instructions=data.get('exam_instructions'),
            procedures=procedures,
            procedure_instructions=data.get('procedure_instructions'),
            observations=data.get('observations'),
            contraindications=data.get('contraindications'),
            side_effects=data.get('side_effects'),
            status=data.get('status', 'active'),
            is_digital_signature=True,
            digital_signature_hash=digital_signature_hash
        )
        
        db.session.add(prescription)
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'create_prescription', 'prescription', prescription.id, True)
        
        return jsonify({
            'message': 'Prescrição criada com sucesso',
            'prescription': prescription.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'create_prescription', 'prescription', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@prescription_bp.route('/<int:prescription_id>', methods=['PUT'])
@jwt_required()
def update_prescription(prescription_id):
    """Atualiza uma prescrição"""
    try:
        prescription = Prescription.query.get_or_404(prescription_id)
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Verificar se pode ser editada
        if prescription.status in ['completed', 'cancelled']:
            return jsonify({'error': 'Prescrição não pode ser editada'}), 400
        
        # Campos que podem ser atualizados
        updatable_fields = [
            'medications', 'dosage_instructions', 'administration_route', 'frequency',
            'duration', 'exams_requested', 'exam_instructions', 'procedures',
            'procedure_instructions', 'observations', 'contraindications', 'side_effects',
            'valid_until', 'status'
        ]
        
        # Atualizar campos
        for field in updatable_fields:
            if field in data:
                if field == 'valid_until':
                    try:
                        setattr(prescription, field, datetime.strptime(data[field], '%Y-%m-%d %H:%M:%S'))
                    except ValueError:
                        return jsonify({'error': f'Formato de data inválido para {field}'}), 400
                elif field in ['medications', 'exams_requested', 'procedures']:
                    # Converter listas para JSON strings
                    value = data[field]
                    if isinstance(value, list):
                        value = json.dumps(value, ensure_ascii=False)
                    setattr(prescription, field, value)
                else:
                    setattr(prescription, field, data[field])
        
        # Atualizar assinatura digital se necessário
        if 'medications' in data:
            digital_signature_hash = generate_digital_signature({
                'patient_id': prescription.patient_id,
                'professional_id': prescription.professional_id,
                'prescription_date': prescription.prescription_date.isoformat(),
                'medications': prescription.medications
            })
            prescription.digital_signature_hash = digital_signature_hash
        
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'update_prescription', 'prescription', prescription_id, True)
        
        return jsonify({
            'message': 'Prescrição atualizada com sucesso',
            'prescription': prescription.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'update_prescription', 'prescription', prescription_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@prescription_bp.route('/<int:prescription_id>', methods=['DELETE'])
@jwt_required()
def cancel_prescription(prescription_id):
    """Cancela uma prescrição"""
    try:
        prescription = Prescription.query.get_or_404(prescription_id)
        
        # Verificar se pode ser cancelada
        if prescription.status in ['completed', 'cancelled']:
            return jsonify({'error': 'Prescrição não pode ser cancelada'}), 400
        
        # Cancelar prescrição
        prescription.status = 'cancelled'
        
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'cancel_prescription', 'prescription', prescription_id, True)
        
        return jsonify({
            'message': 'Prescrição cancelada com sucesso'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'cancel_prescription', 'prescription', prescription_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@prescription_bp.route('/patient/<int:patient_id>', methods=['GET'])
@jwt_required()
def get_patient_prescriptions(patient_id):
    """Lista prescrições de um paciente específico"""
    try:
        patient = Patient.query.get_or_404(patient_id)
        
        # Parâmetros de paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        status = request.args.get('status')
        
        # Query base
        query = Prescription.query.filter_by(patient_id=patient_id)
        
        # Aplicar filtros
        if status:
            query = query.filter(Prescription.status == status)
        
        # Ordenar por data de prescrição
        query = query.order_by(Prescription.prescription_date.desc())
        
        # Paginação manual (compatível com SQLAlchemy 2.0+)
        total = query.count()
        offset = (page - 1) * per_page
        prescriptions = query.offset(offset).limit(per_page).all()
        
        # Calcular informações de paginação
        total_pages = (total + per_page - 1) // per_page
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_patient_prescriptions', 'prescription', patient_id, True)
        
        return jsonify({
            'patient': patient.name,
            'prescriptions': [prescription.to_dict() for prescription in prescriptions],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': total_pages
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_patient_prescriptions', 'prescription', patient_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@prescription_bp.route('/expired', methods=['GET'])
@jwt_required()
def get_expired_prescriptions():
    """Lista prescrições expiradas"""
    try:
        # Buscar prescrições expiradas
        expired_prescriptions = Prescription.query.filter(
            Prescription.valid_until < datetime.now(),
            Prescription.status == 'active'
        ).order_by(Prescription.valid_until).all()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_expired_prescriptions', 'prescription', None, True)
        
        return jsonify({
            'expired_prescriptions': [prescription.to_dict() for prescription in expired_prescriptions],
            'total_expired': len(expired_prescriptions)
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_expired_prescriptions', 'prescription', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@prescription_bp.route('/valid', methods=['GET'])
@jwt_required()
def get_valid_prescriptions():
    """Lista prescrições válidas"""
    try:
        # Buscar prescrições válidas
        valid_prescriptions = Prescription.query.filter(
            Prescription.valid_until >= datetime.now(),
            Prescription.status == 'active'
        ).order_by(Prescription.valid_until).all()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_valid_prescriptions', 'prescription', None, True)
        
        return jsonify({
            'valid_prescriptions': [prescription.to_dict() for prescription in valid_prescriptions],
            'total_valid': len(valid_prescriptions)
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_valid_prescriptions', 'prescription', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@prescription_bp.route('/search', methods=['GET'])
@jwt_required()
def search_prescriptions():
    """Busca prescrições por diferentes critérios"""
    try:
        query = request.args.get('q', '')
        search_type = request.args.get('type', 'medications')  # medications, diagnosis, patient
        
        if not query:
            return jsonify({'error': 'Termo de busca não fornecido'}), 400
        
        # Query base
        prescriptions_query = Prescription.query
        
        # Aplicar filtro de busca
        if search_type == 'medications':
            prescriptions_query = prescriptions_query.filter(Prescription.medications.ilike(f'%{query}%'))
        elif search_type == 'diagnosis':
            prescriptions_query = prescriptions_query.filter(Prescription.observations.ilike(f'%{query}%'))
        elif search_type == 'patient':
            prescriptions_query = prescriptions_query.join(Patient).filter(Patient.name.ilike(f'%{query}%'))
        else:
            prescriptions_query = prescriptions_query.filter(
                Prescription.medications.ilike(f'%{query}%') |
                Prescription.observations.ilike(f'%{query}%')
            )
        
        # Limitar resultados
        prescriptions = prescriptions_query.limit(20).all()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'search_prescriptions', 'prescription', None, True)
        
        return jsonify({
            'prescriptions': [prescription.to_dict() for prescription in prescriptions],
            'total_found': len(prescriptions)
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'search_prescriptions', 'prescription', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500 