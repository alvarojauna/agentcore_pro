# 🧠 Memoria en Sesión vs. Memoria Persistente

Guía completa sobre las diferencias entre la **Memoria en Sesión (Strands Agent)** y la **Memoria Persistente (AgentCore Memory)**.

---

## 📋 Tabla de Contenidos

- [Visión General](#visión-general)
- [Memoria en Sesión (Strands Agent)](#memoria-en-sesión-strands-agent)
- [Memoria Persistente (AgentCore Memory)](#memoria-persistente-agentcore-memory)
- [Comparación Detallada](#comparación-detallada)
- [Casos de Uso](#casos-de-uso)
- [Ejemplos Prácticos](#ejemplos-prácticos)
- [Cuándo Usar Cada Una](#cuándo-usar-cada-una)

---

## 🎯 Visión General

Existen **dos tipos de memoria** diferentes en este sistema:

```
┌─────────────────────────────────────────────────────┐
│  MEMORIA EN SESIÓN (Strands Agent)                 │
│  ✅ Implementada automáticamente                    │
│  ⏱️  Temporal (solo durante ejecución)              │
│  🖥️  Almacenada en RAM local                        │
└─────────────────────────────────────────────────────┘
                    vs
┌─────────────────────────────────────────────────────┐
│  MEMORIA PERSISTENTE (AgentCore Memory)            │
│  ❌ Requiere implementación manual (hooks)          │
│  ♾️  Permanente (días/meses/años)                   │
│  ☁️  Almacenada en AWS (DynamoDB + Vectores)        │
└─────────────────────────────────────────────────────┘
```

---

## 📝 Memoria en Sesión (Strands Agent)

### **¿Qué es?**

La memoria **temporal** que el agente mantiene automáticamente **mientras está ejecutándose**. Es parte del framework Strands y no requiere configuración adicional.

### **Características**

| Característica | Detalle |
|----------------|---------|
| **Implementación** | ✅ Automática (built-in de Strands) |
| **Duración** | ⏱️ Solo mientras el proceso Python ejecuta |
| **Almacenamiento** | 🖥️ Memoria RAM del proceso |
| **Persistencia** | ❌ Se pierde al terminar el programa |
| **Entre sesiones** | ❌ No persiste entre ejecuciones |
| **Entre usuarios** | ❌ No hay historial compartido |
| **Límite** | Context window del modelo (ej: 200K tokens) |
| **Búsqueda** | ❌ Solo acceso secuencial |
| **Costo** | 💰 Gratis (solo RAM) |

### **¿Cómo Funciona?**

```python
from strands import Agent
from strands.models import BedrockModel

model = BedrockModel(model_id="claude-haiku-4-5")
agent = Agent(model=model, tools=[tool1, tool2])

# Primera interacción
response1 = agent("¿Cuál es tu nombre?")
# Agente responde: "Soy un asistente de soporte"

# Segunda interacción EN LA MISMA SESIÓN
response2 = agent("¿Cuál dijiste que era tu nombre?")
# ✅ Agente RECUERDA: "Te dije que soy un asistente de soporte"
```

### **Almacenamiento Interno**

Internamente, Strands mantiene un array de mensajes:

```python
# Estructura interna de agent.messages
agent.messages = [
    {
        "role": "user",
        "content": [{"text": "¿Cuál es tu nombre?"}]
    },
    {
        "role": "assistant",
        "content": [{"text": "Soy un asistente de soporte"}]
    },
    {
        "role": "user",
        "content": [{"text": "¿Cuál dijiste que era tu nombre?"}]
    },
    {
        "role": "assistant",
        "content": [{"text": "Te dije que soy un asistente de soporte"}]
    }
]
```

### **Limitaciones**

❌ **Efímera:**
```python
# Sesión 1
agent = Agent(model=model, tools=tools)
agent("Prefiero ThinkPad")
# ✅ Guardado en agent.messages

# Programa termina
# 💥 agent.messages se destruye

# Sesión 2 (nuevo script)
agent = Agent(model=model, tools=tools)
agent("¿Qué me recomiendas?")
# ❌ NO recuerda "ThinkPad" (memoria perdida)
```

❌ **No cruza sesiones:**
```python
# notebook.ipynb - Celda 1
agent = Agent(model=model, tools=tools)
agent("Me llamo Juan")

# 🔄 Reiniciar kernel del notebook

# notebook.ipynb - Celda 2
agent = Agent(model=model, tools=tools)
agent("¿Cómo me llamo?")
# ❌ "No tengo esa información"
```

❌ **No cruza usuarios:**
```python
# Usuario A
agent_a = Agent(model=model, tools=tools)
agent_a("Prefiero productos Sony")

# Usuario B (mismo servidor)
agent_b = Agent(model=model, tools=tools)
agent_b("¿Qué productos prefiere el usuario A?")
# ❌ No puede acceder a conversaciones de otros usuarios
```

### **Ventajas**

✅ **Automática:** No requiere código adicional
✅ **Rápida:** Acceso instantáneo a mensajes en RAM
✅ **Simple:** Funciona out-of-the-box
✅ **Sin costo:** No usa servicios externos

### **Ideal Para:**

- 🧪 Prototipos y desarrollo local
- 📝 Conversaciones cortas de una sola sesión
- 🚀 Demos y pruebas rápidas
- 💻 Scripts que terminan después de cada tarea

---

## 💾 Memoria Persistente (AgentCore Memory)

### **¿Qué es?**

Memoria **permanente** almacenada en **AWS** que persiste **entre sesiones**, **usuarios** y **días/meses**. Requiere implementación manual mediante hooks.

### **Características**

| Característica | Detalle |
|----------------|---------|
| **Implementación** | ❌ Manual (requiere hooks) |
| **Duración** | ♾️ Permanente (configurable: días/meses/años) |
| **Almacenamiento** | ☁️ AWS (DynamoDB + S3 Vectors) |
| **Persistencia** | ✅ Sobrevive reinicios y redeploys |
| **Entre sesiones** | ✅ Historial completo entre ejecuciones |
| **Entre usuarios** | ✅ Por actor_id (multi-tenant) |
| **Límite** | Ilimitado (configurable) |
| **Búsqueda** | ✅ Semántica (vectores + embeddings) |
| **Costo** | 💰 Paga por uso (AWS) |

### **Arquitectura**

```
┌─────────────────────────────────────────────────┐
│  Python Application (tu agente)                 │
│  ┌───────────────────────────────────────────┐  │
│  │  CustomerSupportMemoryHooks               │  │
│  │  - retrieve_customer_context()            │  │
│  │  - save_support_interaction()             │  │
│  └───────────────────────────────────────────┘  │
└─────────────────────────────────────────────────┘
                    ↕️ SDK calls
┌─────────────────────────────────────────────────┐
│  AWS AgentCore Memory (Servicio administrado)  │
│  ┌─────────────────────────────────────────┐   │
│  │  Short-Term Memory (STM)                │   │
│  │  - Almacena conversaciones raw          │   │
│  │  - DynamoDB                             │   │
│  └─────────────────────────────────────────┘   │
│                     ↓                           │
│          Procesamiento asíncrono               │
│                     ↓                           │
│  ┌─────────────────────────────────────────┐   │
│  │  Long-Term Memory (LTM)                 │   │
│  │  - Extrae patrones y preferencias       │   │
│  │  - Búsqueda semántica (Vectores)        │   │
│  │  - 2 estrategias:                       │   │
│  │    * USER_PREFERENCE                    │   │
│  │    * SEMANTIC                           │   │
│  └─────────────────────────────────────────┘   │
└─────────────────────────────────────────────────┘
```

### **Componentes**

#### **1. Short-Term Memory (STM)**

Almacena conversaciones **raw** inmediatamente:

```python
memory_client.create_event(
    memory_id="mem-123",
    actor_id="customer_001",
    session_id="sess-456",
    messages=[
        ("Prefiero laptops ThinkPad con Linux", "USER"),
        ("Perfecto, buscaré opciones ThinkPad con Linux", "ASSISTANT")
    ]
)
```

**Almacenado en:** DynamoDB
**Disponible:** Inmediatamente

#### **2. Long-Term Memory (LTM)**

Procesa STM asíncronamente y extrae información relevante:

**Estrategia USER_PREFERENCE:**
```
INPUT (STM):
- "Prefiero laptops ThinkPad con Linux"
- "Mi presupuesto es $1200"

OUTPUT (LTM):
- "Customer prefers ThinkPad brand"
- "Customer requires Linux compatibility"
- "Customer budget limit: $1200"
```

**Estrategia SEMANTIC:**
```
INPUT (STM):
- "Mi laptop se sobrecalienta al editar videos"
- "Ya intenté limpiar los ventiladores"

OUTPUT (LTM):
- "Customer experiencing overheating issues"
- "Customer uses laptop for video editing"
- "Customer attempted fan cleaning"
```

**Almacenado en:** S3 Vectors (embeddings)
**Disponible:** 20-30 segundos después
**Búsqueda:** Semántica por similitud

### **¿Cómo Funciona?**

#### **Paso 1: Crear Memoria en AWS**

```python
from bedrock_agentcore.memory import MemoryClient
from bedrock_agentcore.memory.constants import StrategyType

memory_client = MemoryClient(region_name="us-east-1")

# Crear recurso de memoria
memory = memory_client.create_memory_and_wait(
    name="CustomerSupportMemory",
    description="Memory for customer support agent",
    strategies=[
        {
            StrategyType.USER_PREFERENCE.value: {
                "name": "CustomerPreferences",
                "description": "Customer preferences and behavior",
                "namespaces": ["support/customer/{actorId}/preferences"]
            }
        },
        {
            StrategyType.SEMANTIC.value: {
                "name": "CustomerSupportSemantic",
                "description": "Factual conversation information",
                "namespaces": ["support/customer/{actorId}/semantic"]
            }
        }
    ],
    event_expiry_days=90  # Retención de 90 días
)

memory_id = memory["id"]
print(f"Memory created: {memory_id}")
```

#### **Paso 2: Implementar Hooks**

```python
from strands.hooks import HookProvider, MessageAddedEvent, AfterInvocationEvent

class CustomerSupportMemoryHooks(HookProvider):
    """Conecta el agente con AgentCore Memory"""

    def __init__(self, memory_id, client, actor_id, session_id):
        self.memory_id = memory_id
        self.client = client
        self.actor_id = actor_id
        self.session_id = session_id

    def retrieve_customer_context(self, event: MessageAddedEvent):
        """Se ejecuta ANTES de procesar cada mensaje del usuario"""
        messages = event.agent.messages

        # Solo procesar mensajes del usuario
        if messages[-1]["role"] == "user":
            user_query = messages[-1]["content"][0]["text"]

            # Consultar memoria de AWS
            memories = self.client.retrieve_memories(
                memory_id=self.memory_id,
                namespace=f"support/customer/{self.actor_id}/preferences",
                query=user_query,
                top_k=3
            )

            # Formatear contexto recuperado
            context_items = []
            for memory in memories:
                text = memory["content"]["text"]
                context_items.append(f"[MEMORY] {text}")

            # Inyectar contexto en el mensaje del usuario
            if context_items:
                context_text = "\n".join(context_items)
                original_text = messages[-1]["content"][0]["text"]

                messages[-1]["content"][0]["text"] = f"""
Customer Context from previous interactions:
{context_text}

Current question:
{original_text}
"""

    def save_support_interaction(self, event: AfterInvocationEvent):
        """Se ejecuta DESPUÉS de que el agente responde"""
        messages = event.agent.messages

        if len(messages) >= 2 and messages[-1]["role"] == "assistant":
            # Extraer última pregunta y respuesta
            customer_query = None
            agent_response = None

            for msg in reversed(messages):
                if msg["role"] == "assistant" and not agent_response:
                    agent_response = msg["content"][0]["text"]
                elif msg["role"] == "user" and not customer_query:
                    customer_query = msg["content"][0]["text"]
                    break

            # Guardar en AgentCore Memory
            if customer_query and agent_response:
                self.client.create_event(
                    memory_id=self.memory_id,
                    actor_id=self.actor_id,
                    session_id=self.session_id,
                    messages=[
                        (customer_query, "USER"),
                        (agent_response, "ASSISTANT")
                    ]
                )

    def register_hooks(self, registry):
        """Registrar los hooks con Strands"""
        registry.add_callback(MessageAddedEvent, self.retrieve_customer_context)
        registry.add_callback(AfterInvocationEvent, self.save_support_interaction)
```

#### **Paso 3: Usar el Agente con Memoria**

```python
from strands import Agent

# Inicializar hooks
memory_hooks = CustomerSupportMemoryHooks(
    memory_id=memory_id,
    client=memory_client,
    actor_id="customer_001",
    session_id="session_123"
)

# Crear agente con hooks
agent = Agent(
    model=model,
    tools=tools,
    hooks=[memory_hooks]  # ← Conecta con AgentCore Memory
)

# Usar el agente
response = agent("Prefiero laptops ThinkPad con Linux")
# ✅ Hook automáticamente guarda en AWS
```

### **Flujo de Eventos**

```
Usuario: "¿Qué laptop me recomiendas?"
    ↓
MessageAddedEvent disparado
    ↓
retrieve_customer_context() ejecutado
    ├─ Consulta memoria: "Customer prefers ThinkPad"
    ├─ Consulta memoria: "Customer requires Linux"
    ├─ Consulta memoria: "Budget limit: $1200"
    └─ Inyecta contexto en el prompt
    ↓
Prompt modificado:
"Customer Context:
 [MEMORY] Customer prefers ThinkPad
 [MEMORY] Customer requires Linux
 [MEMORY] Budget limit: $1200

 Current question:
 ¿Qué laptop me recomiendas?"
    ↓
Agente procesa con contexto enriquecido
    ↓
Agente responde: "Basándome en tus preferencias
                   (ThinkPad, Linux, $1200)..."
    ↓
AfterInvocationEvent disparado
    ↓
save_support_interaction() ejecutado
    └─ Guarda conversación en AWS
```

### **Ventajas**

✅ **Persistente:** Sobrevive reinicios, redeploys, fallos
✅ **Multi-sesión:** Historial completo entre ejecuciones
✅ **Multi-usuario:** Por actor_id (aislamiento)
✅ **Búsqueda semántica:** Encuentra información relevante
✅ **Procesamiento LTM:** Extrae patrones automáticamente
✅ **Escalable:** Ilimitada capacidad de almacenamiento
✅ **Producción:** Listo para ambientes enterprise

### **Desventajas**

❌ **Complejo:** Requiere implementar hooks
❌ **Costo:** Servicios AWS pagos
❌ **Latencia:** ~100-200ms por consulta
❌ **Setup:** Requiere configuración inicial

### **Ideal Para:**

- 🏢 Aplicaciones en producción
- 👥 Múltiples usuarios/clientes
- 📅 Conversaciones de largo plazo
- 🔍 Búsqueda de historial
- 🤖 Personalización avanzada

---

## 📊 Comparación Detallada

### **Tabla Completa de Características**

| Aspecto | Memoria EN SESIÓN | Memoria PERSISTENTE |
|---------|-------------------|---------------------|
| **Framework** | Strands Agent | AgentCore Memory |
| **Implementación** | ✅ Automática | ❌ Manual (hooks) |
| **Código requerido** | 0 líneas | ~100 líneas |
| **Duración** | Mientras ejecuta | Permanente |
| **Almacenamiento** | RAM (local) | AWS (cloud) |
| **Tamaño límite** | Context window | Ilimitado |
| **Persiste reinicios** | ❌ | ✅ |
| **Entre sesiones** | ❌ | ✅ |
| **Entre usuarios** | ❌ | ✅ (por actor_id) |
| **Búsqueda** | Secuencial | Semántica (vectores) |
| **Procesamiento** | Ninguno | LTM extrae patrones |
| **Latencia** | ~0ms | ~100-200ms |
| **Costo** | Gratis | AWS (pago por uso) |
| **Setup time** | Inmediato | ~3-5 min (crear recurso) |
| **Escalabilidad** | Single instance | Multi-tenant |
| **Backup** | ❌ | ✅ AWS managed |
| **Observability** | ❌ | ✅ CloudWatch logs |

### **Comparación de Arquitectura**

#### **Memoria EN SESIÓN:**

```
┌─────────────────────────┐
│  Python Process         │
│  ┌───────────────────┐  │
│  │ Agent             │  │
│  │ ┌───────────────┐ │  │
│  │ │ messages: []  │ │  │  ← Array en RAM
│  │ │ - msg1        │ │  │
│  │ │ - msg2        │ │  │
│  │ │ - msg3        │ │  │
│  │ └───────────────┘ │  │
│  └───────────────────┘  │
└─────────────────────────┘
         ↓ Termina
         💥 Se pierde
```

#### **Memoria PERSISTENTE:**

```
┌─────────────────────────┐
│  Python Process         │
│  ┌───────────────────┐  │
│  │ Agent + Hooks     │  │
│  │ ┌───────────────┐ │  │
│  │ │ messages: []  │ │  │
│  │ └───────────────┘ │  │
│  │        ↕️          │  │
│  │ ┌───────────────┐ │  │
│  │ │ Memory Hooks  │ │  │  ← Tu código
│  │ │ - save()      │ │  │
│  │ │ - retrieve()  │ │  │
│  │ └───────────────┘ │  │
│  └───────────────────┘  │
└─────────────────────────┘
         ↕️ SDK calls
┌─────────────────────────┐
│  AWS AgentCore Memory   │
│  ┌───────────────────┐  │
│  │ DynamoDB (STM)    │  │  ← Persistente
│  │ S3 Vectors (LTM)  │  │  ← Para siempre
│  └───────────────────┘  │
└─────────────────────────┘
```

---

## 🎯 Casos de Uso

### **Cuándo Usar Memoria EN SESIÓN**

#### ✅ **Caso 1: Prototipado Local**

```python
# Desarrollo rápido de agente
agent = Agent(model=model, tools=[search, calculator])

# Probar múltiples interacciones
agent("¿Cuánto es 5 + 3?")  # "8"
agent("Multiplica eso por 2")  # "16" (recuerda "8")
agent("Ahora divide por 4")  # "4" (recuerda "16")

# ✅ Perfecto para desarrollo
# ❌ No apto para producción
```

#### ✅ **Caso 2: Scripts One-Shot**

```python
# Script que procesa batch y termina
agent = Agent(model=model, tools=[...])

for item in batch_items:
    result = agent(f"Procesar {item}")
    save_to_database(result)

# Termina → memoria se pierde (OK, no se necesita)
```

#### ✅ **Caso 3: Demos y Presentaciones**

```python
# Demo en vivo
agent = Agent(model=model, tools=[...])

# Conversación de demostración
agent("Hola, ¿qué puedes hacer?")
agent("¿Puedes buscar información sobre Python?")
agent("Ahora compara con JavaScript")

# ✅ La demo funciona perfectamente
# ❌ Después de cerrar, se pierde (no importa)
```

---

### **Cuándo Usar Memoria PERSISTENTE**

#### ✅ **Caso 1: Aplicación Web Multi-Usuario**

```python
# Usuario A (lunes 9am)
memory_hooks_a = CustomerSupportMemoryHooks(
    memory_id=memory_id,
    actor_id="customer_001",  # ← Identificador único
    session_id=uuid.uuid4()
)
agent_a = Agent(model=model, hooks=[memory_hooks_a])
agent_a("Prefiero productos Sony")
# ✅ Guarda en AWS

# Usuario B (lunes 10am)
memory_hooks_b = CustomerSupportMemoryHooks(
    memory_id=memory_id,
    actor_id="customer_002",  # ← Diferente usuario
    session_id=uuid.uuid4()
)
agent_b = Agent(model=model, hooks=[memory_hooks_b])
agent_b("Prefiero productos Samsung")
# ✅ Guarda en AWS (aislado de Usuario A)

# Usuario A regresa (martes 3pm)
memory_hooks_a2 = CustomerSupportMemoryHooks(
    memory_id=memory_id,
    actor_id="customer_001",  # ← Mismo identificador
    session_id=uuid.uuid4()
)
agent_a2 = Agent(model=model, hooks=[memory_hooks_a2])
agent_a2("¿Qué productos recomendaste?")
# ✅ Recupera: "Basándome en tu preferencia por Sony..."
```

#### ✅ **Caso 2: Chatbot de Soporte 24/7**

```python
# Lunes 9am - Primera interacción
agent = Agent(model=model, hooks=[memory_hooks])
agent("Mi producto con serial ABC123 está fallando")
# ✅ Guarda: serial number, problema

# Martes 3pm - Segunda interacción (nuevo despliegue)
agent = Agent(model=model, hooks=[memory_hooks])
agent("¿Recuerdas mi problema de ayer?")
# ✅ Recupera: "Sí, tu producto ABC123 estaba fallando"

# Miércoles 10am - Tercera interacción
agent = Agent(model=model, hooks=[memory_hooks])
agent("¿Ya enviaron el reemplazo?")
# ✅ Recupera contexto completo de la conversación
```

#### ✅ **Caso 3: Asistente Personal**

```python
# Semana 1
agent("Me gusta hacer ejercicio por las mañanas")
agent("Prefiero café negro sin azúcar")
agent("Mis reuniones importantes son los martes")
# ✅ Todo guardado en LTM

# Semana 2 (nueva sesión)
agent("Recuérdame mis preferencias")
# ✅ "Haces ejercicio por las mañanas, tomas café negro..."

# Semana 3
agent("¿Qué día tengo reuniones importantes?")
# ✅ "Los martes tienes reuniones importantes"
```

---

## 💻 Ejemplos Prácticos

### **Ejemplo 1: Sin AgentCore Memory (Lab 1)**

```python
# ========== lab-01-create-an-agent.ipynb ==========

from strands import Agent
from strands.models import BedrockModel

model = BedrockModel(model_id="claude-haiku-4-5")
agent = Agent(model=model, tools=[get_product_info, get_return_policy])

# ----- Celda 1 -----
response1 = agent("Prefiero laptops ThinkPad con Linux")
print(response1)
# "Entendido, te gustan los ThinkPad con Linux"

# ----- Celda 2 (misma sesión) -----
response2 = agent("¿Qué me recomiendas?")
print(response2)
# ✅ "Basándome en lo que dijiste, te recomiendo ThinkPad X1
#     con soporte para Linux..."
# ✅ FUNCIONA - agent.messages tiene el historial

# ========== REINICIAS EL NOTEBOOK ==========

agent = Agent(model=model, tools=[get_product_info, get_return_policy])

# ----- Celda 3 (nueva sesión) -----
response3 = agent("¿Qué me recomiendas?")
print(response3)
# ❌ "Puedo recomendarte varias opciones de laptops.
#     ¿Tienes alguna preferencia?"
# ❌ NO RECUERDA - agent.messages está vacío
```

---

### **Ejemplo 2: Con AgentCore Memory (Lab 2)**

```python
# ========== lab-02-agentcore-memory.ipynb ==========

from strands import Agent
from strands.models import BedrockModel
from bedrock_agentcore.memory import MemoryClient
from lab_helpers.lab2_memory import CustomerSupportMemoryHooks

# ----- Crear memoria en AWS (una sola vez) -----
memory_client = MemoryClient(region_name="us-east-1")
memory = memory_client.create_memory_and_wait(
    name="CustomerSupportMemory",
    strategies=[...]
)
memory_id = memory["id"]

# ----- Inicializar hooks -----
memory_hooks = CustomerSupportMemoryHooks(
    memory_id=memory_id,
    client=memory_client,
    actor_id="customer_001",
    session_id="session_123"
)

# ----- Crear agente con memoria -----
model = BedrockModel(model_id="claude-haiku-4-5")
agent = Agent(
    model=model,
    tools=[get_product_info, get_return_policy],
    hooks=[memory_hooks]  # ← DIFERENCIA CLAVE
)

# ----- Celda 1 -----
response1 = agent("Prefiero laptops ThinkPad con Linux")
print(response1)
# "Entendido, te gustan los ThinkPad con Linux"
# ✅ Hook automáticamente guarda en AWS

# ========== REINICIAS EL NOTEBOOK ==========

# ----- Celda 2 (nueva sesión, días después) -----
from lab_helpers.utils import get_ssm_parameter

memory_id = get_ssm_parameter("/app/customersupport/agentcore/memory_id")

memory_hooks = CustomerSupportMemoryHooks(
    memory_id=memory_id,
    client=memory_client,
    actor_id="customer_001",  # ← Mismo actor_id
    session_id="session_456"  # ← Nueva sesión
)

agent = Agent(
    model=model,
    tools=[get_product_info, get_return_policy],
    hooks=[memory_hooks]
)

response2 = agent("¿Qué me recomiendas?")
print(response2)
# ✅ "Basándome en tus preferencias previas (ThinkPad, Linux),
#     te recomiendo el ThinkPad X1 Carbon..."
# ✅ RECUERDA - recuperó de AWS
```

---

### **Ejemplo 3: Comparación Lado a Lado**

```python
# ==========================================
# SIN AGENTCORE MEMORY (Memoria en Sesión)
# ==========================================

# Día 1 - 9am
agent = Agent(model=model, tools=tools)
agent("Me gustan los auriculares Sony")
agent("Prefiero conexión Bluetooth")
# ✅ Funciona en la misma sesión

# Programa termina
# 💥 Memoria perdida

# Día 2 - 3pm (nueva ejecución)
agent = Agent(model=model, tools=tools)
agent("¿Qué auriculares me recomendaste?")
# ❌ "No tengo información de conversaciones previas"


# ==========================================
# CON AGENTCORE MEMORY (Memoria Persistente)
# ==========================================

# Día 1 - 9am
memory_hooks = CustomerSupportMemoryHooks(...)
agent = Agent(model=model, tools=tools, hooks=[memory_hooks])
agent("Me gustan los auriculares Sony")
agent("Prefiero conexión Bluetooth")
# ✅ Hook guarda en AWS automáticamente

# Programa termina
# ✅ Memoria persiste en AWS

# Día 2 - 3pm (nueva ejecución)
memory_hooks = CustomerSupportMemoryHooks(...)  # Mismo actor_id
agent = Agent(model=model, tools=tools, hooks=[memory_hooks])
agent("¿Qué auriculares me recomendaste?")
# ✅ "Basándome en tus preferencias (Sony, Bluetooth)..."
```

---

## 🎓 Cuándo Usar Cada Una

### **Decision Tree**

```
¿Necesitas que la memoria persista entre sesiones?
    │
    ├─ NO → Usa MEMORIA EN SESIÓN
    │       ✅ Strands built-in
    │       ✅ Cero configuración
    │       ✅ Gratis
    │
    └─ SÍ → ¿Tienes múltiples usuarios?
            │
            ├─ NO → ¿Necesitas búsqueda semántica?
            │       │
            │       ├─ NO → Considera database simple
            │       │
            │       └─ SÍ → Usa AGENTCORE MEMORY
            │
            └─ SÍ → Usa AGENTCORE MEMORY
                    ✅ Multi-tenant por actor_id
                    ✅ Búsqueda semántica
                    ✅ Procesamiento LTM
```

### **Matriz de Decisión**

| Escenario | Memoria en Sesión | AgentCore Memory |
|-----------|-------------------|------------------|
| **Prototipo local** | ✅ Ideal | ❌ Overkill |
| **Demo/Presentación** | ✅ Suficiente | ❌ Innecesario |
| **Script batch** | ✅ Perfecto | ❌ No necesario |
| **Desarrollo** | ✅ Rápido | ⚠️ Opcional |
| **Testing** | ✅ Simple | ⚠️ Según caso |
| **Producción single-user** | ⚠️ Limitado | ✅ Recomendado |
| **Producción multi-user** | ❌ No escala | ✅ Obligatorio |
| **Chatbot 24/7** | ❌ Se pierde | ✅ Necesario |
| **Asistente personal** | ❌ No persiste | ✅ Esencial |
| **SaaS multi-tenant** | ❌ No funciona | ✅ Requerido |

---

## 📈 Evolución: Lab 1 → Lab 2 → Lab 4

### **Lab 1: Solo Memoria en Sesión**

```python
# Agente básico
agent = Agent(
    model=model,
    tools=[get_product_info, get_return_policy, web_search]
)

# ✅ Funciona localmente
# ❌ No persiste
# ❌ No escala
```

### **Lab 2: + Memoria Persistente**

```python
# Agente con memoria
memory_hooks = CustomerSupportMemoryHooks(...)
agent = Agent(
    model=model,
    tools=[get_product_info, get_return_policy, web_search],
    hooks=[memory_hooks]  # ← Añade persistencia
)

# ✅ Funciona localmente
# ✅ Persiste en AWS
# ✅ Multi-sesión
# ❌ Aún no en producción
```

### **Lab 4: + Runtime en Producción**

```python
# lab_helpers/lab4_runtime.py

from bedrock_agentcore.runtime import BedrockAgentCoreApp

app = BedrockAgentCoreApp()

@app.entrypoint
async def invoke(payload, context=None):
    # Obtiene actor_id del JWT token
    actor_id = extract_actor_from_jwt(context)

    # Inicializa memoria para este usuario
    memory_hooks = CustomerSupportMemoryHooks(
        memory_id=memory_id,
        actor_id=actor_id,  # ← Diferente por usuario
        session_id=generate_session_id()
    )

    # Crea agente con memoria
    agent = Agent(
        model=model,
        tools=all_tools,
        hooks=[memory_hooks]
    )

    return agent(payload["prompt"])

# ✅ Funciona en producción
# ✅ Persiste en AWS
# ✅ Multi-usuario (por actor_id)
# ✅ Escalable
```

---

## 🔑 Puntos Clave

### **Memoria EN SESIÓN:**
- ✅ **Automática** - Ya incluida en Strands
- ⏱️ **Temporal** - Solo durante ejecución
- 🖥️ **Local** - RAM del proceso
- 💰 **Gratis** - Sin costos adicionales
- 🚀 **Rápida** - Sin latencia de red

### **Memoria PERSISTENTE:**
- ❌ **Manual** - Requiere hooks
- ♾️ **Permanente** - Días/meses/años
- ☁️ **Cloud** - AWS DynamoDB + S3
- 💰 **Paga** - Costos de AWS
- 🔍 **Semántica** - Búsqueda inteligente

### **Regla de Oro:**

```
Si tu agente NO necesita recordar nada después de terminar
  → Usa MEMORIA EN SESIÓN

Si tu agente DEBE recordar entre sesiones/usuarios/días
  → Usa AGENTCORE MEMORY
```

---

## 📚 Recursos Adicionales

- [Documentación Strands Agents](https://strandsagents.com/latest/)
- [Amazon Bedrock AgentCore Memory](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/memory.html)
- [AgentCore Memory Deep Dive](https://aws.amazon.com/blogs/machine-learning/amazon-bedrock-agentcore-memory-building-context-aware-agents/)
- [Lab 1: Create Agent](lab-01-create-an-agent.ipynb)
- [Lab 2: Add Memory](lab-02-agentcore-memory.ipynb)

---

**Última actualización:** 2026-01-07
