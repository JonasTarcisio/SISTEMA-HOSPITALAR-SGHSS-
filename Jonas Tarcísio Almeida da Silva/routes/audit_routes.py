from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database import db
from models.audit_log import AuditLog
from datetime import datetime, timedelta
from sqlalchemy import func

audit_bp = Blueprint('audit', __name__)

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
            data_category='audit',
            retention_period=2555  # 7 anos
        )
        db.session.add(audit_log)
        db.session.commit()
    except Exception as e:
        print(f"Erro ao registrar log de auditoria: {e}")

@audit_bp.route('/logs', methods=['GET'])
@jwt_required()
def get_audit_logs():
    """Lista logs de auditoria com filtros"""
    try:
        # Parâmetros de paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        
        # Filtros
        user_id = request.args.get('user_id', type=int)
        user_type = request.args.get('user_type')
        action = request.args.get('action')
        resource_type = request.args.get('resource_type')
        is_successful = request.args.get('is_successful')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        ip_address = request.args.get('ip_address')
        
        # Query base
        query = AuditLog.query
        
        # Aplicar filtros
        if user_id:
            query = query.filter(AuditLog.user_id == user_id)
        if user_type:
            query = query.filter(AuditLog.user_type == user_type)
        if action:
            query = query.filter(AuditLog.action == action)
        if resource_type:
            query = query.filter(AuditLog.resource_type == resource_type)
        if is_successful is not None:
            query = query.filter(AuditLog.is_successful == (is_successful.lower() == 'true'))
        if date_from:
            query = query.filter(AuditLog.created_at >= datetime.strptime(date_from, '%Y-%m-%d'))
        if date_to:
            query = query.filter(AuditLog.created_at <= datetime.strptime(date_to, '%Y-%m-%d'))
        if ip_address:
            query = query.filter(AuditLog.ip_address.ilike(f'%{ip_address}%'))
        
        # Ordenar por data de criação
        query = query.order_by(AuditLog.created_at.desc())
        
        # Paginação
        logs = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_audit_logs', 'audit', None, True)
        
        return jsonify({
            'audit_logs': [log.to_dict() for log in logs.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': logs.total,
                'pages': logs.pages,
                'has_next': logs.has_next,
                'has_prev': logs.has_prev
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_audit_logs', 'audit', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@audit_bp.route('/logs/<int:log_id>', methods=['GET'])
@jwt_required()
def get_audit_log(log_id):
    """Obtém detalhes de um log específico"""
    try:
        audit_log = AuditLog.query.get_or_404(log_id)
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_audit_log', 'audit', log_id, True)
        
        return jsonify({
            'audit_log': audit_log.to_dict()
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_audit_log', 'audit', log_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@audit_bp.route('/statistics', methods=['GET'])
@jwt_required()
def get_audit_statistics():
    """Obtém estatísticas de auditoria"""
    try:
        # Parâmetros
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        # Query base
        query = AuditLog.query
        
        # Aplicar filtros de data
        if date_from:
            query = query.filter(AuditLog.created_at >= datetime.strptime(date_from, '%Y-%m-%d'))
        if date_to:
            query = query.filter(AuditLog.created_at <= datetime.strptime(date_to, '%Y-%m-%d'))
        
        # Estatísticas por ação
        action_stats = db.session.query(
            AuditLog.action,
            func.count(AuditLog.id)
        ).group_by(AuditLog.action).all()
        
        # Estatísticas por tipo de usuário
        user_type_stats = db.session.query(
            AuditLog.user_type,
            func.count(AuditLog.id)
        ).group_by(AuditLog.user_type).all()
        
        # Estatísticas por tipo de recurso
        resource_type_stats = db.session.query(
            AuditLog.resource_type,
            func.count(AuditLog.id)
        ).group_by(AuditLog.resource_type).all()
        
        # Estatísticas por sucesso/falha
        success_stats = db.session.query(
            AuditLog.is_successful,
            func.count(AuditLog.id)
        ).group_by(AuditLog.is_successful).all()
        
        # Total de logs
        total_logs = query.count()
        
        # Logs de hoje
        today = datetime.now().date()
        logs_today = query.filter(func.date(AuditLog.created_at) == today).count()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_audit_statistics', 'audit', None, True)
        
        return jsonify({
            'audit_statistics': {
                'total_logs': total_logs,
                'logs_today': logs_today,
                'action_statistics': dict(action_stats) if action_stats else {},
                'user_type_statistics': dict(user_type_stats) if user_type_stats else {},
                'resource_type_statistics': dict(resource_type_stats) if resource_type_stats else {},
                'success_statistics': dict(success_stats) if success_stats else {}
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_audit_statistics', 'audit', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@audit_bp.route('/sensitive-access', methods=['GET'])
@jwt_required()
def get_sensitive_access_logs():
    """Lista acessos a dados sensíveis"""
    try:
        # Parâmetros de paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        
        # Query base para acessos sensíveis
        query = AuditLog.query.filter(
            AuditLog.resource_type.in_(['patient', 'medical_record', 'prescription'])
        )
        
        # Ordenar por data de criação
        query = query.order_by(AuditLog.created_at.desc())
        
        # Paginação
        logs = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_sensitive_access_logs', 'audit', None, True)
        
        return jsonify({
            'sensitive_access_logs': [log.to_dict() for log in logs.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': logs.total,
                'pages': logs.pages,
                'has_next': logs.has_next,
                'has_prev': logs.has_prev
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_sensitive_access_logs', 'audit', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@audit_bp.route('/failed-actions', methods=['GET'])
@jwt_required()
def get_failed_actions():
    """Lista ações que falharam"""
    try:
        # Parâmetros de paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        
        # Query base para ações falhadas
        query = AuditLog.query.filter(AuditLog.is_successful == False)
        
        # Ordenar por data de criação
        query = query.order_by(AuditLog.created_at.desc())
        
        # Paginação
        logs = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_failed_actions', 'audit', None, True)
        
        return jsonify({
            'failed_actions': [log.to_dict() for log in logs.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': logs.total,
                'pages': logs.pages,
                'has_next': logs.has_next,
                'has_prev': logs.has_prev
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_failed_actions', 'audit', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@audit_bp.route('/user-activity/<int:user_id>', methods=['GET'])
@jwt_required()
def get_user_activity(user_id):
    """Obtém atividade de um usuário específico"""
    try:
        # Parâmetros de paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        
        # Query base para atividade do usuário
        query = AuditLog.query.filter(AuditLog.user_id == user_id)
        
        # Ordenar por data de criação
        query = query.order_by(AuditLog.created_at.desc())
        
        # Paginação
        logs = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_user_activity', 'audit', user_id, True)
        
        return jsonify({
            'user_activity': [log.to_dict() for log in logs.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': logs.total,
                'pages': logs.pages,
                'has_next': logs.has_next,
                'has_prev': logs.has_prev
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_user_activity', 'audit', user_id, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@audit_bp.route('/lgpd-compliance', methods=['GET'])
@jwt_required()
def get_lgpd_compliance():
    """Obtém relatório de conformidade LGPD"""
    try:
        # Parâmetros
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        # Query base
        query = AuditLog.query
        
        # Aplicar filtros de data
        if date_from:
            query = query.filter(AuditLog.created_at >= datetime.strptime(date_from, '%Y-%m-%d'))
        if date_to:
            query = query.filter(AuditLog.created_at <= datetime.strptime(date_to, '%Y-%m-%d'))
        
        # Estatísticas de conformidade LGPD
        lgpd_compliant = query.filter(AuditLog.lgpd_compliant == True).count()
        lgpd_non_compliant = query.filter(AuditLog.lgpd_compliant == False).count()
        
        # Estatísticas por categoria de dados
        data_category_stats = db.session.query(
            AuditLog.data_category,
            func.count(AuditLog.id)
        ).group_by(AuditLog.data_category).all()
        
        # Acessos a dados pessoais
        personal_data_access = query.filter(AuditLog.data_category == 'personal').count()
        
        # Acessos a dados de saúde
        health_data_access = query.filter(AuditLog.data_category == 'health').count()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_lgpd_compliance', 'audit', None, True)
        
        return jsonify({
            'lgpd_compliance': {
                'lgpd_compliant_actions': lgpd_compliant,
                'lgpd_non_compliant_actions': lgpd_non_compliant,
                'compliance_rate': round((lgpd_compliant / (lgpd_compliant + lgpd_non_compliant) * 100), 2) if (lgpd_compliant + lgpd_non_compliant) > 0 else 0,
                'data_category_statistics': dict(data_category_stats),
                'personal_data_access': personal_data_access,
                'health_data_access': health_data_access
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_lgpd_compliance', 'audit', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@audit_bp.route('/export', methods=['POST'])
@jwt_required()
def export_audit_logs():
    """Exporta logs de auditoria"""
    try:
        data = request.get_json() or {}
        
        # Parâmetros de exportação
        date_from = data.get('date_from')
        date_to = data.get('date_to')
        format_type = data.get('format', 'json')  # json, csv
        
        # Query base
        query = AuditLog.query
        
        # Aplicar filtros de data
        if date_from:
            query = query.filter(AuditLog.created_at >= datetime.strptime(date_from, '%Y-%m-%d'))
        if date_to:
            query = query.filter(AuditLog.created_at <= datetime.strptime(date_to, '%Y-%m-%d'))
        
        logs = query.order_by(AuditLog.created_at.desc()).all()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'export_audit_logs', 'audit', None, True)
        
        return jsonify({
            'message': 'Logs exportados com sucesso',
            'export_data': {
                'format': format_type,
                'total_logs': len(logs),
                'date_range': {
                    'from': date_from,
                    'to': date_to
                },
                'logs': [log.to_dict() for log in logs]
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'export_audit_logs', 'audit', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500 