from models.database import db, BaseModel
from datetime import datetime

class Patient(BaseModel):
    """Modelo de Paciente"""
    __tablename__ = 'patients'
    
    # Dados pessoais
    cpf = db.Column(db.String(14), unique=True, nullable=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    birth_date = db.Column(db.Date, nullable=True)
    gender = db.Column(db.String(10), nullable=True)  # M, F, O
    marital_status = db.Column(db.String(20))
    
    # Endereço
    address = db.Column(db.String(200))
    city = db.Column(db.String(100))
    state = db.Column(db.String(2))
    zip_code = db.Column(db.String(10))
    
    # Dados médicos
    blood_type = db.Column(db.String(5))  # A+, A-, B+, B-, AB+, AB-, O+, O-
    allergies = db.Column(db.Text)
    chronic_diseases = db.Column(db.Text)
    emergency_contact_name = db.Column(db.String(100))
    emergency_contact_phone = db.Column(db.String(20))
    emergency_contact_relationship = db.Column(db.String(50))
    
    # Dados do plano de saúde
    health_insurance = db.Column(db.String(100))
    health_insurance_number = db.Column(db.String(50))
    
    # Status
    status = db.Column(db.String(20), default='active')  # active, inactive, deceased
    
    def to_dict(self):
        """Converte o paciente para dicionário"""
        base_dict = super().to_dict()
        return {
            **base_dict,
            'cpf': self.cpf,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'birth_date': self.birth_date.isoformat() if self.birth_date else None,
            'gender': self.gender,
            'marital_status': self.marital_status,
            'address': self.address,
            'city': self.city,
            'state': self.state,
            'zip_code': self.zip_code,
            'blood_type': self.blood_type,
            'allergies': self.allergies,
            'chronic_diseases': self.chronic_diseases,
            'emergency_contact_name': self.emergency_contact_name,
            'emergency_contact_phone': self.emergency_contact_phone,
            'emergency_contact_relationship': self.emergency_contact_relationship,
            'health_insurance': self.health_insurance,
            'health_insurance_number': self.health_insurance_number,
            'status': self.status
        }
    
    def calculate_age(self):
        """Calcula a idade do paciente"""
        if self.birth_date:
            today = datetime.now().date()
            age = today.year - self.birth_date.year
            if today.month < self.birth_date.month or (today.month == self.birth_date.month and today.day < self.birth_date.day):
                age -= 1
            return age
        return None 