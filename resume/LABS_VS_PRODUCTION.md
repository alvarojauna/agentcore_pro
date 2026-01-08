# Labs (Educativo) vs Resume (Producción)

Este documento explica las diferencias clave entre el código educativo de los labs y el código de producción consolidado en `resume/`.

## 📊 Comparación General

| Aspecto | Labs (01-tutorials/09-AgentCore-E2E) | Resume (resume/) |
|---------|--------------------------------------|------------------|
| **Propósito** | Educativo, paso a paso | Producción, listo para deploy |
| **Archivos** | 30+ notebooks + labs | 10 archivos esenciales |
| **LOC total** | ~5000 líneas | ~1200 líneas |
| **Código duplicado** | Alto (repetido en cada lab) | Cero (consolidado) |
| **Documentación** | En notebooks Jupyter | READMEs en cada carpeta |
| **Deployment** | Manual, requiere ejecutar 7 labs | Automatizado, 3 comandos |
| **Testing** | Requiere setup por lab | Listo con `deploy_runtime.py` |

## 🗂️ Estructura de Carpetas

### Labs (Educativo)

```
09-AgentCore-E2E/
├── prerequisite/
│   ├── infrastructure.yaml (18 recursos)
│   └── cognito.yaml (20 recursos)
├── scripts/
│   ├── prereq.ps1
│   └── prereq.sh
├── lab_helpers/
│   ├── lab1_strands_agent.py    # Tools básicas
│   ├── lab2_memory.py           # Memory hooks
│   ├── lab3_gateway.py          # Gateway integration (no usado)
│   ├── lab4_runtime.py          # Runtime deployment
│   ├── lab5_frontend/           # Frontend Streamlit
│   └── utils.py                 # ~780 LOC
├── lab-01-strands-agent.ipynb   # Introduce agent básico
├── lab-02-agentcore-memory.ipynb # Añade memoria
├── lab-03-agentcore-gateway.ipynb # Añade Gateway
├── lab-04-agentcore-runtime.ipynb # Deploy a Runtime
├── lab-05-invoke-endpoint.ipynb  # Invocación
├── lab-06-frontend.ipynb         # UI
└── lab-07-cleanup.ipynb          # Limpieza
```

**Total:** ~40 archivos, 7 labs incrementales

### Resume (Producción)

```
resume/
├── infrastructure/
│   ├── infrastructure.yaml
│   ├── cognito.yaml
│   ├── deploy.ps1
│   └── README.md
├── agent_code/
│   ├── runtime.py          # Consolidado de lab4
│   ├── tools.py            # Consolidado de lab1
│   ├── memory_hooks.py     # Consolidado de lab2
│   ├── utils.py            # Solo funciones necesarias
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── deploy_runtime.py
│   └── README.md
├── frontend/
│   ├── app.py
│   ├── chat.py
│   ├── chat_utils.py
│   ├── requirements.txt
│   └── README.md
├── README.md
├── ARCHITECTURE.md
└── LABS_VS_PRODUCTION.md
```

**Total:** 18 archivos, 0 notebooks

## 🔄 Consolidación de Código

### Lab 1: Strands Agent → tools.py

**Antes (lab1_strands_agent.py):**
```python
# 199 líneas con muchos comentarios educativos
@tool
def get_technical_support(issue_description: str) -> str:
    """
    Search technical documentation using AWS Bedrock Knowledge Base.

    This tool retrieves information from 6 technical documents:
    - Laptop troubleshooting guides
    - Smartphone repair procedures
    ...
    (Muchas líneas de comentarios)
    """
    try:
        # Get KB ID from SSM Parameter Store
        ssm = boto3.client("ssm")
        # ... (código repetido en otros labs)
```

**Después (tools.py):**
```python
# 200 líneas, comentarios concisos, sin duplicación
@tool
def get_technical_support(issue_description: str) -> str:
    """Search technical documentation using AWS Bedrock Knowledge Base."""
    try:
        ssm = boto3.client("ssm")
        kb_id = ssm.get_parameter(Name=f"/{account_id}-{region}/kb/knowledge-base-id")["Parameter"]["Value"]
        result = retrieve.retrieve(tool_use)
        return result["content"][0]["text"] if result["status"] == "success" else f"Error: {result['content'][0]['text']}"
    except Exception as e:
        return f"Unable to access technical documentation. Error: {str(e)}"
```

**Diferencias:**
- ✅ Sin comentarios redundantes
- ✅ Manejo de errores simplificado
- ✅ Código más limpio

### Lab 2: Memory → memory_hooks.py

**Antes (lab2_memory.py):**
```python
# 181 líneas con funciones auxiliares no usadas en producción

def create_or_get_memory_resource():
    """Función solo necesaria durante setup inicial"""
    try:
        memory_id = get_ssm_parameter("/app/customersupport/agentcore/memory_id")
        # ... (código que solo se ejecuta una vez)
    except Exception:
        # Crear memoria (esto ahora lo hace CloudFormation)
        strategies = [...]
        response = memory_client.create_memory_and_wait(...)
        # ...

def delete_memory(memory_hook):
    """Función de limpieza (no necesaria en runtime)"""
    # ...

class CustomerSupportMemoryHooks(HookProvider):
    # ... (la clase útil)
```

**Después (memory_hooks.py):**
```python
# 250 líneas, pero con comentarios útiles para producción

class CustomerSupportMemoryHooks(HookProvider):
    """
    Memory hooks for persistent customer support agent

    Implements two critical hooks:
    1. retrieve_customer_context() - Runs BEFORE agent processes query
    2. save_support_interaction() - Runs AFTER agent responds
    """
    def __init__(self, memory_id, memory_client, actor_id, session_id):
        # ... (solo código necesario)

    def retrieve_customer_context(self, event):
        # ... (implementación limpia)

    def save_support_interaction(self, event):
        # ... (implementación limpia)
```

**Diferencias:**
- ❌ Eliminadas: `create_or_get_memory_resource()`, `delete_memory()`
- ✅ Solo la clase `CustomerSupportMemoryHooks`
- ✅ Comentarios enfocados en producción

### Lab 4: Runtime → runtime.py

**Antes (lab4_runtime.py):**
```python
# 105 líneas, pero muy enfocado en demostración

# Lab1 import: Create the Bedrock model
model = BedrockModel(model_id=MODEL_ID)

# Lab2 import : Initialize memory via hooks
memory_id = get_ssm_parameter("/app/customersupport/agentcore/memory_id")
memory_hooks = CustomerSupportMemoryHooks(
    memory_id, memory_client, ACTOR_ID, SESSION_ID
)

# Initialize the AgentCore Runtime App
app = BedrockAgentCoreApp()  #### AGENTCORE RUNTIME - LINE 2 ####

@app.entrypoint  #### AGENTCORE RUNTIME - LINE 3 ####
async def invoke(payload, context=None):
    """AgentCore Runtime entrypoint function"""
    # ... (código sin mucho error handling)
```

**Después (runtime.py):**
```python
# 150 líneas con documentación completa y error handling robusto

@app.entrypoint
async def invoke(payload, context=None):
    """
    Production entrypoint for Customer Support Agent

    Flow:
    1. Extract user input and JWT token from request
    2. Retrieve Memory ID and Gateway ID from SSM
    3. Initialize memory hooks (retrieves context + saves interactions)
    4. Connect to Gateway to get enterprise tools
    5. Combine local tools + gateway tools
    6. Create agent with memory hooks
    7. Invoke agent and return response

    Args:
        payload: {"prompt": str, "actor_id": str (optional)}
        context: Runtime context with request_headers

    Returns:
        str: Agent response text
    """
    user_input = payload.get("prompt", "")
    actor_id = payload.get("actor_id", "default-customer")

    request_headers = context.request_headers or {}
    auth_header = request_headers.get("Authorization", "")

    if not auth_header:
        return "Error: Missing authentication token. Please login first."

    print(f"[Runtime] Processing request for actor: {actor_id}")

    try:
        # ... (código con logging y error handling completo)
    except Exception as e:
        error_msg = f"Runtime error: {str(e)}"
        print(f"[Runtime ERROR] {error_msg}")
        return f"I apologize, but I encountered an error..."
```

**Diferencias:**
- ✅ Docstring detallado del flujo
- ✅ Validación de inputs
- ✅ Logging estructurado
- ✅ Error handling user-friendly
- ✅ Extracción de `actor_id` del payload (multi-tenancy)

### Utils: lab_helpers/utils.py → utils.py

**Antes (lab_helpers/utils.py):**
```python
# 781 líneas con MUCHAS funciones que solo se usan en notebooks

def get_or_create_cognito_pool(refresh_token=False):
    """Solo necesario durante setup inicial, no en runtime"""
    # 90+ líneas de código para crear Cognito pool
    # Ahora lo hace CloudFormation

def cleanup_cognito_resources(pool_id):
    """Solo necesario para cleanup, no en runtime"""
    # 50+ líneas de código

def create_agentcore_runtime_execution_role():
    """Solo necesario una vez, no en runtime"""
    # 100+ líneas de código

def agentcore_memory_cleanup(memory_id):
    """Solo necesario para cleanup"""
    # 40+ líneas

def gateway_target_cleanup(gateway_id):
    """Solo necesario para cleanup"""
    # 30+ líneas

# ... y muchas más funciones de limpieza/setup
```

**Después (utils.py):**
```python
# 70 líneas con SOLO lo necesario en runtime

def get_ssm_parameter(name: str, with_decryption: bool = True) -> str:
    """Get parameter from AWS Systems Manager Parameter Store"""
    ssm = boto3.client("ssm")
    response = ssm.get_parameter(Name=name, WithDecryption=with_decryption)
    return response["Parameter"]["Value"]

def put_ssm_parameter(name: str, value: str, ...) -> None:
    """Store parameter in AWS Systems Manager Parameter Store"""
    # ...

def get_aws_region() -> str:
    """Get current AWS region from session"""
    # ...

def get_aws_account_id() -> str:
    """Get AWS account ID"""
    # ...
```

**Diferencias:**
- ❌ Eliminadas ~15 funciones de setup/cleanup
- ✅ Solo 4 funciones esenciales para runtime
- 📉 De 781 líneas → 70 líneas (-90%)

## 📝 Notebooks vs Scripts

### Labs usa Notebooks Jupyter

**Ventajas:**
- 📚 Excelente para aprendizaje
- 🔍 Permite exploración interactiva
- 📊 Muestra outputs inline

**Desventajas:**
- ❌ No versionable fácilmente (JSON format)
- ❌ Difícil de automatizar
- ❌ No ejecutable en CI/CD
- ❌ Requiere Jupyter instalado

### Resume usa Python Scripts

**Ventajas:**
- ✅ Versionable (texto plano)
- ✅ Automatizable (`python deploy_runtime.py`)
- ✅ Ejecutable en CI/CD
- ✅ Solo requiere Python

**Desventajas:**
- 📚 Menos didáctico (requiere leer código)

## 🚀 Deployment

### Labs: Proceso Manual (7 pasos)

```bash
# Paso 1: Infraestructura
cd prerequisite
./scripts/prereq.ps1

# Paso 2: Lab 1 - Agent básico
jupyter notebook lab-01-strands-agent.ipynb
# Ejecutar todas las celdas manualmente

# Paso 3: Lab 2 - Memoria
jupyter notebook lab-02-agentcore-memory.ipynb
# Ejecutar todas las celdas manualmente

# Paso 4: Lab 3 - Gateway
jupyter notebook lab-03-agentcore-gateway.ipynb
# Ejecutar todas las celdas manualmente

# Paso 5: Lab 4 - Runtime
jupyter notebook lab-04-agentcore-runtime.ipynb
# Ejecutar todas las celdas manualmente
# Docker build + push manual

# Paso 6: Lab 5 - Invocación
jupyter notebook lab-05-invoke-endpoint.ipynb
# Ejecutar todas las celdas manualmente

# Paso 7: Lab 6 - Frontend
jupyter notebook lab-06-frontend.ipynb
# Ejecutar todas las celdas manualmente
```

**Tiempo total:** ~45-60 minutos (con lectura y ejecución manual)

### Resume: Proceso Automatizado (3 comandos)

```bash
# Paso 1: Infraestructura (15-20 min)
cd resume/infrastructure
./deploy.ps1

# Paso 2: Runtime (5-7 min)
cd ../agent_code
python deploy_runtime.py

# Paso 3: Frontend (inmediato)
cd ../frontend
streamlit run app.py
```

**Tiempo total:** ~20-27 minutos (completamente automatizado)

## 🧪 Testing

### Labs: Testing Manual

```python
# En cada notebook, ejecutar celdas una por una
# Ejemplo en lab-04-agentcore-runtime.ipynb:

# Celda 1: Imports
from lab_helpers.lab4_runtime import app

# Celda 2: Test local
response = agent("Hello")
print(response)

# Celda 3: Build Docker
# !docker build -t agent .

# Celda 4: Push to ECR
# !docker push <ECR_URI>

# ... (muchas celdas más)
```

### Resume: Testing Automatizado

```bash
# Test unitario
cd agent_code
pytest test_runtime.py

# Test local
python runtime.py &
curl -X POST http://localhost:8080/invoke \
  -d '{"prompt":"Hello"}'

# Deploy to production
python deploy_runtime.py

# Test production
python test_production.py
```

## 📚 Documentación

### Labs: Documentación en Notebooks

**Ventajas:**
- Explicaciones detalladas paso a paso
- Outputs visibles inline
- Código + explicación juntos

**Desventajas:**
- No searchable fácilmente
- Requiere Jupyter para ver
- No está en formato markdown estándar

### Resume: Documentación en READMEs

**Ventajas:**
- Markdown estándar (GitHub-friendly)
- Searchable en IDE/GitHub
- Puede generar docs site (mkdocs)
- Copy-paste directo de comandos

**Estructura:**
```
resume/
├── README.md                    # Overview general
├── ARCHITECTURE.md              # Arquitectura detallada
├── LABS_VS_PRODUCTION.md        # Este archivo
├── infrastructure/README.md     # Cómo desplegar infra
├── agent_code/README.md         # Cómo desplegar runtime
└── frontend/README.md           # Cómo correr frontend
```

## 🎯 ¿Cuándo usar cada uno?

### Usa Labs cuando:

- ✅ Estás aprendiendo AgentCore por primera vez
- ✅ Quieres entender cada concepto paso a paso
- ✅ Necesitas experimentar interactivamente
- ✅ Estás haciendo un workshop/tutorial
- ✅ Quieres ver outputs intermedios

### Usa Resume cuando:

- ✅ Ya entiendes los conceptos básicos
- ✅ Quieres desplegar a producción rápidamente
- ✅ Necesitas código limpio y mantenible
- ✅ Quieres automatizar CI/CD
- ✅ Estás construyendo un proyecto real

## 🔄 Migración de Labs a Resume

Si ya completaste los labs y quieres migrar a producción:

```bash
# 1. No es necesario re-desplegar infraestructura
# Los recursos de CloudFormation son los mismos

# 2. Solo despliega el nuevo Runtime
cd resume/agent_code
python deploy_runtime.py
# Esto sobrescribirá el Runtime existente con código consolidado

# 3. Usa el nuevo frontend
cd ../frontend
streamlit run app.py
# Apuntará automáticamente al nuevo Runtime
```

**Ventajas de migrar:**
- Código más limpio y mantenible
- Deployment automatizado
- Mejor documentación
- Listo para CI/CD

**Desventajas:**
- Pierdes los notebooks educativos
- (Solución: Mantén ambos en carpetas separadas)

## 📊 Comparación de Líneas de Código

```
┌────────────────────────────────────────────────────────────┐
│ MÓDULO              │ LABS (LOC) │ RESUME (LOC) │ CAMBIO │
├────────────────────────────────────────────────────────────┤
│ Agent Tools         │ 199        │ 200          │ +1     │
│ Memory Hooks        │ 181        │ 250          │ +69    │
│ Runtime             │ 105        │ 150          │ +45    │
│ Utils               │ 781        │ 70           │ -711   │
│ Frontend            │ 275        │ 275          │ 0      │
│ Deploy Scripts      │ 135        │ 200          │ +65    │
├────────────────────────────────────────────────────────────┤
│ SUBTOTAL            │ 1,676      │ 1,145        │ -531   │
│                     │            │              │ (-32%) │
├────────────────────────────────────────────────────────────┤
│ Notebooks           │ 3,500+     │ 0            │ -3,500 │
├────────────────────────────────────────────────────────────┤
│ TOTAL               │ ~5,200     │ 1,145        │ -78%   │
└────────────────────────────────────────────────────────────┘
```

## 🎓 Conclusión

| Aspecto | Labs | Resume |
|---------|------|--------|
| **Propósito** | Educación | Producción |
| **Tiempo deployment** | 45-60 min | 20-27 min |
| **Código duplicado** | Alto | Cero |
| **Mantenibilidad** | Baja | Alta |
| **Automatización** | Manual | CI/CD ready |
| **Documentación** | Notebooks | Markdown |
| **Testing** | Manual | Automatizable |
| **LOC total** | ~5,200 | ~1,200 |

**Recomendación:**
1. Empieza con **Labs** para aprender
2. Migra a **Resume** para producción
3. Mantén ambos para referencia
