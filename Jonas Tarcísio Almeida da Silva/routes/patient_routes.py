from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database import db
from models.patient import Patient
from models.appointment import Appointment
from models.medical_record import MedicalRecord
from models.prescription import Prescription
from models.audit_log import AuditLog
from datetime import datetime
import re

patient_bp = Blueprint('patients', __name__)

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

def validate_cpf(cpf):
    """Valida CPF brasileiro"""
    cpf = re.sub(r'[^0-9]', '', cpf)
    if len(cpf) != 11:
        return False
    
    if cpf == cpf[0] * 11:
        return False
    
    soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
    resto = soma % 11
    digito1 = 0 if resto < 2 else 11 - resto
    
    soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
    resto = soma % 11
    digito2 = 0 if resto < 2 else 11 - resto
    
    return cpf[-2:] == f"{digito1}{digito2}"

@patient_bp.route('', methods=['GET'])
def get_patients():
    """Lista todos os pacientes com paginação e filtros"""
    try:
        # Parâmetros de paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        # Filtros
        name = request.args.get('name')
        cpf = request.args.get('cpf')
        status = request.args.get('status')
        
        # Query base - apenas pacientes ativos
        query = Patient.query.filter(Patient.is_active == True)
        
        # Aplicar filtros
        if name:
            query = query.filter(Patient.name.ilike(f'%{name}%'))
        if cpf:
            query = query.filter(Patient.cpf.ilike(f'%{cpf}%'))
        if status:
            query = query.filter(Patient.status == status)
        
        # Ordenar por nome
        query = query.order_by(Patient.name.asc())
        
        # Paginação manual (compatível com SQLAlchemy 2.0+)
        total = query.count()
        offset = (page - 1) * per_page
        patients = query.offset(offset).limit(per_page).all()
        
        # Calcular informações de paginação
        total_pages = (total + per_page - 1) // per_page
        has_next = page < total_pages
        has_prev = page > 1
        
        # Log de auditoria
        log_audit(1, 'user', 'system', 'list_patients', 'patient', None, True)
        
        return jsonify({
            'patients': [patient.to_dict() for patient in patients],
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
        log_audit(None, None, None, 'list_patients', 'patient', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@patient_bp.route('/<int:patient_id>', methods=['GET'])
def get_patient(patient_id):
    """Obtém detalhes de um paciente específico"""
    try:
        patient = Patient.query.filter_by(id=patient_id, is_active=True).first()
        
        if not patient:
            return jsonify({'error': 'Paciente não encontrado'}), 404
        
        # Log de auditoria
        log_audit(1, 'user', 'system', 'get_patient', 'patient', patient_id, True)
        
        return jsonify({
            'patient': patient.to_dict(),
            'age': patient.calculate_age()
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_patient', 'patient', patient_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@patient_bp.route('', methods=['POST'])
def create_patient():
    """Cria um novo paciente"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Validações obrigatórias
        required_fields = ['name', 'email', 'phone']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Campo obrigatório: {field}'}), 400
        
        # CPF opcional
        cpf = data.get('cpf')
        if cpf:
            # Validar CPF
            if not validate_cpf(cpf):
                return jsonify({'error': 'CPF inválido'}), 400
            
            # Verificar se CPF já existe
            existing_cpf = Patient.query.filter_by(cpf=cpf).first()
            if existing_cpf:
                return jsonify({'error': 'CPF já cadastrado'}), 409
        
        # Verificar se email já existe
        existing_email = Patient.query.filter_by(email=data['email']).first()
        if existing_email:
            return jsonify({'error': 'Email já cadastrado'}), 409
        
        # Criar paciente
        birth_date = None
        if data.get('birth_date'):
            try:
                birth_date = datetime.strptime(data['birth_date'], '%Y-%m-%d').date()
            except ValueError:
                return jsonify({'error': 'Data de nascimento inválida. Use o formato YYYY-MM-DD'}), 400
            
        patient = Patient(
            cpf=cpf,
            name=data['name'],
            email=data['email'],
            phone=data['phone'],
            birth_date=birth_date,
            gender=data.get('gender', 'N/A'),
            marital_status=data.get('marital_status'),
            address=data.get('address'),
            city=data.get('city'),
            state=data.get('state'),
            zip_code=data.get('zip_code'),
            blood_type=data.get('blood_type'),
            allergies=data.get('allergies'),
            chronic_diseases=data.get('chronic_diseases'),
            emergency_contact_name=data.get('emergency_contact_name'),
            emergency_contact_phone=data.get('emergency_contact_phone'),
            emergency_contact_relationship=data.get('emergency_contact_relationship'),
            health_insurance=data.get('health_insurance'),
            health_insurance_number=data.get('health_insurance_number'),
            status=data.get('status', 'active')
        )
        
        db.session.add(patient)
        db.session.commit()
        
        # Log de auditoria
        log_audit(1, 'user', 'system', 'create_patient', 'patient', patient.id, True)
        
        return jsonify({
            'message': 'Paciente criado com sucesso',
            'patient': patient.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'create_patient', 'patient', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@patient_bp.route('/<int:patient_id>', methods=['PUT'])
def update_patient(patient_id):
    """Atualiza dados de um paciente"""
    try:
        patient = Patient.query.filter_by(id=patient_id, is_active=True).first()
        
        if not patient:
            return jsonify({'error': 'Paciente não encontrado'}), 404
            
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Campos que podem ser atualizados
        updatable_fields = [
            'name', 'email', 'phone', 'marital_status', 'address', 'city', 
            'state', 'zip_code', 'blood_type', 'allergies', 'chronic_diseases',
            'emergency_contact_name', 'emergency_contact_phone', 
            'emergency_contact_relationship', 'health_insurance', 
            'health_insurance_number', 'status'
        ]
        
        # Atualizar campos
        for field in updatable_fields:
            if field in data:
                if field == 'birth_date' and data[field]:
                    try:
                        setattr(patient, field, datetime.strptime(data[field], '%Y-%m-%d').date())
                    except ValueError:
                        return jsonify({'error': f'Data inválida para o campo {field}'}), 400
                elif data[field] is not None:
                    setattr(patient, field, data[field])
        
        db.session.commit()
        
        # Log de auditoria
        log_audit(1, 'user', 'system', 'update_patient', 'patient', patient_id, True)
        
        return jsonify({
            'message': 'Paciente atualizado com sucesso',
            'patient': patient.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'update_patient', 'patient', patient_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@patient_bp.route('/<int:patient_id>', methods=['DELETE'])
def delete_patient(patient_id):
    """Desativa um paciente (soft delete)"""
    try:
        patient = Patient.query.get_or_404(patient_id)
        
        # Soft delete - apenas desativa
        patient.is_active = False
        patient.status = 'inactive'
        
        db.session.commit()
        
        # Log de auditoria
        log_audit(1, 'user', 'system', 'delete_patient', 'patient', patient_id, True)
        
        return jsonify({
            'message': 'Paciente desativado com sucesso'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'delete_patient', 'patient', patient_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@patient_bp.route('/<int:patient_id>/appointments', methods=['GET'])
@jwt_required()
def get_patient_appointments(patient_id):
    """Lista consultas de um paciente"""
    try:
        patient = Patient.query.get_or_404(patient_id)
        
        # Parâmetros de paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        status = request.args.get('status')
        
        # Query base
        query = Appointment.query.filter_by(patient_id=patient_id)
        
        # Aplicar filtros
        if status:
            query = query.filter(Appointment.status == status)
        
        # Ordenar por data
        query = query.order_by(Appointment.appointment_date.desc())
        
        # Paginação
        appointments = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_patient_appointments', 'appointment', patient_id, True)
        
        return jsonify({
            'patient': patient.name,
            'appointments': [appointment.to_dict() for appointment in appointments.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': appointments.total,
                'pages': appointments.pages
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_patient_appointments', 'appointment', patient_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@patient_bp.route('/<int:patient_id>/medical-records', methods=['GET'])
@jwt_required()
def get_patient_medical_records(patient_id):
    """Lista prontuários de um paciente"""
    try:
        patient = Patient.query.get_or_404(patient_id)
        
        # Parâmetros de paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        # Query base
        query = MedicalRecord.query.filter_by(patient_id=patient_id)
        
        # Ordenar por data de criação
        query = query.order_by(MedicalRecord.created_at.desc())
        
        # Paginação
        medical_records = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_patient_medical_records', 'medical_record', patient_id, True)
        
        return jsonify({
            'patient': patient.name,
            'medical_records': [record.to_dict() for record in medical_records.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': medical_records.total,
                'pages': medical_records.pages
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_patient_medical_records', 'medical_record', patient_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@patient_bp.route('/<int:patient_id>/prescriptions', methods=['GET'])
@jwt_required()
def get_patient_prescriptions(patient_id):
    """Lista prescrições de um paciente"""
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
        
        # Paginação
        prescriptions = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_patient_prescriptions', 'prescription', patient_id, True)
        
        return jsonify({
            'patient': patient.name,
            'prescriptions': [prescription.to_dict() for prescription in prescriptions.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': prescriptions.total,
                'pages': prescriptions.pages
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_patient_prescriptions', 'prescription', patient_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@patient_bp.route('/search', methods=['GET'])
@jwt_required()
def search_patients():
    """Busca pacientes por diferentes critérios"""
    try:
        query = request.args.get('q', '')
        name = request.args.get('name', '')
        cpf = request.args.get('cpf', '')
        email = request.args.get('email', '')
        
        # Query base
        patients_query = Patient.query.filter(Patient.is_active == True)
        
        # Aplicar filtros de busca
        if query:
            patients_query = patients_query.filter(
                (Patient.name.ilike(f'%{query}%')) |
                (Patient.cpf.ilike(f'%{query}%')) |
                (Patient.email.ilike(f'%{query}%'))
            )
        
        if name:
            patients_query = patients_query.filter(Patient.name.ilike(f'%{name}%'))
        if cpf:
            patients_query = patients_query.filter(Patient.cpf.ilike(f'%{cpf}%'))
        if email:
            patients_query = patients_query.filter(Patient.email.ilike(f'%{email}%'))
        
        # Limitar resultados
        patients = patients_query.limit(20).all()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'search_patients', 'patient', None, True)
        
        return jsonify({
            'patients': [patient.to_dict() for patient in patients],
            'total_found': len(patients)
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'search_patients', 'patient', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500 