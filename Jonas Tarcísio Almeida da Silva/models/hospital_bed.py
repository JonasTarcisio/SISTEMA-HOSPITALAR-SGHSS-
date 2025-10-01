from models.database import db, BaseModel
from datetime import datetime

class HospitalBed(BaseModel):
    """Modelo de Leito Hospitalar"""
    __tablename__ = 'hospital_beds'
    
    # Dados do leito
    bed_number = db.Column(db.String(20), unique=True, nullable=False)
    room_number = db.Column(db.String(20), nullable=False)
    floor = db.Column(db.String(10), nullable=False)
    wing = db.Column(db.String(20), nullable=False)
    
    # Tipo de leito
    bed_type = db.Column(db.String(50), nullable=False)  # UTI, enfermaria, isolamento, pediátrico
    specialty = db.Column(db.String(100))  # Especialidade médica
    equipment = db.Column(db.String(500))  # Equipamentos disponíveis
    
    # Status do leito
    status = db.Column(db.String(20), default='available')  # available, occupied, maintenance, reserved
    current_patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'))
    
    # Dados de ocupação
    admission_date = db.Column(db.DateTime)  # Data de admissão
    expected_discharge_date = db.Column(db.DateTime)  # Data prevista de alta
    actual_discharge_date = db.Column(db.DateTime)  # Data real de alta
    
    # Dados financeiros
    daily_rate = db.Column(db.Numeric(10, 2))  # Taxa diária
    insurance_coverage = db.Column(db.Boolean, default=False)  # Cobertura por convênio
    
    # Dados de manutenção
    last_maintenance_date = db.Column(db.DateTime)
    next_maintenance_date = db.Column(db.DateTime)
    maintenance_notes = db.Column(db.Text)
    
    def to_dict(self):
        """Converte o leito para dicionário"""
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
            'bed_number': self.bed_number,
            'room_number': self.room_number,
            'floor': self.floor,
            'wing': self.wing,
            'bed_type': self.bed_type,
            'specialty': self.specialty,
            'equipment': parse_json_field(self.equipment),
            'status': self.status,
            'current_patient_id': self.current_patient_id,
            'admission_date': self.admission_date.isoformat() if self.admission_date else None,
            'expected_discharge_date': self.expected_discharge_date.isoformat() if self.expected_discharge_date else None,
            'actual_discharge_date': self.actual_discharge_date.isoformat() if self.actual_discharge_date else None,
            'daily_rate': float(self.daily_rate) if self.daily_rate else None,
            'insurance_coverage': self.insurance_coverage,
            'last_maintenance_date': self.last_maintenance_date.isoformat() if self.last_maintenance_date else None,
            'next_maintenance_date': self.next_maintenance_date.isoformat() if self.next_maintenance_date else None,
            'maintenance_notes': self.maintenance_notes
        }
    
    def is_available(self):
        """Verifica se o leito está disponível"""
        return self.status == 'available'
    
    def is_occupied(self):
        """Verifica se o leito está ocupado"""
        return self.status == 'occupied'
    
    def calculate_occupation_days(self):
        """Calcula dias de ocupação"""
        if self.admission_date and self.actual_discharge_date:
            return (self.actual_discharge_date - self.admission_date).days
        elif self.admission_date:
            return (datetime.now() - self.admission_date).days
        return 0 