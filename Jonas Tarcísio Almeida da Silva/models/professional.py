from models.database import db, BaseModel
from datetime import datetime

class Professional(BaseModel):
    """Modelo de Profissional de Saúde"""
    __tablename__ = 'professionals'
    
    # Dados pessoais
    cpf = db.Column(db.String(14), unique=True, nullable=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    birth_date = db.Column(db.Date, nullable=True)
    gender = db.Column(db.String(10), nullable=True)  # M, F, O
    
    # Dados profissionais
    crm = db.Column(db.String(20), unique=True, nullable=True)  # Registro profissional
    specialty = db.Column(db.String(100), nullable=False)
    professional_type = db.Column(db.String(50), nullable=True)  # médico, enfermeiro, técnico
    department = db.Column(db.String(100))
    
    # Endereço
    address = db.Column(db.String(200))
    city = db.Column(db.String(100))
    state = db.Column(db.String(2))
    zip_code = db.Column(db.String(10))
    
    # Dados de trabalho
    hire_date = db.Column(db.Date, nullable=True)
    work_schedule = db.Column(db.String(200))  # Horário de trabalho
    salary = db.Column(db.Numeric(10, 2))
    status = db.Column(db.String(20), default='active')  # active, inactive, vacation, suspended
    
    # Credenciais de acesso
    username = db.Column(db.String(50), unique=True, nullable=True)
    password_hash = db.Column(db.String(255), nullable=True)
    role = db.Column(db.String(20), default='professional')  # admin, professional, nurse, technician
    
    def to_dict(self):
        """Converte o profissional para dicionário"""
        base_dict = super().to_dict()
        return {
            **base_dict,
            'cpf': self.cpf,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'birth_date': self.birth_date.isoformat() if self.birth_date else None,
            'gender': self.gender,
            'crm': self.crm,
            'specialty': self.specialty,
            'professional_type': self.professional_type,
            'department': self.department,
            'address': self.address,
            'city': self.city,
            'state': self.state,
            'zip_code': self.zip_code,
            'hire_date': self.hire_date.isoformat() if self.hire_date else None,
            'work_schedule': self.work_schedule,
            'salary': float(self.salary) if self.salary else None,
            'status': self.status,
            'username': self.username,
            'role': self.role
        }
    
    def calculate_experience_years(self):
        """Calcula anos de experiência"""
        if self.hire_date:
            today = datetime.now().date()
            experience = today.year - self.hire_date.year
            if today.month < self.hire_date.month or (today.month == self.hire_date.month and today.day < self.hire_date.day):
                experience -= 1
            return experience
        return None 