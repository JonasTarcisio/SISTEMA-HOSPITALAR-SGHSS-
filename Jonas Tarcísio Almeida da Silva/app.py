from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_bcrypt import Bcrypt
from flask_mail import Mail
from datetime import timedelta, datetime, timezone
import os
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv('config.env')

# Importar modelos e rotas
from models.database import db
from models.patient import Patient
from models.professional import Professional
from models.appointment import Appointment
from models.medical_record import MedicalRecord
from models.prescription import Prescription
from models.hospital_bed import HospitalBed
from models.telemedicine import TelemedicineSession
from models.audit_log import AuditLog

# Importar rotas
from routes.auth_routes import auth_bp
from routes.patient_routes import patient_bp
from routes.professional_routes import professional_bp
from routes.appointment_routes import appointment_bp
from routes.medical_record_routes import medical_record_bp
from routes.prescription_routes import prescription_bp
from routes.hospital_bed_routes import hospital_bed_bp
from routes.telemedicine_routes import telemedicine_bp
from routes.admin_routes import admin_bp
from routes.audit_routes import audit_bp

def create_app():
    app = Flask(__name__)
    
    # Configurações básicas
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'sua-chave-secreta-aqui')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///hospital.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Configurações JWT
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=1)
    app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(days=30)
    
    # Configurações de email
    app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
    app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
    app.config['MAIL_USE_TLS'] = True
    app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
    app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
    
    # Inicializar extensões
    CORS(app)
    db.init_app(app)
    jwt = JWTManager(app)
    bcrypt = Bcrypt(app)
    mail = Mail(app)
    
    # Registrar blueprints
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(patient_bp, url_prefix='/api/patients')
    app.register_blueprint(professional_bp, url_prefix='/api/professionals')
    app.register_blueprint(appointment_bp, url_prefix='/api/appointments')
    app.register_blueprint(medical_record_bp, url_prefix='/api/medical-records')
    app.register_blueprint(prescription_bp, url_prefix='/api/prescriptions')
    app.register_blueprint(hospital_bed_bp, url_prefix='/api/hospital-beds')
    app.register_blueprint(telemedicine_bp, url_prefix='/api/telemedicine')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    app.register_blueprint(audit_bp, url_prefix='/api/audit')
    
    # Rota de teste
    @app.route('/')
    def home():
        return jsonify({
            'message': 'Sistema de Gestão Hospitalar e de Serviços de Saúde (SGHSS)',
            'version': '1.0.0',
            'status': 'online',
            'endpoints': {
                'auth': '/api/auth',
                'patients': '/api/patients',
                'professionals': '/api/professionals',
                'appointments': '/api/appointments',
                'medical_records': '/api/medical-records',
                'prescriptions': '/api/prescriptions',
                'hospital_beds': '/api/hospital-beds',
                'telemedicine': '/api/telemedicine',
                'admin': '/api/admin',
                'audit': '/api/audit'
            }
        })
    
    # Rota de health check
    @app.route('/health')
    def health_check():
        try:
            # Testar conexão com banco
            db.session.execute(db.text('SELECT 1'))
            db_status = 'connected'
        except Exception as e:
            db_status = f'error: {str(e)}'
        
        return jsonify({
            'status': 'healthy',
            'database': db_status,
            'timestamp': datetime.now(timezone.utc).isoformat()
        })
    
    # Criar tabelas no banco de dados
    with app.app_context():
        try:
            db.create_all()
            print("Tabelas criadas com sucesso!")
            
            # Criar dados iniciais se necessário
            from utils.seed_data import create_initial_data
            create_initial_data()
        except Exception as e:
            print(f"Erro ao inicializar banco: {e}")
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=8080) 