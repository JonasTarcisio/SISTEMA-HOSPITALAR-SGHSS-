from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database import db
from models.professional import Professional
from models.appointment import Appointment
from models.medical_record import MedicalRecord
from models.prescription import Prescription
from models.audit_log import AuditLog
from datetime import datetime, timedelta
import re

professional_bp = Blueprint('professionals', __name__)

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
            data_category='personal',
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

@professional_bp.route('', methods=['GET'])
def get_professionals():
    """Lista todos os profissionais com paginação e filtros"""
    try:
        # Parâmetros de paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        # Filtros
        name = request.args.get('name')
        specialty = request.args.get('specialty')
        professional_type = request.args.get('professional_type')
        department = request.args.get('department')
        status = request.args.get('status')
        
        # Query base
        query = Professional.query
        
        # Aplicar filtros
        if name:
            query = query.filter(Professional.name.ilike(f'%{name}%'))
        if specialty:
            query = query.filter(Professional.specialty.ilike(f'%{specialty}%'))
        if professional_type:
            query = query.filter(Professional.professional_type == professional_type)
        if department:
            query = query.filter(Professional.department.ilike(f'%{department}%'))
        if status:
            query = query.filter(Professional.status == status)
        
        # Paginação manual (compatível com SQLAlchemy 2.0+)
        total = query.count()
        offset = (page - 1) * per_page
        professionals = query.offset(offset).limit(per_page).all()
        
        # Calcular informações de paginação
        total_pages = (total + per_page - 1) // per_page
        has_next = page < total_pages
        has_prev = page > 1
        
        # Log de auditoria
        log_audit(1, 'user', 'system', 'list_professionals', 'professional', None, True)
        
        return jsonify({
            'professionals': [professional.to_dict() for professional in professionals],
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
        log_audit(None, None, None, 'list_professionals', 'professional', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@professional_bp.route('/<int:professional_id>', methods=['GET'])
def get_professional(professional_id):
    """Obtém detalhes de um profissional específico"""
    try:
        professional = Professional.query.get_or_404(professional_id)
        
        # Log de auditoria
        log_audit(1, 'user', 'system', 'get_professional', 'professional', professional_id, True)
        
        return jsonify({
            'professional': professional.to_dict(),
            'experience_years': professional.calculate_experience_years()
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_professional', 'professional', professional_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@professional_bp.route('', methods=['POST'])
def create_professional():
    """Cria um novo profissional"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Validações obrigatórias
        required_fields = ['name', 'email', 'phone', 'specialty']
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
            existing_cpf = Professional.query.filter_by(cpf=cpf).first()
            if existing_cpf:
                return jsonify({'error': 'CPF já cadastrado'}), 409
        
        # Verificar se email já existe
        existing_email = Professional.query.filter_by(email=data['email']).first()
        if existing_email:
            return jsonify({'error': 'Email já cadastrado'}), 409
        
        # Verificar se CRM já existe (apenas se fornecido)
        if data.get('crm'):
            existing_crm = Professional.query.filter_by(crm=data['crm']).first()
            if existing_crm:
                return jsonify({'error': 'CRM já cadastrado'}), 409
        
        # Criar profissional
        professional = Professional(
            cpf=cpf,
            name=data['name'],
            email=data['email'],
            phone=data['phone'],
            birth_date=datetime.strptime(data.get('birth_date', datetime.now().strftime('%Y-%m-%d')), '%Y-%m-%d').date() if data.get('birth_date') else None,
            gender=data.get('gender', 'N/A'),
            crm=data.get('crm', 'CRM-' + str(datetime.now().timestamp())),  # CRM único se não fornecido
            specialty=data['specialty'],
            professional_type=data.get('professional_type', 'doctor'),
            department=data.get('department'),
            address=data.get('address'),
            city=data.get('city'),
            state=data.get('state'),
            zip_code=data.get('zip_code'),
            hire_date=datetime.strptime(data.get('hire_date', datetime.now().strftime('%Y-%m-%d')), '%Y-%m-%d').date() if data.get('hire_date') else None,
            work_schedule=data.get('work_schedule'),
            salary=data.get('salary'),
            username=data.get('username', data['email']),
            password_hash=data.get('password_hash', 'default_hash'),
            role=data.get('role', 'professional'),
            status=data.get('status', 'active')
        )
        
        db.session.add(professional)
        db.session.commit()
        
        # Log de auditoria
        log_audit(1, 'user', 'system', 'create_professional', 'professional', professional.id, True)
        
        return jsonify({
            'message': 'Profissional criado com sucesso',
            'professional': professional.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'create_professional', 'professional', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@professional_bp.route('/<int:professional_id>', methods=['PUT'])
def update_professional(professional_id):
    """Atualiza dados de um profissional"""
    try:
        professional = Professional.query.get_or_404(professional_id)
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Campos que podem ser atualizados
        updatable_fields = [
            'name', 'email', 'phone', 'specialty', 'department', 'address', 
            'city', 'state', 'zip_code', 'work_schedule', 'salary', 'status'
        ]
        
        # Atualizar campos
        for field in updatable_fields:
            if field in data:
                if field == 'birth_date' or field == 'hire_date':
                    setattr(professional, field, datetime.strptime(data[field], '%Y-%m-%d').date())
                else:
                    setattr(professional, field, data[field])
        
        db.session.commit()
        
        # Log de auditoria
        log_audit(1, 'user', 'system', 'update_professional', 'professional', professional_id, True)
        
        return jsonify({
            'message': 'Profissional atualizado com sucesso',
            'professional': professional.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'update_professional', 'professional', professional_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@professional_bp.route('/<int:professional_id>', methods=['DELETE'])
def delete_professional(professional_id):
    """Desativa um profissional (soft delete)"""
    try:
        professional = Professional.query.get_or_404(professional_id)
        
        # Soft delete - apenas desativa
        professional.is_active = False
        professional.status = 'inactive'
        
        db.session.commit()
        
        # Log de auditoria
        log_audit(1, 'user', 'system', 'delete_professional', 'professional', professional_id, True)
        
        return jsonify({
            'message': 'Profissional desativado com sucesso'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'delete_professional', 'professional', professional_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@professional_bp.route('/<int:professional_id>/appointments', methods=['GET'])
@jwt_required()
def get_professional_appointments(professional_id):
    """Lista consultas de um profissional"""
    try:
        professional = Professional.query.get_or_404(professional_id)
        
        # Parâmetros de paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        status = request.args.get('status')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        # Query base
        query = Appointment.query.filter_by(professional_id=professional_id)
        
        # Aplicar filtros
        if status:
            query = query.filter(Appointment.status == status)
        if date_from:
            query = query.filter(Appointment.appointment_date >= datetime.strptime(date_from, '%Y-%m-%d'))
        if date_to:
            query = query.filter(Appointment.appointment_date <= datetime.strptime(date_to, '%Y-%m-%d'))
        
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
        log_audit(current_user_id, 'user', 'user', 'get_professional_appointments', 'appointment', professional_id, True)
        
        return jsonify({
            'professional': professional.name,
            'appointments': [appointment.to_dict() for appointment in appointments.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': appointments.total,
                'pages': appointments.pages
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_professional_appointments', 'appointment', professional_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@professional_bp.route('/<int:professional_id>/schedule', methods=['GET'])
@jwt_required()
def get_professional_schedule(professional_id):
    """Obtém a agenda de um profissional"""
    try:
        professional = Professional.query.get_or_404(professional_id)
        
        # Parâmetros
        date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
        date_obj = datetime.strptime(date, '%Y-%m-%d')
        
        # Buscar consultas do dia
        appointments = Appointment.query.filter(
            Appointment.professional_id == professional_id,
            Appointment.appointment_date >= date_obj,
            Appointment.appointment_date < date_obj + timedelta(days=1)
        ).order_by(Appointment.appointment_date).all()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_professional_schedule', 'appointment', professional_id, True)
        
        return jsonify({
            'professional': professional.name,
            'date': date,
            'appointments': [appointment.to_dict() for appointment in appointments],
            'total_appointments': len(appointments)
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_professional_schedule', 'appointment', professional_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@professional_bp.route('/specialties', methods=['GET'])
@jwt_required()
def get_specialties():
    """Lista todas as especialidades disponíveis"""
    try:
        specialties = db.session.query(Professional.specialty).distinct().all()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_specialties', 'professional', None, True)
        
        return jsonify({
            'specialties': [specialty[0] for specialty in specialties if specialty[0]]
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_specialties', 'professional', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@professional_bp.route('/departments', methods=['GET'])
@jwt_required()
def get_departments():
    """Lista todos os departamentos disponíveis"""
    try:
        departments = db.session.query(Professional.department).distinct().all()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_departments', 'professional', None, True)
        
        return jsonify({
            'departments': [dept[0] for dept in departments if dept[0]]
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_departments', 'professional', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@professional_bp.route('/search', methods=['GET'])
@jwt_required()
def search_professionals():
    """Busca profissionais por diferentes critérios"""
    try:
        query = request.args.get('q', '')
        search_type = request.args.get('type', 'name')  # name, specialty, crm
        
        if not query:
            return jsonify({'error': 'Termo de busca não fornecido'}), 400
        
        # Query base
        professionals_query = Professional.query
        
        # Aplicar filtro de busca
        if search_type == 'specialty':
            professionals_query = professionals_query.filter(Professional.specialty.ilike(f'%{query}%'))
        elif search_type == 'crm':
            professionals_query = professionals_query.filter(Professional.crm.ilike(f'%{query}%'))
        else:  # name
            professionals_query = professionals_query.filter(Professional.name.ilike(f'%{query}%'))
        
        # Limitar resultados
        professionals = professionals_query.limit(20).all()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'search_professionals', 'professional', None, True)
        
        return jsonify({
            'professionals': [professional.to_dict() for professional in professionals],
            'total_found': len(professionals)
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'search_professionals', 'professional', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500 