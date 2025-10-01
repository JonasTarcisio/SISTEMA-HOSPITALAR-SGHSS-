from models.database import db
from models.patient import Patient
from models.professional import Professional
from models.hospital_bed import HospitalBed
from flask_bcrypt import Bcrypt
from datetime import datetime, date, timezone

bcrypt = Bcrypt()

def create_initial_data():
    """Cria dados iniciais para o sistema"""
    try:
        # Verificar se já existem dados
        if Professional.query.count() > 0:
            print("Dados iniciais já existem. Pulando criação...")
            return
        
        print("Criando dados iniciais...")
        
        # Criar profissionais de saúde
        professionals = [
            {
                'cpf': '123.456.789-01',
                'name': 'Dr. João Silva',
                'email': 'joao.silva@vidaplus.com',
                'phone': '(11) 99999-1111',
                'birth_date': date(1980, 5, 15),
                'gender': 'M',
                'crm': '12345-SP',
                'specialty': 'Cardiologia',
                'professional_type': 'médico',
                'department': 'Cardiologia',
                'address': 'Rua das Flores, 123',
                'city': 'São Paulo',
                'state': 'SP',
                'zip_code': '01234-567',
                'hire_date': date(2020, 1, 15),
                'work_schedule': 'Segunda a Sexta, 8h às 18h',
                'salary': 15000.00,
                'username': 'joao.silva',
                'password_hash': bcrypt.generate_password_hash('123456').decode('utf-8'),
                'role': 'admin'
            },
            {
                'cpf': '987.654.321-02',
                'name': 'Dra. Maria Santos',
                'email': 'maria.santos@vidaplus.com',
                'phone': '(11) 99999-2222',
                'birth_date': date(1985, 8, 20),
                'gender': 'F',
                'crm': '54321-SP',
                'specialty': 'Pediatria',
                'professional_type': 'médico',
                'department': 'Pediatria',
                'address': 'Av. Paulista, 456',
                'city': 'São Paulo',
                'state': 'SP',
                'zip_code': '01310-100',
                'hire_date': date(2021, 3, 10),
                'work_schedule': 'Segunda a Sexta, 9h às 17h',
                'salary': 12000.00,
                'username': 'maria.santos',
                'password_hash': bcrypt.generate_password_hash('123456').decode('utf-8'),
                'role': 'professional'
            },
            {
                'cpf': '111.222.333-44',
                'name': 'Enf. Carlos Oliveira',
                'email': 'carlos.oliveira@vidaplus.com',
                'phone': '(11) 99999-3333',
                'birth_date': date(1990, 12, 5),
                'gender': 'M',
                'crm': 'ENF-001',
                'specialty': 'Enfermagem Geral',
                'professional_type': 'enfermeiro',
                'department': 'Enfermaria',
                'address': 'Rua Augusta, 789',
                'city': 'São Paulo',
                'state': 'SP',
                'zip_code': '01212-000',
                'hire_date': date(2022, 6, 1),
                'work_schedule': 'Plantão 12x36',
                'salary': 8000.00,
                'username': 'carlos.oliveira',
                'password_hash': bcrypt.generate_password_hash('123456').decode('utf-8'),
                'role': 'professional'
            }
        ]
        
        for prof_data in professionals:
            professional = Professional(**prof_data)
            db.session.add(professional)
        
        # Criar pacientes
        patients = [
            {
                'cpf': '555.666.777-88',
                'name': 'Ana Costa',
                'email': 'ana.costa@email.com',
                'phone': '(11) 88888-1111',
                'birth_date': date(1995, 3, 10),
                'gender': 'F',
                'marital_status': 'solteira',
                'address': 'Rua Consolação, 100',
                'city': 'São Paulo',
                'state': 'SP',
                'zip_code': '01302-001',
                'blood_type': 'A+',
                'allergies': 'Penicilina',
                'chronic_diseases': 'Hipertensão',
                'emergency_contact_name': 'João Costa',
                'emergency_contact_phone': '(11) 88888-2222',
                'emergency_contact_relationship': 'Pai',
                'health_insurance': 'Unimed',
                'health_insurance_number': '123456789'
            },
            {
                'cpf': '999.888.777-66',
                'name': 'Pedro Almeida',
                'email': 'pedro.almeida@email.com',
                'phone': '(11) 88888-3333',
                'birth_date': date(1988, 7, 22),
                'gender': 'M',
                'marital_status': 'casado',
                'address': 'Av. Brigadeiro Faria Lima, 200',
                'city': 'São Paulo',
                'state': 'SP',
                'zip_code': '01452-002',
                'blood_type': 'O+',
                'allergies': 'Nenhuma',
                'chronic_diseases': 'Diabetes tipo 2',
                'emergency_contact_name': 'Maria Almeida',
                'emergency_contact_phone': '(11) 88888-4444',
                'emergency_contact_relationship': 'Esposa',
                'health_insurance': 'Amil',
                'health_insurance_number': '987654321'
            },
            {
                'cpf': '333.444.555-66',
                'name': 'Lucia Ferreira',
                'email': 'lucia.ferreira@email.com',
                'phone': '(11) 88888-5555',
                'birth_date': date(1975, 11, 15),
                'gender': 'F',
                'marital_status': 'divorciada',
                'address': 'Rua Oscar Freire, 300',
                'city': 'São Paulo',
                'state': 'SP',
                'zip_code': '01426-003',
                'blood_type': 'B+',
                'allergies': 'Dipirona',
                'chronic_diseases': 'Asma',
                'emergency_contact_name': 'Roberto Ferreira',
                'emergency_contact_phone': '(11) 88888-6666',
                'emergency_contact_relationship': 'Filho',
                'health_insurance': 'SulAmérica',
                'health_insurance_number': '456789123'
            }
        ]
        
        for patient_data in patients:
            patient = Patient(**patient_data)
            db.session.add(patient)
        
        # Criar leitos hospitalares
        hospital_beds = [
            {
                'bed_number': '101-A',
                'room_number': '101',
                'floor': '1',
                'wing': 'A',
                'bed_type': 'UTI',
                'specialty': 'UTI Geral',
                'equipment': 'Ventilador, Monitor Multiparamétrico, Bomba de Infusão',
                'status': 'available',
                'daily_rate': 2500.00,
                'insurance_coverage': True
            },
            {
                'bed_number': '101-B',
                'room_number': '101',
                'floor': '1',
                'wing': 'A',
                'bed_type': 'UTI',
                'specialty': 'UTI Geral',
                'equipment': 'Ventilador, Monitor Multiparamétrico, Bomba de Infusão',
                'status': 'available',
                'daily_rate': 2500.00,
                'insurance_coverage': True
            },
            {
                'bed_number': '201-A',
                'room_number': '201',
                'floor': '2',
                'wing': 'A',
                'bed_type': 'enfermaria',
                'specialty': 'Clínica Médica',
                'equipment': 'Monitor Cardíaco, Oxímetro',
                'status': 'available',
                'daily_rate': 800.00,
                'insurance_coverage': True
            },
            {
                'bed_number': '201-B',
                'room_number': '201',
                'floor': '2',
                'wing': 'A',
                'bed_type': 'enfermaria',
                'specialty': 'Clínica Médica',
                'equipment': 'Monitor Cardíaco, Oxímetro',
                'status': 'available',
                'daily_rate': 800.00,
                'insurance_coverage': True
            },
            {
                'bed_number': '301-A',
                'room_number': '301',
                'floor': '3',
                'wing': 'A',
                'bed_type': 'enfermaria',
                'specialty': 'Pediatria',
                'equipment': 'Monitor Pediátrico, Oxímetro',
                'status': 'available',
                'daily_rate': 600.00,
                'insurance_coverage': True
            },
            {
                'bed_number': '401-A',
                'room_number': '401',
                'floor': '4',
                'wing': 'A',
                'bed_type': 'isolamento',
                'specialty': 'Infectologia',
                'equipment': 'Ventilador, Monitor Multiparamétrico, Pressão Negativa',
                'status': 'available',
                'daily_rate': 3000.00,
                'insurance_coverage': True
            }
        ]
        
        for bed_data in hospital_beds:
            hospital_bed = HospitalBed(**bed_data)
            db.session.add(hospital_bed)
        
        # Commit das alterações
        db.session.commit()
        
        print("Dados iniciais criados com sucesso!")
        print(f"- {len(professionals)} profissionais criados")
        print(f"- {len(patients)} pacientes criados")
        print(f"- {len(hospital_beds)} leitos criados")
        
    except Exception as e:
        db.session.rollback()
        print(f"Erro ao criar dados iniciais: {e}")
        raise 