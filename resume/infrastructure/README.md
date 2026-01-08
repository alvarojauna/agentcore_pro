# Infrastructure - Despliegue de Recursos AWS

Esta carpeta contiene los CloudFormation templates y scripts necesarios para desplegar toda la infraestructura AWS.

## 📁 Archivos

- **infrastructure.yaml** - Stack principal (18 recursos)
- **cognito.yaml** - Stack de autenticación (20 recursos)
- **deploy.ps1** - Script de despliegue automatizado (PowerShell)

## 🚀 Despliegue Rápido

```powershell
# Ejecutar desde esta carpeta
./deploy.ps1
```

El script hace lo siguiente:

1. ✅ Verifica que estés autenticado en AWS
2. ✅ Crea bucket S3 para Knowledge Base
3. ✅ Sube 6 documentos técnicos al bucket
4. ✅ Empaqueta Lambda de Order Management
5. ✅ Despliega stack de Cognito (usuarios + OAuth2)
6. ✅ Despliega stack de infraestructura (DynamoDB + KB + Lambda + Memory + Gateway)
7. ✅ Popula datos sintéticos en DynamoDB

**Tiempo estimado:** 15-20 minutos

## 📊 Recursos Desplegados

### Stack: CustomerSupportInfrastructure (18 recursos)

| Recurso | Tipo | Propósito |
|---------|------|-----------|
| **WarrantyTable** | DynamoDB | Garantías de productos |
| **CustomerProfileTable** | DynamoDB | Perfiles de clientes |
| **KnowledgeBase** | Bedrock KB | 6 documentos técnicos |
| **S3Bucket** | S3 | Almacenamiento de documentos |
| **OrderManagementLambda** | Lambda | API de gestión de pedidos |
| **AgentCoreMemory** | Memory | Memoria persistente (SEMANTIC + USER_PREFERENCE) |
| **AgentCoreGateway** | Gateway | Punto de acceso unificado |
| **ExecutionRole** | IAM Role | Permisos para Runtime |
| Más 10 recursos auxiliares | IAM, Logs, etc. | Soporte |

### Stack: CustomerSupportCognito (20 recursos)

| Recurso | Tipo | Propósito |
|---------|------|-----------|
| **UserPool** | Cognito | Pool de usuarios |
| **WebUserPoolClient** | Cognito | Cliente web (Authorization Code) |
| **MachineUserPoolClient** | Cognito | Cliente M2M (Client Credentials) |
| **ResourceServer** | Cognito | Servidor OAuth2 con scopes |
| **UserPoolDomain** | Cognito | Hosted UI domain |
| **AdminGroup** | Cognito | Grupo de administradores |
| **CustomerGroup** | Cognito | Grupo de clientes |
| Más 13 recursos | SSM, Lambda, IAM | Config y auto-assignment |

## 🔧 Configuración en SSM Parameter Store

Después del despliegue, estos parámetros estarán disponibles:

```
/app/customersupport/agentcore/
├── memory_id                 # ID del AgentCore Memory
├── gateway_id                # ID del AgentCore Gateway
├── pool_id                   # Cognito User Pool ID
├── client_id                 # Cognito Machine Client ID
├── web_client_id             # Cognito Web Client ID
├── cognito_auth_scope        # OAuth2 scope (default-m2m-resource-server-.../read)
├── cognito_token_url         # OAuth2 token endpoint
├── cognito_auth_url          # OAuth2 authorize endpoint
├── cognito_discovery_url     # OIDC discovery URL
├── cognito_domain            # Hosted UI domain
└── runtime_execution_role_arn # IAM role ARN para Runtime

/<account-id>-<region>/kb/
└── knowledge-base-id         # Bedrock Knowledge Base ID
```

## 📝 Datos Sintéticos

El script popula automáticamente:

### WarrantyTable
```json
{
  "product_id": "12345",
  "warranty_status": "active",
  "expiration_date": "2025-12-31",
  "coverage_type": "standard"
}
```

### CustomerProfileTable
```json
{
  "customer_id": "customer_001",
  "email": "john.doe@example.com",
  "preferences": {"language": "en", "notifications": true},
  "purchase_history": [...]
}
```

### Knowledge Base Documents (6 archivos)
1. laptop_troubleshooting.pdf
2. smartphone_repair_guide.pdf
3. warranty_policies.pdf
4. technical_specifications.pdf
5. common_issues.pdf
6. return_procedures.pdf

## 🔐 Cognito Users

El stack crea usuarios de prueba:

| Username | Password | Group | Access |
|----------|----------|-------|--------|
| testuser@example.com | Test123! | customer | Read-only |
| admin@example.com | Admin123! | admin | Full access |

## 🧪 Verificación Post-Despliegue

```powershell
# Verificar stacks
aws cloudformation describe-stacks --stack-name CustomerSupportInfrastructure
aws cloudformation describe-stacks --stack-name CustomerSupportCognito

# Verificar Memory
aws bedrock-agentcore-control get-memory --memory-id $(aws ssm get-parameter --name /app/customersupport/agentcore/memory_id --query Parameter.Value --output text)

# Verificar Gateway
aws bedrock-agentcore-control get-gateway --gateway-identifier $(aws ssm get-parameter --name /app/customersupport/agentcore/gateway_id --query Parameter.Value --output text)

# Verificar Knowledge Base
aws bedrock-agent get-knowledge-base --knowledge-base-id $(aws ssm get-parameter --name /<account-id>-<region>/kb/knowledge-base-id --query Parameter.Value --output text)
```

## 🗑️ Limpieza

Para eliminar todos los recursos:

```powershell
# Eliminar stacks
aws cloudformation delete-stack --stack-name CustomerSupportInfrastructure
aws cloudformation delete-stack --stack-name CustomerSupportCognito

# Esperar a que se complete
aws cloudformation wait stack-delete-complete --stack-name CustomerSupportInfrastructure
aws cloudformation wait stack-delete-complete --stack-name CustomerSupportCognito

# Eliminar bucket S3 (si no se eliminó automáticamente)
aws s3 rb s3://<bucket-name> --force
```

## 🔍 Troubleshooting

### Error: "Bucket already exists"
```powershell
# El bucket debe ser globalmente único, el script usa un hash único
# Si falla, verifica que no exista un bucket con el mismo nombre
aws s3 ls | grep customer-support
```

### Error: "Stack already exists"
```powershell
# Elimina el stack existente primero
aws cloudformation delete-stack --stack-name CustomerSupportInfrastructure
```

### Error: "Insufficient permissions"
```powershell
# Verifica que tu usuario IAM tenga permisos para:
# - CloudFormation
# - DynamoDB
# - S3
# - Lambda
# - Bedrock
# - Cognito
# - IAM (crear roles)
# - SSM (crear parámetros)
```

## 📞 Próximos Pasos

Después del despliegue exitoso:

1. ✅ Ve a `../agent_code/` para desplegar el Runtime
2. ✅ Ve a `../frontend/` para lanzar la interfaz web
