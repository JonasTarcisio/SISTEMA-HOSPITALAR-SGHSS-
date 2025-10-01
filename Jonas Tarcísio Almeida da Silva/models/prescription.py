from models.database import db, BaseModel
from datetime import datetime

class Prescription(BaseModel):
    """Modelo de Prescrição Médica"""
    __tablename__ = 'prescriptions'
    
    # Dados da prescrição
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    professional_id = db.Column(db.Integer, db.ForeignKey('professionals.id'), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id'))
    
    # Dados da prescrição
    prescription_type = db.Column(db.String(50), nullable=False)  # medicamento, exame, procedimento
    prescription_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    valid_until = db.Column(db.DateTime)  # Data de validade
    
    # Medicamentos
    medications = db.Column(db.Text)  # Lista de medicamentos em JSON
    dosage_instructions = db.Column(db.Text)  # Instruções de dosagem
    administration_route = db.Column(db.String(50))  # Via de administração
    frequency = db.Column(db.String(100))  # Frequência de administração
    duration = db.Column(db.String(100))  # Duração do tratamento
    
    # Exames
    exams_requested = db.Column(db.Text)  # Exames solicitados
    exam_instructions = db.Column(db.Text)  # Instruções para exames
    
    # Procedimentos
    procedures = db.Column(db.Text)  # Procedimentos solicitados
    procedure_instructions = db.Column(db.Text)  # Instruções para procedimentos
    
    # Observações
    observations = db.Column(db.Text)  # Observações gerais
    contraindications = db.Column(db.Text)  # Contraindicações
    side_effects = db.Column(db.Text)  # Efeitos colaterais
    
    # Status
    status = db.Column(db.String(20), default='active')  # active, completed, cancelled, expired
    
    # Dados de segurança
    is_digital_signature = db.Column(db.Boolean, default=True)
    digital_signature_hash = db.Column(db.String(255))
    
    def to_dict(self):
        """Converte a prescrição para dicionário"""
        import json
        
        base_dict = super().to_dict()
        
        # Tentar fazer parse de campos JSON para listas
        def parse_json_field(field_value):
            if isinstance(field_value, str) and field_value:
                try:
                    return json.loads(field_value)
                except (json.JSONDecodeError, ValueError):
                    return field_value
            return field_value
        
        return {
            **base_dict,
            'patient_id': self.patient_id,
            'professional_id': self.professional_id,
            'appointment_id': self.appointment_id,
            'prescription_type': self.prescription_type,
            'prescription_date': self.prescription_date.isoformat() if self.prescription_date else None,
            'valid_until': self.valid_until.isoformat() if self.valid_until else None,
            'medications': parse_json_field(self.medications),
            'dosage_instructions': self.dosage_instructions,
            'administration_route': self.administration_route,
            'frequency': self.frequency,
            'duration': self.duration,
            'exams_requested': parse_json_field(self.exams_requested),
            'exam_instructions': self.exam_instructions,
            'procedures': parse_json_field(self.procedures),
            'procedure_instructions': self.procedure_instructions,
            'observations': self.observations,
            'contraindications': self.contraindications,
            'side_effects': self.side_effects,
            'status': self.status,
            'is_digital_signature': self.is_digital_signature,
            'digital_signature_hash': self.digital_signature_hash,
            'patient_name': self.patient.name if self.patient else None,
            'professional_name': self.professional.name if self.professional else None
        }
    
    def is_valid(self):
        """Verifica se a prescrição ainda é válida"""
        if self.valid_until:
            return datetime.now() < self.valid_until
        return True
    
    def is_expired(self):
        """Verifica se a prescrição expirou"""
        return not self.is_valid() 