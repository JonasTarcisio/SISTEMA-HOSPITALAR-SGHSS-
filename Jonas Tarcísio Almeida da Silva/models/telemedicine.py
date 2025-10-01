from models.database import db, BaseModel
from datetime import datetime

class TelemedicineSession(BaseModel):
    """Modelo de Sessão de Telemedicina"""
    __tablename__ = 'telemedicine_sessions'
    
    # Dados da sessão
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    professional_id = db.Column(db.Integer, db.ForeignKey('professionals.id'), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id'))
    
    # Dados da sessão
    session_date = db.Column(db.DateTime, nullable=False)
    duration = db.Column(db.Integer)  # Duração em minutos
    session_type = db.Column(db.String(50), nullable=False)  # consulta, retorno, emergência
    
    # Plataforma e link
    platform = db.Column(db.String(100), nullable=False)  # Zoom, Teams, Google Meet, etc.
    meeting_link = db.Column(db.String(500), nullable=False)
    meeting_id = db.Column(db.String(100))
    meeting_password = db.Column(db.String(100))
    
    # Status da sessão
    status = db.Column(db.String(20), default='scheduled')  # scheduled, in_progress, completed, cancelled, no_show
    
    # Dados de qualidade
    video_quality = db.Column(db.String(20))  # excellent, good, fair, poor
    audio_quality = db.Column(db.String(20))  # excellent, good, fair, poor
    connection_stability = db.Column(db.String(20))  # stable, unstable, disconnected
    
    # Dados clínicos
    symptoms_discussed = db.Column(db.Text)
    diagnosis_made = db.Column(db.Text)
    treatment_prescribed = db.Column(db.Text)
    follow_up_required = db.Column(db.Boolean, default=False)
    follow_up_date = db.Column(db.DateTime)
    
    # Dados de segurança
    is_encrypted = db.Column(db.Boolean, default=True)
    encryption_type = db.Column(db.String(50))
    session_recording = db.Column(db.Boolean, default=False)
    recording_url = db.Column(db.String(500))
    
    # Observações
    notes = db.Column(db.Text)
    technical_issues = db.Column(db.Text)
    
    def to_dict(self):
        """Converte a sessão para dicionário"""
        base_dict = super().to_dict()
        return {
            **base_dict,
            'patient_id': self.patient_id,
            'professional_id': self.professional_id,
            'appointment_id': self.appointment_id,
            'session_date': self.session_date.isoformat() if self.session_date else None,
            'duration': self.duration,
            'session_type': self.session_type,
            'platform': self.platform,
            'meeting_link': self.meeting_link,
            'meeting_id': self.meeting_id,
            'meeting_password': self.meeting_password,
            'status': self.status,
            'video_quality': self.video_quality,
            'audio_quality': self.audio_quality,
            'connection_stability': self.connection_stability,
            'symptoms_discussed': self.symptoms_discussed,
            'diagnosis_made': self.diagnosis_made,
            'treatment_prescribed': self.treatment_prescribed,
            'follow_up_required': self.follow_up_required,
            'follow_up_date': self.follow_up_date.isoformat() if self.follow_up_date else None,
            'is_encrypted': self.is_encrypted,
            'encryption_type': self.encryption_type,
            'session_recording': self.session_recording,
            'recording_url': self.recording_url,
            'notes': self.notes,
            'technical_issues': self.technical_issues
        }
    
    def is_active(self):
        """Verifica se a sessão está ativa"""
        return self.status == 'in_progress'
    
    def can_start(self):
        """Verifica se a sessão pode ser iniciada"""
        return self.status == 'scheduled' and datetime.now() >= self.session_date
    
    def is_completed(self):
        """Verifica se a sessão foi concluída"""
        return self.status == 'completed' 