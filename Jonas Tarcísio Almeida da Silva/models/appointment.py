from models.database import db, BaseModel
from datetime import datetime

class Appointment(BaseModel):
    """Modelo de Consulta/Agendamento"""
    __tablename__ = 'appointments'
    
    # Dados da consulta
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    professional_id = db.Column(db.Integer, db.ForeignKey('professionals.id'), nullable=False)
    
    # Data e hora
    appointment_date = db.Column(db.DateTime, nullable=False)
    duration = db.Column(db.Integer, default=30)  # duração em minutos
    
    # Tipo de consulta
    appointment_type = db.Column(db.String(50), nullable=False)  # consulta, exame, retorno, emergência
    modality = db.Column(db.String(20), default='presencial')  # presencial, telemedicina
    
    # Status da consulta
    status = db.Column(db.String(20), default='scheduled')  # scheduled, confirmed, in_progress, completed, cancelled, no_show
    
    # Dados da consulta
    symptoms = db.Column(db.Text)
    diagnosis = db.Column(db.Text)
    treatment_plan = db.Column(db.Text)
    notes = db.Column(db.Text)
    
    # Dados financeiros
    price = db.Column(db.Numeric(10, 2))
    payment_status = db.Column(db.String(20), default='pending')  # pending, paid, cancelled
    
    # Dados de telemedicina
    telemedicine_link = db.Column(db.String(500))
    telemedicine_platform = db.Column(db.String(100))
    
    def to_dict(self):
        """Converte a consulta para dicionário"""
        base_dict = super().to_dict()
        return {
            **base_dict,
            'patient_id': self.patient_id,
            'professional_id': self.professional_id,
            'appointment_date': self.appointment_date.isoformat() if self.appointment_date else None,
            'duration': self.duration,
            'appointment_type': self.appointment_type,
            'modality': self.modality,
            'status': self.status,
            'symptoms': self.symptoms,
            'diagnosis': self.diagnosis,
            'treatment_plan': self.treatment_plan,
            'notes': self.notes,
            'price': float(self.price) if self.price else None,
            'payment_status': self.payment_status,
            'telemedicine_link': self.telemedicine_link,
            'telemedicine_platform': self.telemedicine_platform
        }
    
    def is_overdue(self):
        """Verifica se a consulta está atrasada"""
        if self.appointment_date and self.status in ['scheduled', 'confirmed']:
            return datetime.now() > self.appointment_date
        return False
    
    def can_be_cancelled(self):
        """Verifica se a consulta pode ser cancelada"""
        return self.status in ['scheduled', 'confirmed'] 