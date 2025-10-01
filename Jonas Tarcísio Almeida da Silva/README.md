# Sistema de Gestão Hospitalar e de Serviços de Saúde (SGHSS)

## 🏥 **Descrição**
Sistema completo de gestão hospitalar com funcionalidades CRUD para pacientes, profissionais de saúde e consultas médicas.

## 🚀 **Funcionalidades Principais**

### **Pacientes**
- ✅ Criar, listar, buscar, atualizar e deletar pacientes
- ✅ Validação de CPF único (opcional)
- ✅ Gestão de dados pessoais e médicos

### **Profissionais de Saúde**
- ✅ Cadastro de médicos, enfermeiros e técnicos
- ✅ CRM único gerado automaticamente
- ✅ Especialidades e departamentos

### **Consultas Médicas**
- ✅ Agendamento de consultas
- ✅ Verificação de disponibilidade
- ✅ Gestão de status (agendada, confirmada, em andamento, concluída, cancelada)
- ✅ Suporte a telemedicina

## 🛠️ **Tecnologias**
- **Backend**: Flask (Python)
- **Banco de Dados**: SQLite com SQLAlchemy
- **ORM**: Flask-SQLAlchemy 2.0+
- **Logs**: Sistema de auditoria completo

## 📋 **Pré-requisitos**
- Python 3.8+
- pip (gerenciador de pacotes Python)

## ⚙️ **Instalação**

### 1. **Clonar o repositório**
```bash
git clone <url-do-repositorio>
cd "Jonar Silva"
```

### 2. **Instalar dependências**
```bash
pip install -r requirements.txt
```

### 3. **Configurar ambiente**
```bash
# Copiar arquivo de exemplo
copy env.example config.env

```

### 4. **Executar o sistema**
```bash
python app.py
```

O sistema estará disponível em: `http://localhost:8080`

## 🧪 **Testando o Sistema**

### **Opção 1: Script Python Automatizado (Recomendado)**
```bash
python teste_final.py
```

### **Opção 2: Postman (Manual)**
1. **Importar coleção**: `SGHSS_Teste_Final.json`
2. **Importar ambiente**: `SGHSS_Teste_Final_Environment.json`
3. **Selecionar ambiente**: "SGHSS - Ambiente de Teste Final"
4. **Executar testes**: Todos os endpoints CRUD

## 📡 **Endpoints da API**

### **🏥 Sistema**
- `GET /health` - Verificação de saúde do sistema
- `GET /` - Página inicial

### **👥 Pacientes**
- `GET /api/patients` - Listar pacientes (com paginação)
- `GET /api/patients/<id>` - Buscar paciente específico
- `POST /api/patients` - Criar novo paciente
- `PUT /api/patients/<id>` - Atualizar paciente
- `DELETE /api/patients/<id>` - Deletar paciente (soft delete)

### **👨‍⚕️ Profissionais**
- `GET /api/professionals` - Listar profissionais (com paginação)
- `GET /api/professionals/<id>` - Buscar profissional específico
- `POST /api/professionals` - Criar novo profissional
- `PUT /api/professionals/<id>` - Atualizar profissional
- `DELETE /api/professionals/<id>` - Deletar profissional (soft delete)

### **📅 Consultas**
- `GET /api/appointments` - Listar consultas (com paginação)
- `GET /api/appointments/<id>` - Buscar consulta específica
- `POST /api/appointments` - Criar nova consulta
- `PUT /api/appointments/<id>` - Atualizar consulta
- `DELETE /api/appointments/<id>` - Cancelar consulta
- `PUT /api/appointments/<id>/status` - Atualizar status
- `POST /api/appointments/<id>/cancel` - Cancelar consulta
- `GET /api/appointments/availability` - Verificar disponibilidade
- `GET /api/appointments/overdue` - Consultas atrasadas

## 📊 **Estrutura do Banco de Dados**

### **Tabelas Principais**
- **patients**: Dados dos pacientes
- **professionals**: Profissionais de saúde
- **appointments**: Consultas médicas
- **medical_records**: Prontuários médicos
- **prescriptions**: Prescrições
- **audit_logs**: Logs de auditoria

### **Campos Obrigatórios**
- **Pacientes**: `name`, `email`, `phone`
- **Profissionais**: `name`, `email`, `phone`, `specialty`
- **Consultas**: `patient_id`, `professional_id`, `appointment_date`

## 🔍 **Validações e Regras de Negócio**

### **Pacientes**
- CPF único (opcional)
- Email único
- Data de nascimento opcional
- Gênero opcional

### **Profissionais**
- CRM único (gerado automaticamente se não fornecido)
- Email único
- Data de nascimento opcional
- Gênero opcional

### **Consultas**
- Paciente e profissional devem existir
- Data não pode ser no passado
- Verificação de disponibilidade (flexível para testes)
- Soft delete (status = 'cancelled')

## 📝 **Formatos de Data Aceitos**
- `YYYY-MM-DDTHH:MM:SS` (formato ISO)
- `YYYY-MM-DD HH:MM:SS` (formato tradicional)

## 🧪 **Testes Automatizados**

O arquivo `teste_final.py` executa testes end-to-end para:
- ✅ Health check do sistema
- ✅ CRUD completo de pacientes
- ✅ CRUD completo de profissionais
- ✅ CRUD completo de consultas
- ✅ Validação de todos os endpoints

## 🚨 **Troubleshooting**

### **Erro: "Profissional não disponível neste horário"**
- A verificação de disponibilidade é flexível para testes
- Consultas são criadas mesmo com conflitos de horário
- Em produção, descomente as validações rigorosas

### **Erro: "Campo obrigatório"**
- Verifique se todos os campos obrigatórios estão sendo enviados
- Consulte a seção "Campos Obrigatórios" acima

### **Erro: "Formato de data inválido"**
- Use o formato `YYYY-MM-DDTHH:MM:SS` ou `YYYY-MM-DD HH:MM:SS`
- Exemplo: `2025-09-05T14:00:00`

## 📁 **Estrutura do Projeto**
```
Jonas Tarcísio Almeida da Silva/
├── app.py                          # Aplicação principal Flask
├── requirements.txt                # Dependências Python
├── config.env                     # Configurações do ambiente
├── env.example                    # Exemplo de configuração
├── teste_final.py                 # Script de teste automatizado
├── SGHSS_Teste_Final.json         # Coleção Postman para testes
├── SGHSS_Teste_Final_Environment.json # Ambiente Postman
├── models/                        # Modelos do banco de dados
├── routes/                        # Rotas da API
├── utils/                         # Utilitários e dados iniciais
└── instance/                      # Banco de dados SQLite
```