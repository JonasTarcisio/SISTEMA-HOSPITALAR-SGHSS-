from models.database import db, BaseModel
from datetime import datetime

class AuditLog(BaseModel):
    """Modelo de Log de Auditoria"""
    __tablename__ = 'audit_logs'
    
    # Dados do usuário
    user_id = db.Column(db.Integer)
    user_type = db.Column(db.String(20))  # patient, professional, admin
    username = db.Column(db.String(100))
    ip_address = db.Column(db.String(45))  # IPv4 ou IPv6
    user_agent = db.Column(db.String(500))
    
    # Dados da ação
    action = db.Column(db.String(100), nullable=False)  # login, logout, create, read, update, delete
    resource_type = db.Column(db.String(50))  # patient, professional, appointment, etc.
    resource_id = db.Column(db.Integer)
    resource_name = db.Column(db.String(200))
    
    # Dados da operação
    operation_type = db.Column(db.String(20))  # create, read, update, delete, access
    operation_details = db.Column(db.Text)  # Detalhes da operação
    old_values = db.Column(db.Text)  # Valores anteriores (JSON)
    new_values = db.Column(db.Text)  # Novos valores (JSON)
    
    # Dados de segurança
    session_id = db.Column(db.String(100))
    request_id = db.Column(db.String(100))
    is_successful = db.Column(db.Boolean, default=True)
    error_message = db.Column(db.Text)
    
    # Dados de localização
    location = db.Column(db.String(200))
    device_type = db.Column(db.String(50))  # desktop, mobile, tablet
    browser = db.Column(db.String(100))
    os = db.Column(db.String(100))
    
    # Dados de compliance
    lgpd_compliant = db.Column(db.Boolean, default=True)
    data_category = db.Column(db.String(50))  # personal, health, financial
    retention_period = db.Column(db.Integer)  # Período de retenção em dias
    
    def to_dict(self):
        """Converte o log para dicionário"""
        base_dict = super().to_dict()
        return {
            **base_dict,
            'user_id': self.user_id,
            'user_type': self.user_type,
            'username': self.username,
            'ip_address': self.ip_address,
            'user_agent': self.user_agent,
            'action': self.action,
            'resource_type': self.resource_type,
            'resource_id': self.resource_id,
            'resource_name': self.resource_name,
            'operation_type': self.operation_type,
            'operation_details': self.operation_details,
            'old_values': self.old_values,
            'new_values': self.new_values,
            'session_id': self.session_id,
            'request_id': self.request_id,
            'is_successful': self.is_successful,
            'error_message': self.error_message,
            'location': self.location,
            'device_type': self.device_type,
            'browser': self.browser,
            'os': self.os,
            'lgpd_compliant': self.lgpd_compliant,
            'data_category': self.data_category,
            'retention_period': self.retention_period
        }
    
    def is_sensitive_data_access(self):
        """Verifica se é acesso a dados sensíveis"""
        sensitive_resources = ['patient', 'medical_record', 'prescription']
        return self.resource_type in sensitive_resources
    
    def is_lgpd_compliant(self):
        """Verifica se a ação está em conformidade com a LGPD"""
        return self.lgpd_compliant
    
    def should_be_retained(self):
        """Verifica se o log deve ser retido"""
        if self.retention_period:
            days_since_creation = (datetime.now() - self.created_at).days
            return days_since_creation <= self.retention_period
        return True 