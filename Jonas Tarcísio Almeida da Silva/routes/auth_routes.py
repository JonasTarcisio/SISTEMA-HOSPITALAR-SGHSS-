from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from flask_bcrypt import Bcrypt
from models.database import db
from models.professional import Professional
from models.patient import Patient
from models.audit_log import AuditLog
from datetime import datetime, timedelta, timezone
import re

auth_bp = Blueprint('auth', __name__)
bcrypt = Bcrypt()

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
    
    # Verifica se todos os dígitos são iguais
    if cpf == cpf[0] * 11:
        return False
    
    # Calcula primeiro dígito verificador
    soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
    resto = soma % 11
    digito1 = 0 if resto < 2 else 11 - resto
    
    # Calcula segundo dígito verificador
    soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
    resto = soma % 11
    digito2 = 0 if resto < 2 else 11 - resto
    
    return cpf[-2:] == f"{digito1}{digito2}"

@auth_bp.route('/register', methods=['POST'])
def register():
    """Registra um novo usuário (profissional ou paciente)"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Validações básicas
        required_fields = ['name', 'email', 'cpf', 'phone', 'birth_date', 'gender']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Campo obrigatório: {field}'}), 400
        
        # Validar CPF
        if not validate_cpf(data['cpf']):
            return jsonify({'error': 'CPF inválido'}), 400
        
        # Verificar se CPF já existe
        existing_cpf = Professional.query.filter_by(cpf=data['cpf']).first()
        if existing_cpf:
            return jsonify({'error': 'CPF já cadastrado'}), 409
        
        # Verificar se email já existe
        existing_email = Professional.query.filter_by(email=data['email']).first()
        if existing_email:
            return jsonify({'error': 'Email já cadastrado'}), 409
        
        # Determinar tipo de usuário
        user_type = data.get('user_type', 'patient')
        
        if user_type == 'professional':
            # Validações específicas para profissionais
            if 'crm' not in data or 'specialty' not in data or 'professional_type' not in data:
                return jsonify({'error': 'Campos obrigatórios para profissionais: crm, specialty, professional_type'}), 400
            
            # Verificar se CRM já existe
            existing_crm = Professional.query.filter_by(crm=data['crm']).first()
            if existing_crm:
                return jsonify({'error': 'CRM já cadastrado'}), 409
            
            # Criar profissional
            professional = Professional(
                cpf=data['cpf'],
                name=data['name'],
                email=data['email'],
                phone=data['phone'],
                birth_date=datetime.strptime(data['birth_date'], '%Y-%m-%d').date(),
                gender=data['gender'],
                crm=data['crm'],
                specialty=data['specialty'],
                professional_type=data['professional_type'],
                department=data.get('department'),
                address=data.get('address'),
                city=data.get('city'),
                state=data.get('state'),
                zip_code=data.get('zip_code'),
                hire_date=datetime.strptime(data.get('hire_date', datetime.now(timezone.utc).strftime('%Y-%m-%d')), '%Y-%m-%d').date(),
                work_schedule=data.get('work_schedule'),
                salary=data.get('salary'),
                username=data.get('username', data['email']),
                password_hash=bcrypt.generate_password_hash(data.get('password', '123456')).decode('utf-8'),
                role=data.get('role', 'professional')
            )
            
            db.session.add(professional)
            db.session.commit()
            
            # Log de auditoria
            log_audit(professional.id, 'professional', professional.username, 'register', 'professional', professional.id)
            
            return jsonify({
                'message': 'Profissional registrado com sucesso',
                'user_id': professional.id,
                'user_type': 'professional'
            }), 201
            
        else:
            # Criar paciente
            patient = Patient(
                cpf=data['cpf'],
                name=data['name'],
                email=data['email'],
                phone=data['phone'],
                birth_date=datetime.strptime(data['birth_date'], '%Y-%m-%d').date(),
                gender=data['gender'],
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
                health_insurance_number=data.get('health_insurance_number')
            )
            
            db.session.add(patient)
            db.session.commit()
            
            # Log de auditoria
            log_audit(patient.id, 'patient', patient.email, 'register', 'patient', patient.id)
            
            return jsonify({
                'message': 'Paciente registrado com sucesso',
                'user_id': patient.id,
                'user_type': 'patient'
            }), 201
            
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'register', None, None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """Autentica um usuário"""
    try:
        data = request.get_json()
        
        if not data or 'username' not in data or 'password' not in data:
            return jsonify({'error': 'Username e password são obrigatórios'}), 400
        
        username = data['username']
        password = data['password']
        
        # Tentar encontrar profissional
        professional = Professional.query.filter_by(username=username).first()
        
        if professional and bcrypt.check_password_hash(professional.password_hash, password):
            if not professional.is_active:
                log_audit(professional.id, 'professional', professional.username, 'login', None, None, False, 'Usuário inativo')
                return jsonify({'error': 'Usuário inativo'}), 403
            
            # Criar tokens
            access_token = create_access_token(
                identity=professional.id,
                additional_claims={
                    'user_type': 'professional',
                    'role': professional.role,
                    'username': professional.username
                }
            )
            refresh_token = create_refresh_token(identity=professional.id)
            
            # Log de auditoria
            log_audit(professional.id, 'professional', professional.username, 'login', None, None, True)
            
            return jsonify({
                'message': 'Login realizado com sucesso',
                'access_token': access_token,
                'refresh_token': refresh_token,
                'user': {
                    'id': professional.id,
                    'name': professional.name,
                    'email': professional.email,
                    'role': professional.role,
                    'user_type': 'professional'
                }
            }), 200
        
        # Se não encontrou profissional, verificar se é paciente
        # Para pacientes, usar email como username
        patient = Patient.query.filter_by(email=username).first()
        
        if patient:
            # Para pacientes, usar CPF como senha (simplificado para demonstração)
            if patient.cpf.replace('.', '').replace('-', '') == password.replace('.', '').replace('-', ''):
                if not patient.is_active:
                    log_audit(patient.id, 'patient', patient.email, 'login', None, None, False, 'Usuário inativo')
                    return jsonify({'error': 'Usuário inativo'}), 403
                
                # Criar tokens
                access_token = create_access_token(
                    identity=patient.id,
                    additional_claims={
                        'user_type': 'patient',
                        'role': 'patient',
                        'username': patient.email
                    }
                )
                refresh_token = create_refresh_token(identity=patient.id)
                
                # Log de auditoria
                log_audit(patient.id, 'patient', patient.email, 'login', None, None, True)
                
                return jsonify({
                    'message': 'Login realizado com sucesso',
                    'access_token': access_token,
                    'refresh_token': refresh_token,
                    'user': {
                        'id': patient.id,
                        'name': patient.name,
                        'email': patient.email,
                        'role': 'patient',
                        'user_type': 'patient'
                    }
                }), 200
        
        # Log de auditoria para tentativa falhada
        log_audit(None, None, username, 'login', None, None, False, 'Credenciais inválidas')
        
        return jsonify({'error': 'Credenciais inválidas'}), 401
        
    except Exception as e:
        log_audit(None, None, None, 'login', None, None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Renova o token de acesso"""
    try:
        current_user_id = get_jwt_identity()
        
        # Buscar usuário
        professional = Professional.query.get(current_user_id)
        if professional:
            access_token = create_access_token(
                identity=professional.id,
                additional_claims={
                    'user_type': 'professional',
                    'role': professional.role,
                    'username': professional.username
                }
            )
            user_type = 'professional'
            username = professional.username
        else:
            patient = Patient.query.get(current_user_id)
            if patient:
                access_token = create_access_token(
                    identity=patient.id,
                    additional_claims={
                        'user_type': 'patient',
                        'role': 'patient',
                        'username': patient.email
                    }
                )
                user_type = 'patient'
                username = patient.email
            else:
                return jsonify({'error': 'Usuário não encontrado'}), 404
        
        # Log de auditoria
        log_audit(current_user_id, user_type, username, 'refresh_token', None, None, True)
        
        return jsonify({
            'access_token': access_token
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'refresh_token', None, None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """Faz logout do usuário"""
    try:
        current_user_id = get_jwt_identity()
        
        # Log de auditoria
        log_audit(current_user_id, 'user', 'user', 'logout', None, None, True)
        
        return jsonify({'message': 'Logout realizado com sucesso'}), 200
        
    except Exception as e:
        log_audit(None, None, None, 'logout', None, None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Obtém o perfil do usuário logado"""
    try:
        current_user_id = get_jwt_identity()
        
        # Buscar profissional
        professional = Professional.query.get(current_user_id)
        if professional:
            return jsonify({
                'user': professional.to_dict(),
                'user_type': 'professional'
            }), 200
        
        # Buscar paciente
        patient = Patient.query.get(current_user_id)
        if patient:
            return jsonify({
                'user': patient.to_dict(),
                'user_type': 'patient'
            }), 200
        
        return jsonify({'error': 'Usuário não encontrado'}), 404
        
    except Exception as e:
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500 