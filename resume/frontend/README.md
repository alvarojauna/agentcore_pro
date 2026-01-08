# Frontend - Interfaz Web de Customer Support

Esta carpeta contiene la aplicación Streamlit que proporciona una interfaz web para interactuar con el agente.

## 📁 Archivos

| Archivo | Propósito |
|---------|-----------|
| **app.py** | Aplicación principal Streamlit |
| **chat.py** | Lógica de invocación del Runtime |
| **chat_utils.py** | Utilidades de formateo |
| **requirements.txt** | Dependencias Python |

## 🚀 Inicio Rápido

### Prerequisitos

1. ✅ Infraestructura desplegada
2. ✅ Runtime desplegado
3. ✅ Python 3.12+

### Instalación

```bash
# Desde esta carpeta
pip install -r requirements.txt
```

### Ejecución

```bash
streamlit run app.py
```

La app se abrirá automáticamente en: `http://localhost:8501`

## 🔐 Autenticación

La app usa **Cognito OAuth2** para autenticación:

1. Al abrir la app, verás la pantalla de login de Cognito
2. Usa las credenciales creadas en el stack de Cognito:
   - **Email:** testuser@example.com
   - **Password:** Test123!
3. Después del login, se redirige a la app

### Flujo OAuth2

```
User → Streamlit → Cognito Hosted UI → Authorization Code
     → Token Exchange → Access Token (JWT)
     → Streamlit Session Storage
```

## 🎨 Funcionalidades

### Chat Interface

- **Streaming responses** - Ver la respuesta del agent en tiempo real
- **Context window** - Mantiene últimas 10 interacciones
- **Typing animation** - Efecto visual mientras el agent piensa
- **Clickable URLs** - Links automáticamente convertidos
- **Response timing** - Muestra tiempo de respuesta

### Session Management

```python
# Cada usuario tiene su propia sesión
session_id = uuid.uuid4()  # Único por browser tab
actor_id = auth_username    # Único por usuario (de Cognito)
```

Esto permite:
- ✅ Multi-tenancy (cada usuario ve solo sus datos)
- ✅ Memoria persistente por usuario
- ✅ Sesiones independientes por tab del browser

### Memory Integration

La app pasa el `actor_id` al Runtime, que lo usa para:

```python
# Retrieve memories específicas del usuario
namespace = f"support/customer/{actor_id}/semantic"
memories = memory_client.retrieve_memories(
    memory_id=memory_id,
    namespace=namespace,
    query=user_query
)
```

## 🔧 Configuración

### Secrets Management

La app lee configuración de **AWS Secrets Manager**:

```python
secret_name = "customer_support_agent"
secret = get_customer_support_secret()

# Secret contiene:
{
    "pool_id": "us-east-1_XXXXX",
    "client_id": "XXXXXXXXXXXXX",
    "client_secret": "XXXXXXXXXXXXX"
}
```

### Context Window

Controla cuántas interacciones previas se envían al agent:

```python
CONTEXT_WINDOW = 10  # 10 turnos (user+assistant pairs)

# Ejemplo:
# User: "Hello"
# Assistant: "Hi!"
# User: "My laptop won't turn on"
# Assistant: "Let me check..."
# ...
# Solo últimas 10 interacciones se envían al Runtime
```

¿Por qué limitar el contexto?
- ⚡ Reduce latencia (menos tokens)
- 💰 Reduce costos (menos tokens procesados)
- 🎯 Mejora relevancia (agent se enfoca en conversación reciente)

La memoria persistente maneja el contexto histórico largo plazo.

## 📊 UI Components

### Sidebar

```python
with st.sidebar:
    st.text(f"Welcome,\n{username}")
    st.button("Logout")
```

### Chat Display

```python
# Messages from session state
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
```

### Chat Input

```python
if prompt := st.chat_input("What is up?"):
    # Process user input
    # Invoke Runtime with streaming
    # Display response with animations
```

### Streaming Display

```python
# Show thinking state
message_placeholder.markdown(
    '🤖 💭 Customer Support Agent is thinking...'
)

# Stream chunks
for chunk in invoke_endpoint_streaming(...):
    accumulated_response += chunk
    message_placeholder.markdown(
        f'🤖 {accumulated_response}'
    )

# Show final response with timing
message_placeholder.markdown(
    f'🤖 {answer}<br>⏱️ Response time: {elapsed:.2f}s'
)
```

## 🧪 Testing

### Test Local (sin Runtime)

```python
# Modificar app.py para usar mock responses
MOCK_MODE = True

if MOCK_MODE:
    response = "This is a mock response for testing UI"
else:
    response = invoke_endpoint_streaming(...)
```

### Test con Runtime Local

```bash
# Terminal 1: Start Runtime
cd ../agent_code
python runtime.py

# Terminal 2: Start Frontend (apuntar a localhost)
cd ../frontend
# Modificar chat.py:
# agent_arn = "http://localhost:8080"
streamlit run app.py
```

### Test con Runtime Desplegado

```bash
# No changes needed, usa Runtime ARN de SSM
streamlit run app.py
```

## 🎨 Customización

### Cambiar Título

```python
# app.py
st.title("Customer Support Agent")  # Cambiar aquí
```

### Añadir Logo

```python
# app.py
st.logo("path/to/logo.png")
```

### Cambiar Theme

Crear archivo `.streamlit/config.toml`:

```toml
[theme]
primaryColor = "#F63366"
backgroundColor = "#FFFFFF"
secondaryBackgroundColor = "#F0F2F6"
textColor = "#262730"
font = "sans serif"
```

### Añadir Sidebar Info

```python
with st.sidebar:
    st.image("logo.png")
    st.markdown("## About")
    st.markdown("Customer Support powered by AWS")
    st.markdown("---")
    st.text(f"Welcome, {username}")
    st.button("Logout")
```

## 📊 Monitoring

### Session State Debugging

```python
# Ver estado de sesión
import streamlit as st

with st.expander("Debug Session State"):
    st.write(st.session_state)
```

### Log Requests

```python
# chat.py - añadir logging
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

logger.info(f"Invoking Runtime: {runtime_arn}")
logger.info(f"Payload: {payload}")
logger.info(f"Response: {response}")
```

## 🐛 Troubleshooting

### Error: "No module named 'streamlit_cognito_auth'"

```bash
# Instalar dependencia
pip install streamlit-cognito-auth
```

### Error: "Secret not found"

```bash
# Verificar que el secret existe
aws secretsmanager describe-secret --secret-id customer_support_agent

# Si no existe, crearlo:
aws secretsmanager create-secret \
  --name customer_support_agent \
  --secret-string '{"pool_id":"...","client_id":"...","client_secret":"..."}'
```

### Error: "Runtime invocation failed"

```python
# Verificar Runtime ARN en SSM
import boto3

ssm = boto3.client('ssm')
runtime_arn = ssm.get_parameter(
    Name='/app/customersupport/agentcore/runtime_arn'
)['Parameter']['Value']
print(f"Runtime ARN: {runtime_arn}")

# Verificar estado del Runtime
agentcore = boto3.client('bedrock-agentcore-control')
runtime_id = runtime_arn.split('/')[-1]
response = agentcore.get_agent_runtime(agentRuntimeId=runtime_id)
print(f"Status: {response['status']}")  # Should be "ACTIVE"
```

### Error: "Cognito login fails"

1. Verificar que el callback URL está configurado:
   ```bash
   # Debe incluir http://localhost:8501/
   aws cognito-idp describe-user-pool-client \
     --user-pool-id <pool-id> \
     --client-id <client-id>
   ```

2. Verificar que el usuario existe:
   ```bash
   aws cognito-idp list-users --user-pool-id <pool-id>
   ```

## 🚀 Deployment en Producción

### Opción 1: AWS App Runner

```bash
# Crear Dockerfile
FROM public.ecr.aws/docker/library/python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8501
CMD streamlit run app.py --server.port=8501 --server.address=0.0.0.0
```

Desplegar:
```bash
aws apprunner create-service \
  --service-name customer-support-frontend \
  --source-configuration ImageRepository={...}
```

### Opción 2: Amazon ECS

```bash
# Usar mismo Dockerfile
# Crear task definition + service en ECS
```

### Opción 3: Amazon Lightsail

```bash
# Deployment más simple para prototipos
aws lightsail create-container-service \
  --service-name customer-support-app \
  --power small \
  --scale 1
```

## 📞 Próximos Pasos

¡Listo! Ahora tienes una aplicación completa de customer support con:

- ✅ Interfaz web profesional
- ✅ Autenticación OAuth2
- ✅ Streaming responses
- ✅ Memoria persistente
- ✅ Multi-tenancy

**Mejoras sugeridas:**

1. Añadir chat history sidebar
2. Implementar feedback buttons (👍 👎)
3. Añadir export conversation to PDF
4. Implementar admin dashboard
5. Añadir analytics (usage tracking)
