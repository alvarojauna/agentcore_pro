# 🚀 Quick Start - Despliegue en 3 Comandos

Esta guía te permite desplegar el Customer Support Agent completo en **20-25 minutos**.

## ✅ Prerequisitos

Antes de empezar, verifica que tienes:

```bash
# AWS CLI configurado
aws sts get-caller-identity
# Debe mostrar tu account ID y región

# Docker instalado y corriendo
docker --version
# Debe mostrar Docker version 20.x.x o superior

# Python 3.12+
python --version
# Debe mostrar Python 3.12.x o superior

# PowerShell (Windows) o Bash (Linux/Mac)
$PSVersionTable.PSVersion  # Windows
bash --version             # Linux/Mac
```

## 🎯 Despliegue Completo

### Paso 1: Infraestructura (15-20 min)

```powershell
# Desde la carpeta resume/infrastructure/
cd infrastructure
./deploy.ps1
```

**¿Qué hace este script?**

```
✅ Verifica credenciales AWS
✅ Crea bucket S3 (customer-support-kb-<hash>)
✅ Sube 6 documentos técnicos al bucket
✅ Empaqueta Lambda de Order Management
✅ Despliega stack Cognito (20 recursos)
    └─ User Pool, OAuth2 clients, grupos
✅ Despliega stack Infrastructure (18 recursos)
    └─ DynamoDB, Knowledge Base, Memory, Gateway
✅ Popula datos sintéticos en DynamoDB
✅ Guarda configuración en SSM Parameter Store
```

**Output esperado:**

```
================================================================================
✅ DEPLOYMENT COMPLETE!
================================================================================

CloudFormation Stacks:
  CustomerSupportCognito: CREATE_COMPLETE
  CustomerSupportInfrastructure: CREATE_COMPLETE

Resources Created:
  Memory ID: mem-abc123def456
  Gateway ID: gw-xyz789uvw012
  Knowledge Base ID: kb-123456789012
  Cognito Pool ID: us-east-1_ABCD1234

SSM Parameters:
  /app/customersupport/agentcore/* (10+ parameters)

Next Steps:
  ./create_default_users.sh  # ← Crear usuarios primero
  cd ../agent_code
  python deploy_runtime.py
```

### Paso 2: Crear Usuarios (1 min)

```bash
# Desde la carpeta resume/infrastructure/
./create_default_users.sh
```

**¿Qué hace este script?**

```
✅ Obtiene User Pool ID de SSM
✅ Crea usuario: testuser@example.com (customer)
✅ Crea usuario: admin@example.com (admin)
✅ Configura contraseñas permanentes
✅ Añade usuarios a sus grupos
```

**Output esperado:**

```
========================================
✅ Default Users Created!
========================================

📝 Login credentials:

  Customer User:
    Email:    testuser@example.com
    Password: Test123!
    Group:    customer

  Admin User:
    Email:    admin@example.com
    Password: Admin123!
    Group:    admin

🌐 Login URL:
   https://us-east-1xxxxx.auth.us-east-1.amazoncognito.com/login

💡 To add more users, use:
   python ../scripts/add_user.py add --email newuser@example.com --group customer
```

**⚠️ IMPORTANTE:** El CloudFormation **NO crea usuarios automáticamente**. Solo crea el User Pool y grupos. Debes ejecutar este script para crear los usuarios de prueba.

### Paso 3: Runtime (5-7 min)

```bash
# Desde la carpeta resume/agent_code/
cd ../agent_code
python deploy_runtime.py
```

**¿Qué hace este script?**

```
✅ Crea ECR repository
✅ Builda imagen Docker (runtime.py + tools + memory_hooks)
✅ Hace login en ECR
✅ Tagea imagen con :latest
✅ Pushea imagen a ECR
✅ Crea AgentCore Runtime
✅ Espera hasta que Runtime esté ACTIVE
✅ Guarda Runtime ARN en SSM
```

**Output esperado:**

```
================================================================================
🚀 Customer Support Agent Runtime Deployment
================================================================================

📋 Step 1: ECR Repository
✅ Created ECR repository: 123456789012.dkr.ecr.us-east-1.amazonaws.com/bedrock-agentcore-customer_support_agent

📋 Step 2: Docker Image
📦 Building Docker image...
✅ Docker image built successfully
🔐 Logging into ECR...
✅ Logged into ECR
🏷️  Tagging image...
✅ Tagged image: 123456789012.dkr.ecr.us-east-1.amazonaws.com/bedrock-agentcore-customer_support_agent:latest
⬆️  Pushing image to ECR...
✅ Image pushed successfully

📋 Step 3: IAM Execution Role
✅ Using existing execution role: arn:aws:iam::123456789012:role/CustomerSupportAssistantBedrockAgentCoreRole-us-east-1

📋 Step 4: AgentCore Runtime
🆕 Creating new runtime...
✅ Runtime created: arn:aws:bedrock-agentcore:us-east-1:123456789012:agent-runtime/customer_support_agent

⏳ Waiting for runtime to be ready (this may take 2-3 minutes)...
   Status: CREATING
   Status: CREATING
   Status: ACTIVE
✅ Runtime is now active!

================================================================================
✅ DEPLOYMENT COMPLETE!
================================================================================

📦 Image URI: 123456789012.dkr.ecr.us-east-1.amazonaws.com/bedrock-agentcore-customer_support_agent:latest
🚀 Runtime ARN: arn:aws:bedrock-agentcore:us-east-1:123456789012:agent-runtime/customer_support_agent
```

### Paso 3: Frontend (inmediato)

```bash
# Desde la carpeta resume/frontend/
cd ../frontend
pip install -r requirements.txt
streamlit run app.py
```

**¿Qué hace este comando?**

```
✅ Instala dependencias (streamlit, cognito-auth, boto3)
✅ Inicia servidor Streamlit en http://localhost:8501
✅ Abre browser automáticamente
✅ Muestra login de Cognito
```

**Output esperado:**

```
  You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8501
  Network URL: http://192.168.1.100:8501
```

## 🎉 ¡Listo! Prueba tu Agent

1. **Abre el browser** en `http://localhost:8501`

2. **Login con Cognito:**
   - Email: `testuser@example.com`
   - Password: `Test123!`

3. **Envía tu primer mensaje:**
   ```
   Hello, I need help with my laptop
   ```

4. **El agent responderá** usando:
   - ✅ Knowledge Base (6 docs técnicos)
   - ✅ Memoria persistente (recuerda conversaciones previas)
   - ✅ Gateway tools (Order Management)
   - ✅ Bedrock Claude Haiku 4.5

## 📊 Verificación Post-Despliegue

### Check 1: Infraestructura

```bash
# Ver stacks de CloudFormation
aws cloudformation list-stacks --stack-status-filter CREATE_COMPLETE

# Debe mostrar:
# - CustomerSupportCognito
# - CustomerSupportInfrastructure
```

### Check 2: Memory

```bash
# Get Memory ID
MEMORY_ID=$(aws ssm get-parameter --name /app/customersupport/agentcore/memory_id --query Parameter.Value --output text)

# Get Memory details
aws bedrock-agentcore-control get-memory --memory-id $MEMORY_ID

# Debe mostrar:
# Status: ACTIVE
# Strategies: SEMANTIC, USER_PREFERENCE
```

### Check 3: Gateway

```bash
# Get Gateway ID
GATEWAY_ID=$(aws ssm get-parameter --name /app/customersupport/agentcore/gateway_id --query Parameter.Value --output text)

# Get Gateway details
aws bedrock-agentcore-control get-gateway --gateway-identifier $GATEWAY_ID

# Debe mostrar:
# Status: ACTIVE
# Gateway URL: https://...
```

### Check 4: Runtime

```bash
# Get Runtime ARN
RUNTIME_ARN=$(aws ssm get-parameter --name /app/customersupport/agentcore/runtime_arn --query Parameter.Value --output text)

# Get Runtime details
RUNTIME_ID=$(echo $RUNTIME_ARN | awk -F'/' '{print $NF}')
aws bedrock-agentcore-control get-agent-runtime --agent-runtime-id $RUNTIME_ID

# Debe mostrar:
# Status: ACTIVE
# Image URI: ...
```

### Check 5: Test Invocation

```python
import boto3
import json

# Get credentials
ssm = boto3.client('ssm')
runtime_arn = ssm.get_parameter(Name='/app/customersupport/agentcore/runtime_arn')['Parameter']['Value']

# Get JWT token (from Cognito)
# ... (usa frontend para obtener token o usa script de auth)

# Invoke Runtime
client = boto3.client('bedrock-agentcore-runtime')
response = client.invoke_runtime(
    runtimeArn=runtime_arn,
    payload=json.dumps({
        'prompt': 'Hello, test message',
        'actor_id': 'test-customer'
    }),
    sessionId='test-session-123',
    authenticationData={
        'bearerToken': '<JWT_TOKEN>'
    }
)

result = json.loads(response['body'].read())
print(result)

# Debe mostrar respuesta del agent
```

## 🐛 Troubleshooting Común

### Error: "Stack already exists"

```bash
# Elimina el stack existente
aws cloudformation delete-stack --stack-name CustomerSupportInfrastructure
aws cloudformation delete-stack --stack-name CustomerSupportCognito

# Espera a que se complete
aws cloudformation wait stack-delete-complete --stack-name CustomerSupportInfrastructure
aws cloudformation wait stack-delete-complete --stack-name CustomerSupportCognito

# Re-ejecuta deploy
./deploy.ps1
```

### Error: "Docker daemon not running"

```bash
# Windows: Inicia Docker Desktop
# Linux: sudo systemctl start docker
# Mac: Abre Docker Desktop

# Verifica que esté corriendo
docker ps
```

### Error: "No credentials found"

```bash
# Configura AWS CLI
aws configure

# Ingresa:
# AWS Access Key ID: AKIAIOSFODNN7EXAMPLE
# AWS Secret Access Key: wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
# Default region: us-east-1
# Default output format: json
```

### Error: "Runtime invocation failed"

```bash
# Verifica que Runtime esté ACTIVE
RUNTIME_ARN=$(aws ssm get-parameter --name /app/customersupport/agentcore/runtime_arn --query Parameter.Value --output text)
RUNTIME_ID=$(echo $RUNTIME_ARN | awk -F'/' '{print $NF}')
aws bedrock-agentcore-control get-agent-runtime --agent-runtime-id $RUNTIME_ID

# Si está CREATING, espera unos minutos más
# Si está FAILED, verifica logs:
aws logs tail /aws/bedrock-agentcore/runtimes/$RUNTIME_ID --follow
```

### Error: "Cognito login fails"

```bash
# Verifica que el callback URL esté configurado
POOL_ID=$(aws ssm get-parameter --name /app/customersupport/agentcore/pool_id --query Parameter.Value --output text)
CLIENT_ID=$(aws ssm get-parameter --name /app/customersupport/agentcore/web_client_id --query Parameter.Value --output text)

aws cognito-idp describe-user-pool-client --user-pool-id $POOL_ID --client-id $CLIENT_ID

# Busca en el output:
# CallbackURLs: ["http://localhost:8501/", ...]

# Si no está, añádelo manualmente en la consola de Cognito
```

## 🗑️ Limpieza (Opcional)

Si quieres eliminar todos los recursos:

```bash
# 1. Eliminar Runtime
cd agent_code
python cleanup_runtime.py

# 2. Eliminar stacks de CloudFormation
cd ../infrastructure
aws cloudformation delete-stack --stack-name CustomerSupportInfrastructure
aws cloudformation delete-stack --stack-name CustomerSupportCognito

# 3. Esperar a que se complete
aws cloudformation wait stack-delete-complete --stack-name CustomerSupportInfrastructure
aws cloudformation wait stack-delete-complete --stack-name CustomerSupportCognito

# 4. Eliminar bucket S3 (si no se eliminó automáticamente)
BUCKET_NAME=$(aws s3 ls | grep customer-support-kb | awk '{print $3}')
aws s3 rb s3://$BUCKET_NAME --force

# 5. Eliminar parámetros SSM
aws ssm delete-parameters --names $(aws ssm describe-parameters --query "Parameters[?starts_with(Name, '/app/customersupport')].Name" --output text)
```

## 📚 Próximos Pasos

¡Felicitaciones! Ahora tienes un Customer Support Agent completo en producción.

**Aprende más:**
- 📖 [README.md](README.md) - Overview completo
- 🏗️ [ARCHITECTURE.md](ARCHITECTURE.md) - Arquitectura detallada
- 🔄 [LABS_VS_PRODUCTION.md](LABS_VS_PRODUCTION.md) - Diferencias con labs

**Customiza tu agent:**
- ✏️ Modifica `agent_code/tools.py` para añadir herramientas
- 🧠 Ajusta `agent_code/memory_hooks.py` para cambiar comportamiento de memoria
- 🎨 Personaliza `frontend/app.py` para cambiar UI

**Monitorea en producción:**
- 📊 CloudWatch Logs: `/aws/bedrock-agentcore/runtimes/*`
- 📈 CloudWatch Metrics: `bedrock-agentcore` namespace
- 🔍 X-Ray Traces: Ver trazas end-to-end

**Deploy a producción real:**
- 🚀 Usa AWS App Runner para frontend
- 🔐 Habilita MFA en Cognito
- 📦 Configura CI/CD con GitHub Actions
- 🌐 Añade CloudFront + Route53 para dominio custom
