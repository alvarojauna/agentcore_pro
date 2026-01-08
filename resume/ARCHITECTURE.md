# Arquitectura de Producción - Customer Support Agent

## 🏗️ Vista General

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          USER (Browser)                                  │
│                     http://localhost:8501                                │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 │ OAuth2 Login
                                 ▼
                    ┌────────────────────────┐
                    │   Cognito User Pool    │
                    │  ─────────────────────  │
                    │  • Authorization Code   │
                    │  • Client Credentials   │
                    │  • Groups (admin/user)  │
                    └────────────┬────────────┘
                                 │
                                 │ JWT Token
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      STREAMLIT FRONTEND                                  │
│                         (frontend/)                                      │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │  app.py - Main UI                                                 │  │
│  │  chat.py - Runtime Invocation                                     │  │
│  │  • Session Management (session_id)                                │  │
│  │  • Context Window (10 turns)                                      │  │
│  │  • Streaming Display                                              │  │
│  └──────────────────────────────────────────────────────────────────┘  │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 │ HTTP + JWT
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                     AGENTCORE RUNTIME                                    │
│                     (Docker on ECR)                                      │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │  runtime.py - Entrypoint                                          │  │
│  │  ┌────────────────────────────────────────────────────────────┐  │  │
│  │  │  1. Extract payload (prompt, actor_id, session_id)         │  │  │
│  │  │  2. Initialize Memory Hooks                                 │  │  │
│  │  │  3. Connect to Gateway (get tools)                          │  │  │
│  │  │  4. Create Agent (model + tools + hooks)                    │  │  │
│  │  │  5. Invoke Agent                                            │  │  │
│  │  │  6. Return response                                         │  │  │
│  │  └────────────────────────────────────────────────────────────┘  │  │
│  └──────────────────────────────────────────────────────────────────┘  │
└─────┬──────────────────┬──────────────────┬────────────────────────────┘
      │                  │                  │
      │                  │                  │
      ▼                  ▼                  ▼
┌──────────┐   ┌──────────────────┐   ┌─────────────────┐
│ Bedrock  │   │ AgentCore Memory │   │ AgentCore       │
│ Claude   │   │                  │   │ Gateway         │
│ Haiku 4.5│   │ • STM (DynamoDB) │   │                 │
└──────────┘   │ • LTM (S3 Vector)│   │ ┌─────────────┐ │
               │ • SEMANTIC       │   │ │  Order Mgmt │ │
               │ • USER_PREF      │   │ │  Lambda     │ │
               └──────────────────┘   │ └─────────────┘ │
                                      └─────────────────┘
```

## 🔄 Flujo de Ejecución Completo

### 1️⃣ Usuario hace Login (T=0s)

```
User                 Cognito              Frontend
  │                    │                    │
  │──── Visit app ────▶│                    │
  │◀─── Redirect ──────│                    │
  │                    │                    │
  │─── Login form ────▶│                    │
  │◀─ Auth code ───────│                    │
  │                    │                    │
  │────────────────────┼─── Auth code ────▶│
  │                    │◀── Token req ──────│
  │                    │─── JWT token ─────▶│
  │◀───────────────────┴─── App ready ──────│
```

### 2️⃣ Usuario envía mensaje (T=0.1s)

```python
# Frontend (app.py)
prompt = "My laptop won't turn on"
payload = {
    "prompt": prompt,
    "actor_id": "customer_001",  # De Cognito JWT
    "session_id": "uuid-123"     # De session_state
}

# Invoca Runtime con JWT token
response = invoke_endpoint_streaming(
    agent_arn=runtime_arn,
    payload=payload,
    bearer_token=jwt_token  # Del login de Cognito
)
```

### 3️⃣ Runtime recibe request (T=0.2s)

```python
# Runtime (runtime.py)
@app.entrypoint
async def invoke(payload, context):
    user_input = payload["prompt"]        # "My laptop won't turn on"
    actor_id = payload["actor_id"]        # "customer_001"
    auth_header = context.request_headers["Authorization"]  # JWT

    # Continúa con hooks + agent...
```

### 4️⃣ Memory Hook: Retrieve Context (T=0.3s)

```python
# Memory Hooks (memory_hooks.py)
def retrieve_customer_context(self, event):
    # Busca en 2 namespaces
    for namespace in ["semantic", "preferences"]:
        memories = self.client.retrieve_memories(
            memory_id=memory_id,
            namespace=f"support/customer/{actor_id}/{namespace}",
            query=user_input,  # "My laptop won't turn on"
            top_k=3
        )

    # Resultado:
    # [SEMANTIC] Customer previously had ThinkPad X1 power issues
    # [SEMANTIC] Last issue resolved by replacing charger
    # [USER_PREFERENCE] Prefers detailed technical explanations

    # Inyecta en prompt:
    event.agent.messages[-1]["content"][0]["text"] = f"""
    Customer Context:
    {memories}

    {user_input}
    """
```

### 5️⃣ Agent procesa con herramientas (T=0.4s - T=2.5s)

```python
# Runtime continúa...
agent = Agent(
    model=model,
    tools=[
        # LOCAL TOOLS
        get_product_info,
        get_return_policy,
        get_technical_support,  # → Knowledge Base
        web_search,

        # GATEWAY TOOLS (via MCP)
        check_order_status,     # → Lambda
        cancel_order,           # → Lambda
        update_order            # → Lambda
    ],
    hooks=[memory_hooks]
)

# Agent ejecuta (con contexto inyectado):
response = agent(user_input_with_context)

# Internamente el agent:
# 1. Analiza el prompt con contexto
# 2. Decide qué tools usar:
#    - get_technical_support("laptop won't turn on")
#    - Busca en Knowledge Base → Encuentra "laptop_troubleshooting.pdf"
# 3. Genera respuesta usando info del KB + contexto del usuario
```

### 6️⃣ Memory Hook: Save Interaction (T=2.6s)

```python
# Memory Hooks (memory_hooks.py)
def save_support_interaction(self, event):
    user_query = "My laptop won't turn on"
    agent_response = "Based on your ThinkPad X1 history, let me check..."

    # Guarda en AgentCore Memory
    self.client.create_event(
        memory_id=memory_id,
        actor_id=actor_id,
        session_id=session_id,
        messages=[
            (user_query, "USER"),
            (agent_response, "ASSISTANT")
        ]
    )

    # Asíncronamente (background):
    # - STM guarda en DynamoDB
    # - Vectoriza y guarda en S3
    # - LTM procesa y extrae:
    #   → [FACT] "Customer owns ThinkPad X1"
    #   → [PREFERENCE] "Needs technical details"
```

### 7️⃣ Frontend muestra respuesta (T=2.7s)

```python
# Frontend (app.py)
for chunk in response_stream:
    accumulated_response += chunk
    message_placeholder.markdown(f"🤖 {accumulated_response}")

# Final:
message_placeholder.markdown(f"""
🤖 {final_response}
⏱️ Response time: 2.5 seconds
""")
```

## 📊 Componentes y Responsabilidades

### Infrastructure Layer (CloudFormation)

| Componente | Recursos | Propósito |
|------------|----------|-----------|
| **Cognito Stack** | 20 recursos | Autenticación + autorización |
| **Infrastructure Stack** | 18 recursos | DynamoDB, KB, Lambda, Memory, Gateway |
| **Total** | **38 recursos** | Infraestructura completa |

### Runtime Layer (Docker)

| Módulo | LOC | Responsabilidad |
|--------|-----|-----------------|
| **runtime.py** | ~150 | Entrypoint, orquestación |
| **tools.py** | ~200 | Herramientas locales |
| **memory_hooks.py** | ~250 | Memoria persistente |
| **utils.py** | ~70 | Utilidades AWS |
| **Total** | **~670 LOC** | Agente completo |

### Frontend Layer (Streamlit)

| Módulo | LOC | Responsabilidad |
|--------|-----|-----------------|
| **app.py** | ~275 | UI principal, auth |
| **chat.py** | ~150 | Invocación Runtime |
| **chat_utils.py** | ~50 | Formateo, links |
| **Total** | **~475 LOC** | Interfaz completa |

## 🔐 Security Flow

```
┌──────────────────────────────────────────────────────────────────┐
│                      SECURITY LAYERS                             │
└──────────────────────────────────────────────────────────────────┘

1️⃣ USER AUTHENTICATION (Cognito)
   ├─ OAuth2 Authorization Code Flow
   ├─ JWT Token (exp: 60 min)
   ├─ Groups (admin/customer)
   └─ MFA (opcional)

2️⃣ RUNTIME AUTHORIZATION (IAM)
   ├─ Execution Role con least privilege
   ├─ Resource-based policies
   ├─ Service control policies
   └─ X-Ray tracing habilitado

3️⃣ GATEWAY AUTHORIZATION (FGAC)
   ├─ JWT validation
   ├─ Scope checking (read/write)
   ├─ User group enforcement
   └─ Per-tool authorization

4️⃣ DATA ISOLATION (Multi-tenancy)
   ├─ Actor ID en cada request
   ├─ Namespace isolation: support/customer/{actorId}/*
   ├─ Session isolation
   └─ DynamoDB attribute-level access control

5️⃣ ENCRYPTION
   ├─ At rest: DynamoDB + S3 (AES-256)
   ├─ In transit: HTTPS/TLS 1.3
   └─ Secrets: AWS Secrets Manager
```

## 📈 Scaling Considerations

### Horizontal Scaling

```yaml
Runtime:
  Auto-scaling: ✅ Habilitado automáticamente
  Min instances: 1
  Max instances: 10
  Scale metric: CPU > 70% OR Requests > 1000/min

Gateway:
  Auto-scaling: ✅ Managed by AWS
  Concurrent requests: 10,000+

Memory:
  Auto-scaling: ✅ Managed by AWS
  Storage: Unlimited
  Query throughput: 10,000+ RPS
```

### Performance Optimization

| Componente | Optimización | Impacto |
|------------|-------------|---------|
| **Context Window** | Limitar a 10 turnos | -40% latencia |
| **Memory Retrieval** | top_k=3 | -60% query time |
| **Tool Selection** | Solo tools necesarias | -30% inference cost |
| **Streaming** | Server-sent events | Percepción de velocidad |

## 💰 Cost Estimation (us-east-1)

### Monthly Costs (1000 usuarios activos, 100 requests/día c/u)

```
Total Requests/Month: 1000 users × 100 req/day × 30 days = 3M requests

┌─────────────────────────────────────────────────────────────┐
│ COMPONENT           │ USAGE             │ COST/MONTH      │
├─────────────────────────────────────────────────────────────┤
│ Bedrock Claude Haiku│ 3M requests       │ ~$150           │
│ AgentCore Runtime   │ 3M invocations    │ ~$300           │
│ AgentCore Memory    │ 3M events         │ ~$90            │
│ AgentCore Gateway   │ 3M tool calls     │ ~$45            │
│ DynamoDB            │ 1M writes/reads   │ ~$30            │
│ S3                  │ 100 GB storage    │ ~$2.30          │
│ Cognito             │ 1000 MAU          │ Free (< 50K)    │
│ Lambda              │ 1M invocations    │ ~$0.20          │
│ CloudWatch          │ Logs + metrics    │ ~$10            │
├─────────────────────────────────────────────────────────────┤
│ TOTAL               │                   │ ~$627/month     │
└─────────────────────────────────────────────────────────────┘

Per-user cost: $0.63/month
Per-request cost: $0.000209
```

### Cost Optimization Tips

1. **Use Haiku instead of Sonnet**: -70% cost
2. **Cache frequent queries**: -30% Memory reads
3. **Implement request throttling**: Avoid abuse
4. **Use DynamoDB on-demand**: Pay only for actual usage
5. **Enable S3 Intelligent Tiering**: -30% storage cost

## 🔍 Monitoring Dashboard

### CloudWatch Metrics to Track

```yaml
Runtime Metrics:
  - Invocations (count)
  - Duration (ms, p50/p95/p99)
  - Errors (count, rate)
  - Cold starts (count)
  - Memory utilization (%)

Memory Metrics:
  - Events created (count)
  - Retrieval latency (ms)
  - Storage size (GB)
  - LTM processing time (ms)

Gateway Metrics:
  - Tool invocations (count)
  - Tool errors (count)
  - Authorization failures (count)

Model Metrics:
  - Input tokens (count)
  - Output tokens (count)
  - Model latency (ms)
  - Cost per request ($)
```

## 🚨 Disaster Recovery

### Backup Strategy

```yaml
DynamoDB:
  - Point-in-time recovery: Enabled
  - Backup retention: 35 days
  - Cross-region replication: Optional

S3:
  - Versioning: Enabled
  - Lifecycle policies: 90 days
  - Cross-region replication: Optional

Cognito:
  - User export: Daily backup
  - CloudFormation template: Version controlled
```

### Recovery Procedures

```bash
# 1. Restore DynamoDB table
aws dynamodb restore-table-to-point-in-time \
  --source-table-name WarrantyTable \
  --target-table-name WarrantyTable-restored \
  --restore-date-time 2024-01-01T00:00:00Z

# 2. Restore S3 objects
aws s3 sync s3://backup-bucket s3://primary-bucket

# 3. Re-deploy Runtime
cd agent_code
python deploy_runtime.py

# 4. Verify health
aws bedrock-agentcore-control get-agent-runtime --agent-runtime-id <id>
```

## 📞 Support

- **Architecture Questions**: Ver este documento
- **Code Issues**: Ver README.md en cada carpeta
- **AWS Issues**: Verificar CloudWatch Logs
- **Performance Issues**: Ver métricas en CloudWatch Dashboard
