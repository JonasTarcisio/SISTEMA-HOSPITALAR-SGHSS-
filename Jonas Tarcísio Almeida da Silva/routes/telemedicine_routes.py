from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database import db
from models.telemedicine import TelemedicineSession
from models.patient import Patient
from models.professional import Professional
from models.audit_log import AuditLog
from datetime import datetime, timedelta
import uuid

telemedicine_bp = Blueprint('telemedicine', __name__)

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

def generate_meeting_link(platform, session_id):
    """Gera link da reunião baseado na plataforma"""
    try:
        if platform.lower() == 'zoom':
            return f"https://zoom.us/j/{session_id}"
        elif platform.lower() == 'teams':
            return f"https://teams.microsoft.com/l/meetup-join/{session_id}"
        elif platform.lower() == 'google_meet':
            return f"https://meet.google.com/{session_id}"
        else:
            return f"https://meeting.platform.com/{session_id}"
    except Exception as e:
        print(f"Erro ao gerar link da reunião: {e}")
        return None

@telemedicine_bp.route('', methods=['GET'])
@jwt_required()
def get_telemedicine_sessions():
    """Lista todas as sessões de telemedicina com paginação e filtros"""
    try:
        # Parâmetros de paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        # Filtros
        patient_id = request.args.get('patient_id', type=int)
        professional_id = request.args.get('professional_id', type=int)
        status = request.args.get('status')
        platform = request.args.get('platform')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        # Query base
        query = TelemedicineSession.query
        
        # Aplicar filtros
        if patient_id:
            query = query.filter(TelemedicineSession.patient_id == patient_id)
        if professional_id:
            query = query.filter(TelemedicineSession.professional_id == professional_id)
        if status:
            query = query.filter(TelemedicineSession.status == status)
        if platform:
            query = query.filter(TelemedicineSession.platform == platform)
        if date_from:
            query = query.filter(TelemedicineSession.session_date >= datetime.strptime(date_from, '%Y-%m-%d'))
        if date_to:
            query = query.filter(TelemedicineSession.session_date <= datetime.strptime(date_to, '%Y-%m-%d'))
        
        # Ordenar por data da sessão
        query = query.order_by(TelemedicineSession.session_date.desc())
        
        # Paginação manual (compatível com SQLAlchemy 2.0+)
        total = query.count()
        offset = (page - 1) * per_page
        sessions = query.offset(offset).limit(per_page).all()
        
        # Calcular informações de paginação
        total_pages = (total + per_page - 1) // per_page
        has_next = page < total_pages
        has_prev = page > 1
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'list_telemedicine_sessions', 'telemedicine', None, True)
        
        return jsonify({
            'telemedicine_sessions': [session.to_dict() for session in sessions],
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
        log_audit(None, None, None, 'list_telemedicine_sessions', 'telemedicine', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@telemedicine_bp.route('/<int:session_id>', methods=['GET'])
@jwt_required()
def get_telemedicine_session(session_id):
    """Obtém detalhes de uma sessão específica"""
    try:
        session = TelemedicineSession.query.get_or_404(session_id)
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_telemedicine_session', 'telemedicine', session_id, True)
        
        return jsonify({
            'telemedicine_session': session.to_dict()
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_telemedicine_session', 'telemedicine', session_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@telemedicine_bp.route('', methods=['POST'])
@jwt_required()
def create_telemedicine_session():
    """Cria uma nova sessão de telemedicina"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Validações obrigatórias
        required_fields = ['patient_id', 'professional_id', 'session_date', 'session_type', 'platform']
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
        
        # Converter data
        session_date = datetime.strptime(data['session_date'], '%Y-%m-%dT%H:%M:%S')
        
        # Verificar se a data não é no passado
        if session_date < datetime.now():
            return jsonify({'error': 'Não é possível agendar sessões no passado'}), 400
        
        # Mapear campos do Postman para o modelo
        duration = data.get('duration', 30)  # Duração em minutos
        
        # Gerar dados da reunião
        meeting_id = data.get('meeting_id') or str(uuid.uuid4())[:8]
        meeting_password = data.get('meeting_password') or str(uuid.uuid4())[:6]
        meeting_link = data.get('meeting_link') or generate_meeting_link(data['platform'], meeting_id)
        
        # Criar sessão
        session = TelemedicineSession(
            patient_id=data['patient_id'],
            professional_id=data['professional_id'],
            appointment_id=data.get('appointment_id'),
            session_date=session_date,
            duration=duration,
            session_type=data['session_type'],
            platform=data['platform'],
            meeting_link=meeting_link,
            meeting_id=meeting_id,
            meeting_password=meeting_password,
            status=data.get('status', 'scheduled'),
            is_encrypted=data.get('is_encrypted', True),
            encryption_type=data.get('encryption_type', 'AES-256'),
            session_recording=data.get('session_recording', False)
        )
        
        db.session.add(session)
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'create_telemedicine_session', 'telemedicine', session.id, True)
        
        return jsonify({
            'message': 'Sessão de telemedicina criada com sucesso',
            'telemedicine_session': session.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'create_telemedicine_session', 'telemedicine', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@telemedicine_bp.route('/<int:session_id>', methods=['PUT'])
@jwt_required()
def update_telemedicine_session(session_id):
    """Atualiza uma sessão de telemedicina"""
    try:
        session = TelemedicineSession.query.get_or_404(session_id)
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dados não fornecidos'}), 400
        
        # Verificar se pode ser editada
        if session.status in ['completed', 'cancelled']:
            return jsonify({'error': 'Sessão não pode ser editada'}), 400
        
        # Campos que podem ser atualizados
        updatable_fields = [
            'session_date', 'duration', 'session_type', 'platform', 'meeting_link',
            'video_quality', 'audio_quality', 'connection_stability', 'notes'
        ]
        
        # Atualizar campos
        for field in updatable_fields:
            if field in data:
                if field == 'session_date':
                    try:
                        # Aceitar tanto formato ISO quanto formato padrão
                        if 'T' in data[field]:
                            new_date = datetime.strptime(data[field], '%Y-%m-%dT%H:%M:%S')
                        else:
                            new_date = datetime.strptime(data[field], '%Y-%m-%d %H:%M:%S')
                        
                        if new_date < datetime.now():
                            return jsonify({'error': 'Não é possível agendar sessões no passado'}), 400
                        setattr(session, field, new_date)
                    except ValueError:
                        return jsonify({'error': f'Formato de data inválido para {field}'}), 400
                else:
                    setattr(session, field, data[field])
        
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'update_telemedicine_session', 'telemedicine', session_id, True)
        
        return jsonify({
            'message': 'Sessão de telemedicina atualizada com sucesso',
            'telemedicine_session': session.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'update_telemedicine_session', 'telemedicine', session_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@telemedicine_bp.route('/<int:session_id>/start', methods=['POST'])
@jwt_required()
def start_telemedicine_session(session_id):
    """Inicia uma sessão de telemedicina"""
    try:
        session = TelemedicineSession.query.get_or_404(session_id)
        
        # Verificar se pode ser iniciada
        if not session.can_start():
            return jsonify({'error': 'Sessão não pode ser iniciada'}), 400
        
        # Iniciar sessão
        session.status = 'in_progress'
        
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'start_telemedicine_session', 'telemedicine', session_id, True)
        
        return jsonify({
            'message': 'Sessão de telemedicina iniciada com sucesso',
            'telemedicine_session': session.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'start_telemedicine_session', 'telemedicine', session_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@telemedicine_bp.route('/<int:session_id>/complete', methods=['POST'])
@jwt_required()
def complete_telemedicine_session(session_id):
    """Finaliza uma sessão de telemedicina"""
    try:
        session = TelemedicineSession.query.get_or_404(session_id)
        data = request.get_json() or {}
        
        # Verificar se pode ser finalizada
        if session.status != 'in_progress':
            return jsonify({'error': 'Sessão não está em andamento'}), 400
        
        # Finalizar sessão
        session.status = 'completed'
        session.video_quality = data.get('video_quality', session.video_quality)
        session.audio_quality = data.get('audio_quality', session.audio_quality)
        session.connection_stability = data.get('connection_stability', session.connection_stability)
        session.symptoms_discussed = data.get('symptoms_discussed', session.symptoms_discussed)
        session.diagnosis_made = data.get('diagnosis_made', session.diagnosis_made)
        session.treatment_prescribed = data.get('treatment_prescribed', session.treatment_prescribed)
        session.follow_up_required = data.get('follow_up_required', session.follow_up_required)
        if data.get('follow_up_date'):
            try:
                session.follow_up_date = datetime.strptime(data['follow_up_date'], '%Y-%m-%d %H:%M:%S')
            except ValueError:
                return jsonify({'error': 'Formato de data inválido para follow_up_date'}), 400
        session.notes = data.get('notes', session.notes)
        session.technical_issues = data.get('technical_issues', session.technical_issues)
        
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'complete_telemedicine_session', 'telemedicine', session_id, True)
        
        return jsonify({
            'message': 'Sessão de telemedicina finalizada com sucesso',
            'telemedicine_session': session.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'complete_telemedicine_session', 'telemedicine', session_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@telemedicine_bp.route('/<int:session_id>/cancel', methods=['POST'])
@jwt_required()
def cancel_telemedicine_session(session_id):
    """Cancela uma sessão de telemedicina"""
    try:
        session = TelemedicineSession.query.get_or_404(session_id)
        
        # Verificar se pode ser cancelada
        if session.status in ['completed', 'cancelled']:
            return jsonify({'error': 'Sessão não pode ser cancelada'}), 400
        
        # Cancelar sessão
        session.status = 'cancelled'
        
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'cancel_telemedicine_session', 'telemedicine', session_id, True)
        
        return jsonify({
            'message': 'Sessão de telemedicina cancelada com sucesso'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'cancel_telemedicine_session', 'telemedicine', session_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@telemedicine_bp.route('/active', methods=['GET'])
@jwt_required()
def get_active_sessions():
    """Lista sessões ativas"""
    try:
        # Buscar sessões ativas
        active_sessions = TelemedicineSession.query.filter_by(status='in_progress').all()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_active_sessions', 'telemedicine', None, True)
        
        return jsonify({
            'active_sessions': [session.to_dict() for session in active_sessions],
            'total_active': len(active_sessions)
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_active_sessions', 'telemedicine', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@telemedicine_bp.route('/scheduled', methods=['GET'])
@jwt_required()
def get_scheduled_sessions():
    """Lista sessões agendadas"""
    try:
        # Buscar sessões agendadas
        scheduled_sessions = TelemedicineSession.query.filter_by(status='scheduled').order_by(TelemedicineSession.session_date).all()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_scheduled_sessions', 'telemedicine', None, True)
        
        return jsonify({
            'scheduled_sessions': [session.to_dict() for session in scheduled_sessions],
            'total_scheduled': len(scheduled_sessions)
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_scheduled_sessions', 'telemedicine', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@telemedicine_bp.route('/statistics', methods=['GET'])
@jwt_required()
def get_telemedicine_statistics():
    """Obtém estatísticas de telemedicina"""
    try:
        # Contar sessões por status
        total_sessions = TelemedicineSession.query.count()
        scheduled_sessions = TelemedicineSession.query.filter_by(status='scheduled').count()
        active_sessions = TelemedicineSession.query.filter_by(status='in_progress').count()
        completed_sessions = TelemedicineSession.query.filter_by(status='completed').count()
        cancelled_sessions = TelemedicineSession.query.filter_by(status='cancelled').count()
        
        # Contar sessões por plataforma
        platforms = db.session.query(
            TelemedicineSession.platform,
            db.func.count(TelemedicineSession.id)
        ).group_by(TelemedicineSession.platform).all()
        
        # Calcular taxa de conclusão
        completion_rate = (completed_sessions / total_sessions * 100) if total_sessions > 0 else 0
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_telemedicine_statistics', 'telemedicine', None, True)
        
        return jsonify({
            'statistics': {
                'total_sessions': total_sessions,
                'scheduled_sessions': scheduled_sessions,
                'active_sessions': active_sessions,
                'completed_sessions': completed_sessions,
                'cancelled_sessions': cancelled_sessions,
                'completion_rate': round(completion_rate, 2),
                'platforms': dict(platforms)
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_telemedicine_statistics', 'telemedicine', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500 