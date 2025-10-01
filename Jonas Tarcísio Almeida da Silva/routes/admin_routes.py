from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.database import db
from models.patient import Patient
from models.professional import Professional
from models.appointment import Appointment
from models.medical_record import MedicalRecord
from models.prescription import Prescription
from models.hospital_bed import HospitalBed
from models.telemedicine import TelemedicineSession
from models.audit_log import AuditLog
from datetime import datetime, timedelta
from sqlalchemy import func, text

admin_bp = Blueprint('admin', __name__)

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
            data_category='system',
            retention_period=2555  # 7 anos
        )
        db.session.add(audit_log)
        db.session.commit()
    except Exception as e:
        print(f"Erro ao registrar log de auditoria: {e}")

@admin_bp.route('/dashboard', methods=['GET'])
@jwt_required()
def get_dashboard():
    """Obtém dados do dashboard administrativo"""
    try:
        # Estatísticas gerais
        total_patients = Patient.query.count()
        total_professionals = Professional.query.count()
        total_appointments = Appointment.query.count()
        total_medical_records = MedicalRecord.query.count()
        total_prescriptions = Prescription.query.count()
        total_hospital_beds = HospitalBed.query.count()
        total_telemedicine_sessions = TelemedicineSession.query.count()
        
        # Estatísticas de hoje
        today = datetime.now().date()
        appointments_today = Appointment.query.filter(
            Appointment.appointment_date >= today,
            Appointment.appointment_date < today + timedelta(days=1)
        ).count()
        
        new_patients_today = Patient.query.filter(
            Patient.created_at >= today,
            Patient.created_at < today + timedelta(days=1)
        ).count()
        
        completed_appointments_today = Appointment.query.filter(
            Appointment.appointment_date >= today,
            Appointment.appointment_date < today + timedelta(days=1),
            Appointment.status == 'completed'
        ).count()
        
        # Leitos ocupados
        occupied_beds = HospitalBed.query.filter_by(status='occupied').count()
        available_beds = HospitalBed.query.filter_by(status='available').count()
        occupancy_rate = (occupied_beds / total_hospital_beds * 100) if total_hospital_beds > 0 else 0
        
        # Consultas por status
        scheduled_appointments = Appointment.query.filter_by(status='scheduled').count()
        confirmed_appointments = Appointment.query.filter_by(status='confirmed').count()
        completed_appointments = Appointment.query.filter_by(status='completed').count()
        cancelled_appointments = Appointment.query.filter_by(status='cancelled').count()
        
        # Sessões de telemedicina por status
        scheduled_telemedicine = TelemedicineSession.query.filter_by(status='scheduled').count()
        active_telemedicine = TelemedicineSession.query.filter_by(status='in_progress').count()
        completed_telemedicine = TelemedicineSession.query.filter_by(status='completed').count()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_dashboard', 'admin', None, True)
        
        return jsonify({
            'dashboard': {
                'general_statistics': {
                    'total_patients': total_patients,
                    'total_professionals': total_professionals,
                    'total_appointments': total_appointments,
                    'total_medical_records': total_medical_records,
                    'total_prescriptions': total_prescriptions,
                    'total_hospital_beds': total_hospital_beds,
                    'total_telemedicine_sessions': total_telemedicine_sessions
                },
                'today_statistics': {
                    'appointments_today': appointments_today,
                    'new_patients_today': new_patients_today,
                    'completed_appointments_today': completed_appointments_today
                },
                'bed_statistics': {
                    'occupied_beds': occupied_beds,
                    'available_beds': available_beds,
                    'occupancy_rate': round(occupancy_rate, 2)
                },
                'appointment_statistics': {
                    'scheduled': scheduled_appointments,
                    'confirmed': confirmed_appointments,
                    'completed': completed_appointments,
                    'cancelled': cancelled_appointments
                },
                'telemedicine_statistics': {
                    'scheduled': scheduled_telemedicine,
                    'active': active_telemedicine,
                    'completed': completed_telemedicine
                }
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_dashboard', 'admin', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@admin_bp.route('/reports/patients', methods=['GET'])
@jwt_required()
def get_patient_report():
    """Gera relatório de pacientes"""
    try:
        # Parâmetros
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        # Query base
        query = Patient.query
        
        # Aplicar filtros de data
        if date_from:
            query = query.filter(Patient.created_at >= datetime.strptime(date_from, '%Y-%m-%d'))
        if date_to:
            query = query.filter(Patient.created_at <= datetime.strptime(date_to, '%Y-%m-%d'))
        
        patients = query.all()
        
        # Estatísticas por gênero
        gender_stats = db.session.query(
            Patient.gender,
            func.count(Patient.id)
        ).group_by(Patient.gender).all()
        
        # Estatísticas por status
        status_stats = db.session.query(
            Patient.status,
            func.count(Patient.id)
        ).group_by(Patient.status).all()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_patient_report', 'admin', None, True)
        
        return jsonify({
            'patient_report': {
                'total_patients': len(patients),
                'patients': [patient.to_dict() for patient in patients],
                'gender_statistics': dict(gender_stats),
                'status_statistics': dict(status_stats)
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_patient_report', 'admin', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@admin_bp.route('/reports/appointments', methods=['GET'])
@jwt_required()
def get_appointment_report():
    """Gera relatório de consultas"""
    try:
        # Parâmetros
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        professional_id = request.args.get('professional_id', type=int)
        
        # Query base
        query = Appointment.query
        
        # Aplicar filtros
        if date_from:
            query = query.filter(Appointment.appointment_date >= datetime.strptime(date_from, '%Y-%m-%d'))
        if date_to:
            query = query.filter(Appointment.appointment_date <= datetime.strptime(date_to, '%Y-%m-%d'))
        if professional_id:
            query = query.filter(Appointment.professional_id == professional_id)
        
        appointments = query.all()
        
        # Estatísticas por status
        status_stats = db.session.query(
            Appointment.status,
            func.count(Appointment.id)
        ).group_by(Appointment.status).all()
        
        # Estatísticas por tipo
        type_stats = db.session.query(
            Appointment.appointment_type,
            func.count(Appointment.id)
        ).group_by(Appointment.appointment_type).all()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_appointment_report', 'admin', None, True)
        
        return jsonify({
            'appointment_report': {
                'total_appointments': len(appointments),
                'appointments': [appointment.to_dict() for appointment in appointments],
                'status_statistics': dict(status_stats),
                'type_statistics': dict(type_stats)
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_appointment_report', 'admin', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@admin_bp.route('/reports/financial', methods=['GET'])
@jwt_required()
def get_financial_report():
    """Gera relatório financeiro"""
    try:
        # Parâmetros
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        # Query base para consultas
        appointment_query = Appointment.query
        
        # Aplicar filtros de data
        if date_from:
            appointment_query = appointment_query.filter(Appointment.appointment_date >= datetime.strptime(date_from, '%Y-%m-%d'))
        if date_to:
            appointment_query = appointment_query.filter(Appointment.appointment_date <= datetime.strptime(date_to, '%Y-%m-%d'))
        
        appointments = appointment_query.all()
        
        # Calcular receita total
        total_revenue = sum(appointment.price or 0 for appointment in appointments)
        
        # Calcular receita por status de pagamento
        paid_appointments = [a for a in appointments if a.payment_status == 'paid']
        pending_appointments = [a for a in appointments if a.payment_status == 'pending']
        
        paid_revenue = sum(appointment.price or 0 for appointment in paid_appointments)
        pending_revenue = sum(appointment.price or 0 for appointment in pending_appointments)
        
        # Query para leitos
        bed_query = HospitalBed.query.filter_by(status='occupied')
        if date_from:
            bed_query = bed_query.filter(HospitalBed.admission_date >= datetime.strptime(date_from, '%Y-%m-%d'))
        if date_to:
            bed_query = bed_query.filter(HospitalBed.admission_date <= datetime.strptime(date_to, '%Y-%m-%d'))
        
        occupied_beds = bed_query.all()
        
        # Calcular receita de leitos
        bed_revenue = sum(bed.daily_rate or 0 for bed in occupied_beds)
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_financial_report', 'admin', None, True)
        
        return jsonify({
            'financial_report': {
                'period': {
                    'from': date_from,
                    'to': date_to
                },
                'appointment_revenue': {
                    'total_revenue': total_revenue,
                    'paid_revenue': paid_revenue,
                    'pending_revenue': pending_revenue,
                    'total_appointments': len(appointments),
                    'paid_appointments': len(paid_appointments),
                    'pending_appointments': len(pending_appointments)
                },
                'bed_revenue': {
                    'total_revenue': bed_revenue,
                    'occupied_beds': len(occupied_beds)
                },
                'total_revenue': total_revenue + bed_revenue
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_financial_report', 'admin', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@admin_bp.route('/system/health', methods=['GET'])
@jwt_required()
def get_system_health():
    """Obtém status de saúde do sistema"""
    try:
        # Verificar conectividade do banco
        try:
            db.session.execute(db.text('SELECT 1'))
            database_status = 'healthy'
        except Exception:
            database_status = 'unhealthy'
        
        # Verificar tabelas principais
        table_counts = {
            'patients': Patient.query.count(),
            'professionals': Professional.query.count(),
            'appointments': Appointment.query.count(),
            'medical_records': MedicalRecord.query.count(),
            'prescriptions': Prescription.query.count(),
            'hospital_beds': HospitalBed.query.count(),
            'telemedicine_sessions': TelemedicineSession.query.count(),
            'audit_logs': AuditLog.query.count()
        }
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_system_health', 'admin', None, True)
        
        return jsonify({
            'system_health': {
                'status': 'healthy' if database_status == 'healthy' else 'unhealthy',
                'database': database_status,
                'timestamp': datetime.now().isoformat(),
                'table_counts': table_counts
            }
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'get_system_health', 'admin', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@admin_bp.route('/system/backup', methods=['POST'])
@jwt_required()
def create_backup():
    """Cria backup do sistema"""
    try:
        # Simular criação de backup
        backup_id = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'create_backup', 'admin', None, True)
        
        return jsonify({
            'message': 'Backup criado com sucesso',
            'backup_id': backup_id,
            'timestamp': datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        log_audit(None, None, None, 'create_backup', 'admin', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@admin_bp.route('/system/logs', methods=['GET'])
@jwt_required()
def get_system_logs():
    """Obtém logs do sistema"""
    try:
        # Parâmetros de paginação
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        
        # Filtros
        user_id = request.args.get('user_id', type=int)
        action = request.args.get('action')
        resource_type = request.args.get('resource_type')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        # Query base
        query = AuditLog.query
        
        # Aplicar filtros
        if user_id:
            query = query.filter(AuditLog.user_id == user_id)
        if action:
            query = query.filter(AuditLog.action == action)
        if resource_type:
            query = query.filter(AuditLog.resource_type == resource_type)
        if date_from:
            query = query.filter(AuditLog.created_at >= datetime.strptime(date_from, '%Y-%m-%d'))
        if date_to:
            query = query.filter(AuditLog.created_at <= datetime.strptime(date_to, '%Y-%m-%d'))
        
        # Ordenar por data de criação
        query = query.order_by(AuditLog.created_at.desc())
        
        # Paginação manual (compatível com SQLAlchemy 2.0+)
        total = query.count()
        offset = (page - 1) * per_page
        logs = query.offset(offset).limit(per_page).all()
        
        # Calcular informações de paginação
        total_pages = (total + per_page - 1) // per_page
        has_next = page < total_pages
        has_prev = page > 1
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'get_system_logs', 'admin', None, True)
        
        return jsonify({
            'system_logs': [log.to_dict() for log in logs],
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
        log_audit(None, None, None, 'get_system_logs', 'admin', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@admin_bp.route('/system/cleanup', methods=['POST'])
@jwt_required()
def cleanup_old_data():
    """Limpa dados antigos do sistema"""
    try:
        data = request.get_json() or {}
        days_to_keep = data.get('days_to_keep', 2555)  # 7 anos por padrão
        
        # Calcular data limite
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        # Limpar logs antigos
        deleted_logs = AuditLog.query.filter(AuditLog.created_at < cutoff_date).delete()
        
        db.session.commit()
        
        # Log de auditoria
        current_user_id = get_jwt_identity()
        log_audit(current_user_id, 'user', 'user', 'cleanup_old_data', 'admin', None, True)
        
        return jsonify({
            'message': 'Limpeza de dados concluída com sucesso',
            'deleted_logs': deleted_logs,
            'cutoff_date': cutoff_date.isoformat()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        log_audit(None, None, None, 'cleanup_old_data', 'admin', None, False, str(e))
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500 