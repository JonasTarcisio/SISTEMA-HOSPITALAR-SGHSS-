from models.database import db, BaseModel
from datetime import datetime

class MedicalRecord(BaseModel):
    """Modelo de Prontuário Médico"""
    __tablename__ = 'medical_records'
    
    # Dados da consulta
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    professional_id = db.Column(db.Integer, db.ForeignKey('professionals.id'), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id'))
    
    # Dados clínicos
    chief_complaint = db.Column(db.Text, nullable=False)  # Queixa principal
    history_of_present_illness = db.Column(db.Text)  # História da doença atual
    past_medical_history = db.Column(db.Text)  # Histórico médico anterior
    family_history = db.Column(db.Text)  # Histórico familiar
    social_history = db.Column(db.Text)  # Histórico social
    
    # Exame físico
    vital_signs = db.Column(db.Text)  # Sinais vitais
    physical_examination = db.Column(db.Text)  # Exame físico
    laboratory_results = db.Column(db.Text)  # Resultados laboratoriais
    imaging_results = db.Column(db.Text)  # Resultados de imagem
    
    # Diagnóstico e tratamento
    diagnosis = db.Column(db.Text)  # Diagnóstico
    differential_diagnosis = db.Column(db.Text)  # Diagnóstico diferencial
    treatment_plan = db.Column(db.Text)  # Plano de tratamento
    medications_prescribed = db.Column(db.Text)  # Medicamentos prescritos
    
    # Evolução
    clinical_evolution = db.Column(db.Text)  # Evolução clínica
    complications = db.Column(db.Text)  # Complicações
    follow_up_plan = db.Column(db.Text)  # Plano de acompanhamento
    
    # Dados de segurança
    is_confidential = db.Column(db.Boolean, default=True)
    access_level = db.Column(db.String(20), default='restricted')  # public, restricted, confidential
    
    def to_dict(self):
        """Converte o prontuário para dicionário"""
        base_dict = super().to_dict()
        return {
            **base_dict,
            'patient_id': self.patient_id,
            'professional_id': self.professional_id,
            'appointment_id': self.appointment_id,
            'chief_complaint': self.chief_complaint,
            'history_of_present_illness': self.history_of_present_illness,
            'past_medical_history': self.past_medical_history,
            'family_history': self.family_history,
            'social_history': self.social_history,
            'vital_signs': self.vital_signs,
            'physical_examination': self.physical_examination,
            'laboratory_results': self.laboratory_results,
            'imaging_results': self.imaging_results,
            'diagnosis': self.diagnosis,
            'differential_diagnosis': self.differential_diagnosis,
            'treatment_plan': self.treatment_plan,
            'medications_prescribed': self.medications_prescribed,
            'clinical_evolution': self.clinical_evolution,
            'complications': self.complications,
            'follow_up_plan': self.follow_up_plan,
            'is_confidential': self.is_confidential,
            'access_level': self.access_level,
            'patient_name': self.patient.name if self.patient else None,
            'professional_name': self.professional.name if self.professional else None
        } 