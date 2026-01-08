# Agent Code - Runtime en Producción

Esta carpeta contiene el código consolidado del agente que se despliega en AWS AgentCore Runtime.

## 📁 Archivos

| Archivo | Propósito | Consolidado de |
|---------|-----------|----------------|
| **runtime.py** | Entrypoint del Runtime | lab4_runtime.py |
| **tools.py** | Herramientas locales del agent | lab1_strands_agent.py |
| **memory_hooks.py** | Hooks de memoria persistente | lab2_memory.py |
| **utils.py** | Funciones utilitarias | lab_helpers/utils.py |
| **requirements.txt** | Dependencias Python | - |
| **Dockerfile** | Container image | - |
| **deploy_runtime.py** | Script de despliegue | - |

## 🚀 Despliegue Rápido

### Prerequisitos

1. ✅ Infraestructura desplegada (`../infrastructure/`)
2. ✅ Docker instalado y corriendo
3. ✅ AWS CLI configurado con credenciales

### Paso 1: Build & Push Docker Image

```bash
# Desde esta carpeta
python deploy_runtime.py
```

El script automáticamente:
1. Crea ECR repository (si no existe)
2. Builda la imagen Docker
3. Hace login en ECR
4. Tagea la imagen
5. Pushea a ECR
6. Crea/actualiza el Runtime en AgentCore
7. Espera a que esté ACTIVE

**Tiempo estimado:** 5-7 minutos

### Paso 2: Verificar Despliegue

```python
import boto3
import json

# Get Runtime ARN from SSM
ssm = boto3.client('ssm')
runtime_arn = ssm.get_parameter(
    Name='/app/customersupport/agentcore/runtime_arn'
)['Parameter']['Value']

# Invoke Runtime
client = boto3.client('bedrock-agentcore-runtime')
response = client.invoke_runtime(
    runtimeArn=runtime_arn,
    payload=json.dumps({
        'prompt': 'Hello, I need help with my laptop',
        'actor_id': 'customer_001'
    }),
    sessionId='test-session-123',
    authenticationData={
        'bearerToken': 'YOUR_JWT_TOKEN'  # Get from Cognito
    }
)

result = json.loads(response['body'].read())
print(result)
```

## 🧩 Arquitectura del Código

### runtime.py - Entrypoint

```python
@app.entrypoint
async def invoke(payload, context=None):
    # 1. Extract user input + JWT token
    user_input = payload.get("prompt")
    auth_header = context.request_headers.get("Authorization")

    # 2. Initialize memory hooks (retrieves context + saves interactions)
    memory_hooks = CustomerSupportMemoryHooks(...)

    # 3. Connect to Gateway (get enterprise tools)
    mcp_client = MCPClient(gateway_url, auth_header)
    gateway_tools = mcp_client.list_tools_sync()

    # 4. Combine local + gateway tools
    all_tools = [local_tools...] + gateway_tools

    # 5. Create agent with memory
    agent = Agent(model, tools=all_tools, hooks=[memory_hooks])

    # 6. Invoke and return
    response = agent(user_input)
    return response.text
```

### tools.py - Local Tools

Proporciona 4 herramientas locales:

| Tool | Descripción | Backend |
|------|-------------|---------|
| `get_product_info()` | Especificaciones de productos | Mock data (en producción: DynamoDB) |
| `get_return_policy()` | Políticas de devolución | Mock data (en producción: DynamoDB) |
| `get_technical_support()` | Documentación técnica | Bedrock Knowledge Base (6 docs) |
| `web_search()` | Búsqueda web | DuckDuckGo API |

### memory_hooks.py - Persistent Memory

Implementa 2 hooks críticos:

#### Hook 1: `retrieve_customer_context()`
**Cuándo:** ANTES de procesar la query del usuario
**Qué hace:**
1. Extrae la query del usuario
2. Busca en 2 namespaces:
   - `support/customer/{actorId}/semantic` (interacciones previas)
   - `support/customer/{actorId}/preferences` (preferencias del usuario)
3. Obtiene top_k=3 memorias más relevantes
4. Inyecta contexto en el prompt:

```
Customer Context:
[SEMANTIC] Customer previously had ThinkPad X1 power issues
[USER_PREFERENCE] Prefers detailed technical explanations

My laptop won't turn on
```

#### Hook 2: `save_support_interaction()`
**Cuándo:** DESPUÉS de que el agent responde
**Qué hace:**
1. Extrae user query + agent response
2. Guarda en AgentCore Memory:
   ```python
   memory_client.create_event(
       memory_id=memory_id,
       actor_id=actor_id,
       session_id=session_id,
       messages=[
           (user_query, "USER"),
           (agent_response, "ASSISTANT")
       ]
   )
   ```
3. Asíncronamente, LTM procesa y extrae:
   - Facts: "Customer owns ThinkPad X1"
   - Preferences: "Prefers technical language"

### utils.py - Utilities

Funciones helper:
- `get_ssm_parameter()` - Lee de Parameter Store
- `put_ssm_parameter()` - Escribe en Parameter Store
- `get_aws_region()` - Obtiene región actual
- `get_aws_account_id()` - Obtiene account ID

## 🔧 Configuración del Runtime

### Container Specs
```yaml
CPU: 2 vCPU
Memory: 4 GB
Timeout (idle): 300 seconds (5 min)
Port: 8080
Health check: /health endpoint
```

### Environment Variables
Todas las configuraciones vienen de SSM Parameter Store (no hay env vars hardcoded).

### IAM Permissions
El Runtime execution role tiene permisos para:
- ✅ Bedrock (InvokeModel, Retrieve)
- ✅ AgentCore Memory (CreateEvent, RetrieveMemories)
- ✅ AgentCore Gateway (GetGateway, InvokeGateway)
- ✅ SSM (GetParameter)
- ✅ ECR (PullImage)
- ✅ CloudWatch (Logs)
- ✅ X-Ray (Tracing)

## 🧪 Testing Local

Antes de desplegar, puedes testear localmente:

```bash
# Install dependencies
pip install -r requirements.txt

# Set AWS credentials
export AWS_PROFILE=your-profile

# Run locally
python runtime.py
```

Esto inicia el Runtime en `localhost:8080`. Puedes invocar con:

```bash
curl -X POST http://localhost:8080/invoke \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{"prompt": "Hello"}'
```

## 📊 Monitoring

### CloudWatch Logs
```bash
# Ver logs del Runtime
aws logs tail /aws/bedrock-agentcore/runtimes/<runtime-id> --follow
```

### CloudWatch Metrics
El Runtime publica métricas automáticas:
- `Invocations` - Número de invocaciones
- `Duration` - Tiempo de ejecución
- `Errors` - Número de errores
- `Throttles` - Invocaciones throttled

### X-Ray Tracing
Habilitado automáticamente. Ver trazas en AWS X-Ray console:
```
Runtime Invocation → Memory Retrieval → Model Invocation → Tool Calls → Memory Save
```

## 🐛 Troubleshooting

### Error: "Missing authorization token"
```
Causa: No se pasó JWT token en el header
Solución: Incluir header Authorization: Bearer <token>
```

### Error: "Memory not found"
```
Causa: Memory ID no existe en SSM
Solución: Ejecutar infrastructure deployment primero
```

### Error: "Gateway connection failed"
```
Causa: Gateway ID inválido o no existe
Solución: Verificar /app/customersupport/agentcore/gateway_id en SSM
```

### Error: "Docker build failed"
```
Causa: Dependencias no disponibles
Solución: Verificar requirements.txt y conexión a internet
```

## 🔄 Actualización del Runtime

Para actualizar el código:

```bash
# 1. Modificar código (runtime.py, tools.py, etc.)

# 2. Re-ejecutar deploy
python deploy_runtime.py

# El script automáticamente:
# - Rebuilds la imagen
# - Pushea nueva versión
# - Actualiza el Runtime (update_agent_runtime)
# - NO requiere downtime
```

## 📞 Próximos Pasos

Después del despliegue exitoso:

1. ✅ Ve a `../frontend/` para lanzar la interfaz web
2. ✅ Invoca el Runtime desde tu aplicación
3. ✅ Monitorea logs y métricas en CloudWatch
