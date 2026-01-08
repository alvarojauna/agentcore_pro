# Resume - Código de Producción Final

Esta carpeta contiene **únicamente el código que se despliega en producción**, sin código educativo ni notebooks intermedios.

## 📁 Estructura

```
resume/
├── README.md                   # Este archivo (overview general)
├── QUICKSTART.md               # 🚀 Guía de despliegue rápido (3 comandos)
├── ARCHITECTURE.md             # Arquitectura detallada + diagramas
├── LABS_VS_PRODUCTION.md       # Comparación labs vs producción
│
├── infrastructure/             # CloudFormation templates (38 recursos AWS)
│   ├── README.md              # Guía de despliegue de infraestructura
│   ├── infrastructure.yaml    # 18 recursos (DynamoDB, Lambda, KB, Memory, Gateway)
│   ├── cognito.yaml           # 20 recursos (User Pool, OAuth2, grupos)
│   └── deploy.ps1             # Script automatizado (PowerShell)
│
├── agent_code/                # Código del Runtime (Docker + Python)
│   ├── README.md              # Guía de despliegue del Runtime
│   ├── runtime.py             # Entrypoint (consolidado de lab4)
│   ├── tools.py               # Herramientas locales (consolidado de lab1)
│   ├── memory_hooks.py        # Hooks de memoria (consolidado de lab2)
│   ├── utils.py               # Utilidades AWS (SSM, Secrets)
│   ├── deploy_runtime.py      # Script de deployment automatizado
│   ├── requirements.txt       # Dependencias Python
│   └── Dockerfile             # Container definition para ECR
│
└── frontend/                  # Aplicación Streamlit (UI web)
    ├── README.md              # Guía de uso del frontend
    ├── app.py                 # Interfaz web con Cognito auth
    ├── chat.py                # Lógica de invocación Runtime + streaming
    ├── chat_utils.py          # Utilidades de formateo
    └── requirements.txt       # Dependencias (streamlit, cognito-auth)

Total: 19 archivos | ~1,200 LOC | 0 notebooks | Listo para producción
```

## 🚀 Despliegue Completo

### Paso 0: Validación Pre-Despliegue (1 min)

```powershell
cd infrastructure
.alidate.ps1
```

Este script verifica:
- ✅ AWS CLI configurado correctamente
- ✅ Docker instalado y corriendo
- ✅ Python 3.12+ disponible
- ✅ Archivos requeridos presentes
- ✅ Permisos IAM correctos

### Paso 1: Infraestructura (15-20 min)

```powershell
# Windows
cd infrastructure
./deploy.ps1

# PowerShell
cd infrastructure
.deploy.ps1
```

Esto despliega:
- 2 tablas DynamoDB (Warranties, CustomerProfiles)
- 1 Knowledge Base con 6 documentos técnicos
- 1 Lambda de Order Management (API Gateway tool)
- 1 Memory resource con 2 estrategias (SEMANTIC + USER_PREFERENCE)
- 1 AgentCore Gateway con auth OAuth2
- 1 Cognito User Pool (2 clients: Web + Machine)
- 2 Grupos Cognito (admin, customer)

### Paso 2: Crear Usuarios (1 min)

**⚠️ IMPORTANTE:** El CloudFormation NO crea usuarios, solo la infraestructura.

```powershell
# Crear usuarios por defecto (testuser + admin)
cd infrastructure
.eate_default_users.ps1
```

**Output esperado:**
```
✅ Default Users Created!

📝 Login credentials:
  Customer User:
    Email:    testuser@example.com
    Password: Test123!
    Group:    customer

  Admin User:
    Email:    admin@example.com
    Password: Admin123!
    Group:    admin
```

**Para añadir más usuarios:**
```powershell
# Añadir un customer
cd ../scripts
python add_user.py add --email maria@example.com --group customer

# Añadir un admin
python add_user.py add --email super@example.com --group admin

# Listar todos los usuarios
python add_user.py list

# Eliminar un usuario
python add_user.py delete --email maria@example.com
```

### Paso 3: Runtime (5 min)

```powershell
cd ../agent_code
python deploy_runtime.py
```

El script automáticamente:
- Crea ECR repository
- Build Docker image
- Push a ECR
- Despliega AgentCore Runtime
- Espera hasta que esté ACTIVE

### Paso 4: Frontend (2 min)

```powershell
cd ../frontend
pip install -r requirements.txt
streamlit run app.py
```

Abre el navegador en `http://localhost:8501` y usa las credenciales:
- **Customer:** testuser@example.com / Test123!
- **Admin:** admin@example.com / Admin123!

## 🗑️ Limpieza de Recursos

### Eliminar todo el deployment

```powershell
cd infrastructure
.eanup.ps1
```

Este script elimina de forma segura:
- ✅ CloudFormation stacks (Infrastructure + Cognito)
- ✅ AgentCore Runtime
- ✅ AgentCore Memory y Gateway
- ✅ ECR repository e imágenes Docker
- ✅ S3 buckets (documentos KB + código Lambda)
- ✅ DynamoDB tables
- ✅ SSM Parameters
- ✅ Cognito User Pool (todos los usuarios)

**Uso con confirmación:**
```powershell
.eanup.ps1
# Se pedirá confirmación: type 'yes' to confirm
```

**Uso sin confirmación (modo forzado):**
```powershell
.eanup.ps1 --force
# ⚠️ CUIDADO: Elimina todo sin preguntar
```

## 🔑 Diferencias vs Labs

| **Aspecto** | **Labs (Educativo)** | **Resume (Producción)** |
|-------------|---------------------|------------------------|
| **Archivos** | 30+ notebooks + labs | 10 archivos esenciales |
| **Código** | Repetido en cada lab | Consolidado y optimizado |
| **Tools** | Mockeados en lab1 | Reales (DynamoDB + Gateway) |
| **Memory** | Creada manualmente en lab2 | Pre-configurada en CloudFormation |
| **Runtime** | Explicado en lab4 | Listo para deploy |
| **Frontend** | Lab 6 sin optimizar | Producción con error handling |

## 📊 Recursos AWS Desplegados

```yaml
Total: 38 recursos

CloudFormation Stacks:
  - CustomerSupportInfrastructure (18 recursos)
  - CustomerSupportCognito (20 recursos)

Runtime:
  - 1 Runtime en ECR (Docker image)
  - 1 Endpoint desplegado
  - 1 IAM Role (permisos de ejecución)

Gateway:
  - 1 Gateway con 3 targets:
      - Order Management Lambda
      - S3 Bucket (file operations)
      - Future APIs
```

## 🔧 Variables de Entorno

Todas las configuraciones se almacenan en **SSM Parameter Store**:

```
/app/customersupport/agentcore/
├── memory_id              # ID del AgentCore Memory
├── gateway_id             # ID del AgentCore Gateway
├── pool_id                # Cognito User Pool ID
├── client_id              # Cognito Machine Client ID
├── web_client_id          # Cognito Web Client ID
├── cognito_auth_scope     # OAuth2 scope
├── cognito_token_url      # OAuth2 token endpoint
└── runtime_arn            # Runtime ARN para invocar
```

## 🧪 Testing

```python
# Test local (sin auth)
python agent_code/runtime.py

# Test con Runtime desplegado
import boto3

client = boto3.client('bedrock-agentcore-runtime')
response = client.invoke_runtime(
    runtimeArn='arn:aws:bedrock-agentcore:...',
    payload={'prompt': 'Hello'},
    sessionId='test-session',
    authenticationData={'bearerToken': 'JWT_TOKEN'}
)
```

## 🛠️ Scripts de Producción

### Scripts de Despliegue

| Script | Plataforma | Propósito |
|--------|-----------|-----------|
| `infrastructure/validate.ps1` | PowerShell | Pre-flight checks antes de desplegar |
| `infrastructure/deploy.ps1` | Windows | Despliegue de infraestructura |
| `infrastructure/deploy.ps1` | PowerShell | Despliegue de infraestructura |
| `infrastructure/create_default_users.ps1` | PowerShell | Crear usuarios testuser y admin |
| `agent_code/deploy_runtime.py` | All | Despliegue de AgentCore Runtime |

### Scripts de Gestión

| Script | Propósito |
|--------|-----------|
| `scripts/add_user.py` | Gestión de usuarios (add/list/delete) |
| `infrastructure/cleanup.ps1` | Eliminación completa de recursos |

### Uso Típico

```powershell
# 1. Validar prerequisitos
./infrastructure/validate.ps1

# 2. Desplegar infraestructura
./infrastructure/deploy.ps1  # O deploy.ps1 en Windows

# 3. Crear usuarios
./infrastructure/create_default_users.ps1

# 4. Desplegar runtime
cd agent_code && python deploy_runtime.py

# 5. Iniciar frontend
cd ../frontend && streamlit run app.py

# 6. (Opcional) Limpiar todo
cd ../infrastructure && .eanup.ps1
```

## 📝 Notas Importantes

1. **lab_helpers/** ya NO existe en resume
   - Todo está consolidado en `agent_code/`

2. **Notebooks** eliminados
   - Solo scripts de deploy automatizados

3. **Código duplicado** eliminado
   - lab1, lab2, lab3, lab4 → Ahora es solo `runtime.py`

4. **Mock data** reemplazado
   - Herramientas ahora conectan a DynamoDB real

5. **Memory** pre-configurada
   - Ya no necesitas crearla manualmente como en lab2

6. **Scripts de producción añadidos**
   - validate.ps1 - Validación pre-deployment
   - deploy.ps1 - Deployment para PowerShell
   - cleanup.ps1 - Eliminación segura de recursos

## 🔐 Seguridad en Producción

- ✅ JWT tokens con Cognito
- ✅ Fine-grained access control (FGAC) via grupos
- ✅ IAM roles con least privilege
- ✅ Secrets en AWS Secrets Manager
- ✅ VPC endpoints (opcional, comentado en infra)
- ✅ Encryption at rest (DynamoDB + S3)

## 🐛 Troubleshooting

Si encuentras problemas durante el despliegue o uso del agent, consulta la guía completa:

📖 **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)** - Guía exhaustiva con soluciones a:
- Problemas de infraestructura (stacks, S3, Docker)
- Problemas con usuarios y Cognito (login, passwords)
- Problemas con Runtime (invocación, ECR, roles)
- Problemas con Frontend (streaming, auth, secrets)
- Problemas de Memoria (retrieval, timeouts)
- Problemas de Gateway (tools, permisos)
- Debugging avanzado (logs, traces, test scripts)

### Verificación Rápida

```powershell
# Ver logs de Runtime
RUNTIME_ID="customer_support_agent"
aws logs tail /aws/bedrock-agentcore/runtimes/$RUNTIME_ID --follow

# Ver logs de Lambda
aws logs tail /aws/lambda/CustomerSupportOrderManagement --follow

# Verificar parámetros SSM
aws ssm describe-parameters \
  --query "Parameters[?starts_with(Name, '/app/customersupport')].Name"
```

## 📞 Soporte

Si encuentras errores, revisa:
1. **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)** → Guía completa de soluciones
2. CloudWatch Logs → `/aws/lambda/CustomerSupport*`
3. CloudWatch Logs → `/aws/bedrock-agentcore/runtime/*`
4. SSM Parameter Store → Verifica que todos los parámetros existan
5. Script de validación → `./infrastructure/validate.ps1`
