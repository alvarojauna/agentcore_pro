# 🔄 Flujo de Ejecución Completo - AgentCore E2E Tutorial

Este documento describe el orden completo de ejecución desde la infraestructura inicial hasta el frontend funcional.

---

## 📋 Tabla de Contenidos

- [Visión General](#visión-general)
- [Fase 0: Despliegue Inicial (Prerequisitos)](#fase-0-despliegue-inicial-prerequisitos)
- [Fase 1-5: Desarrollo del Agente (Labs 1-5)](#fase-1-5-desarrollo-del-agente-labs-1-5)
- [Fase 6: Frontend (Lab 6)](#fase-6-frontend-lab-6)
- [Cronología Visual](#cronología-visual)
- [Resumen de Recursos Creados](#resumen-de-recursos-creados)

---

## 🎯 Visión General

```
FASE 0: Infraestructura Base (prereq.ps1)
   ↓
FASE 1-5: Desarrollo del Agente (Labs 1-5)
   ↓
FASE 6: Frontend (Lab 6)
   ↓
✅ Sistema Completo Funcionando
```

---

## 📦 FASE 0: Despliegue Inicial (Prerequisitos)

### **Objetivo:** Crear toda la infraestructura base de AWS

### **Ejecución:**

```powershell
# Usuario ejecuta en su terminal local (Windows)
.\scripts\prereq.ps1
```

### **¿Qué hace este script?**

```
┌──────────────────────────────────────────────────────┐
│  1. Obtener AWS Account ID y Region                 │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  2. Crear S3 Bucket                                  │
│     customersupport112-{account}-{region}            │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  3. Comprimir y Subir Código Lambda                  │
│     - lambda.zip (código Python)                     │
│     - ddgs-layer.zip (DuckDuckGo Search)             │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  4. Desplegar CloudFormation Stack 1                 │
│     CustomerSupportStackInfra                        │
│     (prerequisite/infrastructure.yaml)               │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────┐
        │  Recursos Creados:        │
        ├───────────────────────────┤
        │  ✅ DynamoDB Tables (2)   │
        │     - WarrantyTable       │
        │     - CustomerProfileTable│
        │  ✅ Lambda Functions (3)  │
        │     - CustomerSupportLambda│
        │     - PopulateDataFunction│
        │     - KnowledgeBaseSetup  │
        │  ✅ Lambda Layers (2)     │
        │     - DDGSLayer           │
        │     - Boto3Layer          │
        │  ✅ Knowledge Base        │
        │     - S3 Bucket           │
        │     - Vector Store        │
        │     - 6 documentos técnicos│
        │  ✅ IAM Roles (4)         │
        │     - RuntimeAgentCoreRole│
        │     - GatewayAgentCoreRole│
        │     - LambdaRoles         │
        │     - BedrockServiceRole  │
        │  ✅ SSM Parameters (7)    │
        └───────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  5. Desplegar CloudFormation Stack 2                 │
│     CustomerSupportStackCognito                      │
│     (prerequisite/cognito.yaml)                      │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────┐
        │  Recursos Creados:        │
        ├───────────────────────────┤
        │  ✅ Cognito User Pool     │
        │  ✅ User Groups (2)       │
        │     - admin               │
        │     - customer            │
        │  ✅ App Clients (2)       │
        │     - WebUserPoolClient   │
        │     - MachineUserPoolClient│
        │  ✅ Resource Server       │
        │  ✅ User Pool Domain      │
        │  ✅ Lambda Post-Signup    │
        │  ✅ SSM Parameters (7)    │
        └───────────────────────────┘
                    ↓
        ┌───────────────────────────┐
        │  ✅ INFRAESTRUCTURA BASE  │
        │     COMPLETAMENTE         │
        │     DESPLEGADA            │
        └───────────────────────────┘
```

### **Tiempo Estimado:** 10-15 minutos

### **Recursos AWS Creados:** 31+ recursos

---

## 🤖 FASE 1-5: Desarrollo del Agente (Labs 1-5)

### **Objetivo:** Construir y desplegar el agente de soporte desde prototipo hasta producción

---

### **📓 Lab 1: Crear Prototipo del Agente**
**Archivo:** `lab-01-create-an-agent.ipynb`

```
┌──────────────────────────────────────────────────────┐
│  1. Instalar dependencias                            │
│     %pip install -r requirements.txt                 │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  2. Implementar herramientas locales (@tool)         │
│     - get_return_policy()                            │
│     - get_product_info()                             │
│     - web_search()                                   │
│     - get_technical_support()                        │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  3. Sincronizar Knowledge Base                       │
│     - Descargar documentos de S3                     │
│     - Ejecutar ingestion job                         │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  4. Crear agente con Strands                         │
│     agent = Agent(model, tools, system_prompt)       │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  5. Probar agente localmente                         │
│     response = agent("¿Política de devolución?")     │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────┐
        │  ✅ AGENTE PROTOTIPO      │
        │     FUNCIONAL LOCALMENTE  │
        └───────────────────────────┘
```

**Recursos Creados:** Ninguno (todo local)

**Tiempo Estimado:** 15 minutos

---

### **💾 Lab 2: Añadir Memoria Persistente**
**Archivo:** `lab-02-agentcore-memory.ipynb`

```
┌──────────────────────────────────────────────────────┐
│  1. Crear AgentCore Memory                           │
│     memory_manager.get_or_create_memory()            │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────┐
        │  Nuevo Recurso AWS:       │
        │  ✅ AgentCore Memory      │
        │     - Short-Term Memory   │
        │     - Long-Term Memory    │
        │     - 2 Namespaces:       │
        │       * preferences       │
        │       * semantic          │
        └───────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  2. Poblar memoria con interacciones previas         │
│     memory_client.create_event()                     │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  3. Crear agente con memoria                         │
│     session_manager=AgentCoreMemorySessionManager()  │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  4. Probar personalización                           │
│     - Agente recuerda preferencias                   │
│     - Contexto entre conversaciones                  │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────┐
        │  ✅ AGENTE CON MEMORIA    │
        │     PERSISTENTE           │
        └───────────────────────────┘
```

**Recursos Creados:** 1 AgentCore Memory (AWS)

**Tiempo Estimado:** 10 minutos

---

### **🔐 Lab 3: Gateway e Identity**
**Archivo:** `lab-03-agentcore-gateway.ipynb`

```
┌──────────────────────────────────────────────────────┐
│  1. Crear AgentCore Gateway                          │
│     bedrock_agentcore_client.create_gateway()        │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────┐
        │  Nuevo Recurso AWS:       │
        │  ✅ AgentCore Gateway     │
        └───────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  2. Configurar Lambda como target                    │
│     - check_warranty_status                          │
│     - web_search                                     │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  3. Configurar autenticación OAuth2                  │
│     - Inbound: Cognito JWT                           │
│     - Outbound: IAM (Lambda)                         │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  4. Probar herramientas compartidas                  │
│     gateway_client.invoke_tool()                     │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────┐
        │  ✅ HERRAMIENTAS          │
        │     COMPARTIDAS CON       │
        │     AUTENTICACIÓN         │
        └───────────────────────────┘
```

**Recursos Creados:** 1 AgentCore Gateway (AWS)

**Tiempo Estimado:** 20 minutos

---

### **☁️ Lab 4: Desplegar a Producción (Runtime)**
**Archivo:** `lab-04-agentcore-runtime.ipynb`

```
┌──────────────────────────────────────────────────────┐
│  1. Crear Dockerfile para el agente                  │
│     - Código del agente                              │
│     - Dependencias (requirements.txt)                │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  2. Build imagen Docker                              │
│     docker build -t agentcore-customer-support .     │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  3. Crear repositorio ECR                            │
│     ecr_client.create_repository()                   │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────┐
        │  Nuevo Recurso AWS:       │
        │  ✅ ECR Repository        │
        └───────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  4. Push imagen a ECR                                │
│     docker push {account}.dkr.ecr.{region}/...       │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  5. Crear AgentCore Runtime                          │
│     bedrock_agentcore_client.create_runtime()        │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────┐
        │  Nuevo Recurso AWS:       │
        │  ✅ AgentCore Runtime     │
        │     - ARN guardado        │
        │     - Endpoint activo     │
        └───────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  6. Configurar CloudWatch Logs                       │
│     - Log group creado                               │
│     - X-Ray tracing habilitado                       │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  7. Probar Runtime                                   │
│     invoke_runtime(runtime_arn, payload, jwt_token)  │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────┐
        │  ✅ AGENTE EN PRODUCCIÓN  │
        │     ESCALABLE Y           │
        │     OBSERVABLE            │
        └───────────────────────────┘
```

**Recursos Creados:**
- 1 ECR Repository
- 1 AgentCore Runtime ⭐ **CRÍTICO para Lab 6**
- 1 CloudWatch Log Group

**Tiempo Estimado:** 15 minutos

**⚠️ IMPORTANTE:** Este lab guarda `runtime_arn` que será usado en Lab 6.

---

### **📊 Lab 5: Evaluaciones Online**
**Archivo:** `lab-05-agentcore-evals.ipynb`

```
┌──────────────────────────────────────────────────────┐
│  1. Crear dataset de evaluación                      │
│     - Preguntas de prueba                            │
│     - Respuestas esperadas                           │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  2. Configurar evaluaciones con Bedrock              │
│     bedrock_client.create_evaluation_job()           │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  3. Ejecutar evaluaciones                            │
│     - Correctness                                    │
│     - Helpfulness                                    │
│     - Relevance                                      │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  4. Analizar resultados                              │
│     - Métricas de calidad                            │
│     - Identificar mejoras                            │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────┐
        │  ✅ SISTEMA DE            │
        │     EVALUACIÓN CONTINUA   │
        └───────────────────────────┘
```

**Recursos Creados:** Ninguno permanente (evaluations son jobs temporales)

**Tiempo Estimado:** 15 minutos

---

## 🌐 FASE 6: Frontend (Lab 6)

### **Objetivo:** Crear interfaz web para que clientes interactúen con el agente

**Archivo:** `lab-06-frontend.ipynb`

```
┌──────────────────────────────────────────────────────┐
│  CELDA 1: Instalar dependencias del frontend        │
│  %pip install -r lab_helpers/lab5_frontend/requirements.txt │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  CELDA 2: Obtener URL de acceso a Streamlit         │
│  from sagemaker_helper import get_streamlit_url      │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────────────────┐
        │  sagemaker_helper.py                  │
        │  (NO DESPLIEGA INFRAESTRUCTURA)       │
        └───────────────────────────────────────┘
                    ↓
    ┌─────────────────────────────────────────────┐
    │  ¿Está ejecutándose en SageMaker Studio?    │
    └─────────────────────────────────────────────┘
              ↓                    ↓
         [SÍ]                  [NO]
              ↓                    ↓
    ┌──────────────────┐  ┌──────────────────┐
    │ Lee metadata:    │  │ Usa localhost:   │
    │ - DomainId       │  │                  │
    │ - SpaceName      │  │ http://          │
    │                  │  │ localhost:8501   │
    │ Genera URL:      │  │                  │
    │ https://{domain}.│  └──────────────────┘
    │ sagemaker/       │
    │ {space}/         │
    │ proxy/8501/      │
    └──────────────────┘
              ↓
        streamlit_url
              ↓
┌──────────────────────────────────────────────────────┐
│  CELDA 3: Iniciar aplicación Streamlit              │
│  !cd lab_helpers/lab5_frontend/ && streamlit run main.py │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────────────────┐
        │  lab_helpers/lab5_frontend/main.py    │
        │  (Aplicación Streamlit)               │
        └───────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  1. Importar componentes                             │
│     - streamlit_cognito_auth                         │
│     - chat.py (ChatManager)                          │
│     - chat_utils.py                                  │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  2. Obtener configuración de Cognito                 │
│     get_customer_support_secret()                    │
│     - pool_id (de SSM Parameter Store)               │
│     - client_id (de SSM Parameter Store)             │
│     - client_secret (de Secrets Manager)             │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  3. Inicializar autenticación                        │
│     authenticator = CognitoAuthenticator(...)        │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  4. Mostrar pantalla de login                        │
│     is_logged_in = authenticator.login()             │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────┐
        │  Usuario ve login screen  │
        │  ┌─────────────────────┐  │
        │  │ Email:    [_______] │  │
        │  │ Password: [_______] │  │
        │  │ [  LOGIN  ]         │  │
        │  └─────────────────────┘  │
        └───────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  Usuario ingresa credenciales                        │
│  Username: testuser                                  │
│  Password: MyPassword123!                            │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  5. Cognito OAuth2 Flow                              │
│     Authorization Code Grant                         │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────┐
        │  ✅ JWT Tokens obtenidos: │
        │  - access_token           │
        │  - id_token               │
        │  - refresh_token          │
        └───────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  6. Mostrar interfaz de chat                         │
│     st.title("Customer Support Agent")               │
│     st.chat_input("What is up?")                     │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────────────────┐
        │  Usuario ve chat interface:           │
        │  ┌─────────────────────────────────┐  │
        │  │ Customer Support Agent          │  │
        │  │ ───────────────────────────────│  │
        │  │                                 │  │
        │  │ [Chat messages appear here]    │  │
        │  │                                 │  │
        │  │ ───────────────────────────────│  │
        │  │ What is up? [_____________] ⮕  │  │
        │  └─────────────────────────────────┘  │
        └───────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  Usuario escribe: "¿Cuál es la política de          │
│  devolución para laptops?"                           │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  7. chat.py: invoke_endpoint_streaming()             │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  8. Construir payload                                │
│     {                                                │
│       "prompt": "¿Cuál es la política...",           │
│       "actor_id": "testuser"                         │
│     }                                                │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  9. Invocar AgentCore Runtime                        │
│     POST https://{runtime_arn}.execute-api...        │
│     Authorization: Bearer {jwt_token}                │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────────────────┐
        │  AgentCore Runtime (Lab 4)            │
        │  ├─> Valida JWT token                 │
        │  ├─> Ejecuta agente                   │
        │  ├─> Usa herramientas (Gateway)       │
        │  ├─> Consulta memoria                 │
        │  └─> Genera respuesta                 │
        └───────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  10. Recibir respuesta en streaming                  │
│      chunk1: "La política"                           │
│      chunk2: " de devolución"                        │
│      chunk3: " para laptops..."                      │
└──────────────────────────────────────────────────────┘
                    ↓
┌──────────────────────────────────────────────────────┐
│  11. Mostrar respuesta en tiempo real                │
│      🤖 La política de devolución para laptops...    │
│      ⏱️ Response time: 2.34 seconds                  │
└──────────────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────────┐
        │  ✅ FRONTEND FUNCIONAL    │
        │     CONECTADO AL RUNTIME  │
        │     CON AUTENTICACIÓN     │
        └───────────────────────────┘
```

**Recursos Creados:** Ninguno (Streamlit corre localmente)

**Recursos Utilizados:**
- ✅ AgentCore Runtime (del Lab 4) ⭐
- ✅ Cognito User Pool (del Lab 0)
- ✅ SSM Parameters (del Lab 0)

**Tiempo Estimado:** 5 minutos

---

## ⏱️ Cronología Visual

```
T = 0 min
│
├─ [FASE 0] prereq.ps1 ejecutado
│  └─> CloudFormation stacks desplegados (10-15 min)
│      ✅ DynamoDB, Lambda, Cognito, KB, IAM Roles
│
T = 15 min
│
├─ [Lab 1] Crear prototipo (15 min)
│  └─> Agente local funcional
│
T = 30 min
│
├─ [Lab 2] Añadir memoria (10 min)
│  └─> AgentCore Memory creado
│
T = 40 min
│
├─ [Lab 3] Gateway e Identity (20 min)
│  └─> AgentCore Gateway creado
│
T = 60 min
│
├─ [Lab 4] Deploy a Runtime ⭐ CRÍTICO (15 min)
│  └─> Docker build, ECR push, Runtime creado
│  └─> RUNTIME_ARN guardado para Lab 6
│
T = 75 min
│
├─ [Lab 5] Evaluaciones (15 min)
│  └─> Sistema de evaluación configurado
│
T = 90 min
│
├─ [Lab 6] Frontend (5 min)
│  ├─> sagemaker_helper.get_streamlit_url()
│  │   └─> Solo lee metadata (0.5 seg)
│  │   └─> NO despliega infraestructura
│  │
│  └─> streamlit run main.py
│      └─> Inicia servidor local (inmediato)
│      └─> Conecta a Runtime existente
│      └─> Usuario puede chatear
│
T = 95 min
│
└─> ✅ SISTEMA COMPLETO FUNCIONANDO
```

---

## 📦 Resumen de Recursos Creados

### **Fase 0 (prereq.ps1)**
| Recurso | Cantidad | Servicio AWS |
|---------|----------|--------------|
| DynamoDB Tables | 2 | DynamoDB |
| Lambda Functions | 4 | Lambda |
| Lambda Layers | 2 | Lambda |
| Knowledge Base | 1 | Bedrock |
| S3 Buckets | 2 | S3 |
| Vector Store | 1 | S3 Vectors |
| IAM Roles | 4 | IAM |
| Cognito User Pool | 1 | Cognito |
| App Clients | 2 | Cognito |
| SSM Parameters | 14 | Systems Manager |
| **Total Fase 0** | **33** | - |

### **Labs 1-5**
| Recurso | Lab | Servicio AWS |
|---------|-----|--------------|
| AgentCore Memory | Lab 2 | Bedrock AgentCore |
| AgentCore Gateway | Lab 3 | Bedrock AgentCore |
| ECR Repository | Lab 4 | ECR |
| AgentCore Runtime ⭐ | Lab 4 | Bedrock AgentCore |
| CloudWatch Log Group | Lab 4 | CloudWatch |
| **Total Labs 1-5** | **5** | - |

### **Lab 6**
| Recurso | Cantidad | Ubicación |
|---------|----------|-----------|
| Streamlit App | 1 | Local (notebook) |
| **Total Lab 6** | **0** | Sin recursos AWS nuevos |

### **TOTAL GENERAL**
| Fase | Recursos |
|------|----------|
| Infraestructura Base | 33 |
| Labs 1-5 | 5 |
| Lab 6 | 0 |
| **TOTAL** | **38 recursos AWS** |

---

## 🔑 Puntos Clave

| Aspecto | Descripción |
|---------|-------------|
| **sagemaker_helper.py** | 🔗 Solo genera URL, **NO despliega infraestructura** |
| **Infraestructura base** | 🏗️ Desplegada en **FASE 0** (prereq.ps1) |
| **Runtime** | ☁️ Desplegado en **Lab 4** |
| **Frontend (Lab 6)** | 🖥️ Se ejecuta **localmente** en el notebook |
| **Conexión** | 📡 Frontend → Runtime (usa ARN del Lab 4) |
| **Autenticación** | 🔐 Cognito OAuth2 (creado en FASE 0) |
| **Sin nuevos recursos** | ✅ Lab 6 **no crea recursos AWS**, solo conecta a existentes |

---

## 🎯 Flujo de Datos en Lab 6

```
Usuario → Streamlit (Local) → Cognito (OAuth2) → JWT Token
                                                      ↓
                                          AgentCore Runtime (Lab 4)
                                                      ↓
                              ┌───────────────────────┼────────────────────┐
                              ↓                       ↓                    ↓
                    AgentCore Memory          AgentCore Gateway      Knowledge Base
                       (Lab 2)                    (Lab 3)              (Fase 0)
                              ↓                       ↓                    ↓
                         Preferencias             Lambda Tools         Documentos
                         de usuario             (check_warranty,         técnicos
                                                  web_search)
                              ↓                       ↓                    ↓
                              └───────────────────────┴────────────────────┘
                                                      ↓
                                              Respuesta del agente
                                                      ↓
                                          Streamlit (Mostrar en chat)
```

---

## 💡 Conclusión

El flujo completo demuestra una arquitectura serverless escalable donde:

1. **Fase 0** despliega toda la infraestructura base (una sola vez)
2. **Labs 1-5** construyen el agente progresivamente
3. **Lab 6** simplemente conecta un frontend a recursos existentes

**No hay despliegue de infraestructura en Lab 6**, solo se inicia una aplicación web local que se conecta al Runtime desplegado en Lab 4.

---

**Última actualización:** 2026-01-07
