# 📁 Guía de la Carpeta `.claude`

Esta carpeta contiene configuraciones y extensiones para Claude Code que mejoran la productividad del proyecto.

---

## 📂 Subcarpetas Disponibles

### 1. **`agents/`** - Agentes Personalizados

Define agentes especializados para tareas específicas del proyecto.

**¿Qué es un agente?**
Un agente es una configuración de Claude con instrucciones específicas, contexto del proyecto y herramientas permitidas.

**Estructura de un agente:**
```markdown
# Nombre del Agente

Descripción breve del propósito del agente.

## Responsabilidades
- Tarea 1
- Tarea 2
- Tarea 3

## Herramientas Disponibles
- Read/Write files
- Execute commands
- Access to APIs

## Contexto del Proyecto
Información específica del proyecto que el agente necesita conocer.

## Ejemplos de Uso
- Caso 1: ...
- Caso 2: ...
```

**Ejemplo de uso:**
```bash
# En Claude Code
@agents/infrastructure-expert "Deploy to production"
```

**Casos de uso comunes:**
- `infrastructure-expert.md` - Especialista en AWS/CloudFormation
- `frontend-developer.md` - Experto en UI/UX y Streamlit
- `security-auditor.md` - Revisor de seguridad
- `python-architect.md` - Diseño de arquitectura Python

---

### 2. **`hooks/`** - Scripts de Automatización

Scripts que se ejecutan automáticamente en eventos específicos del ciclo de desarrollo.

**Hooks disponibles:**

| Archivo | Cuándo se ejecuta | Uso típico |
|---------|-------------------|------------|
| `pre-commit` | Antes de cada commit | Tests, linting, formateo |
| `post-commit` | Después de commit | Notificaciones, logging |
| `pre-push` | Antes de push a remote | Tests E2E, build |
| `post-push` | Después de push | Deploy automático |
| `pre-deploy` | Antes de deployment | Validaciones, backups |
| `post-deploy` | Después de deployment | Smoke tests, notificaciones |
| `on-error` | Cuando ocurre un error | Rollback, alertas |
| `on-file-change` | Al modificar archivos | Auto-format, linting |

**Ejemplo:** `hooks/pre-commit`
```bash
#!/bin/bash
# Valida que el código esté listo para commit

echo "🔍 Running pre-commit checks..."

# 1. Run linting
echo "  Linting Python files..."
flake8 . || exit 1

# 2. Run tests
echo "  Running tests..."
pytest tests/ || exit 1

# 3. Check for secrets
echo "  Checking for secrets..."
detect-secrets scan || exit 1

echo "✅ All checks passed!"
```

**Nota:** Los hooks deben tener permisos de ejecución:
```bash
chmod +x .claude/hooks/pre-commit
```

---

### 3. **`skills/`** - Comandos Slash Personalizados

Define comandos `/custom` para tareas frecuentes en el proyecto.

**¿Qué es un skill?**
Un skill es un comando personalizado que Claude puede ejecutar cuando escribes `/nombre-comando`.

**Estructura de un skill:**
```markdown
# /nombre-comando - Descripción breve

Descripción detallada de lo que hace el comando.

## Parámetros
- `param1` (required): Descripción
- `param2` (optional): Descripción

## Pasos de Ejecución
1. Paso 1
2. Paso 2
3. Paso 3

## Uso
/nombre-comando [param1] [param2]

## Ejemplos
/nombre-comando dev
/nombre-comando prod --force
```

**Ejemplos útiles:**
- `/deploy [env]` - Deploy completo a un entorno
- `/test [module]` - Ejecutar tests específicos
- `/cleanup` - Limpiar recursos AWS
- `/validate` - Validar configuración
- `/rollback [version]` - Rollback a versión anterior

---

### 4. **`prompts/`** - Prompts Reutilizables

Guarda prompts comunes que uses frecuentemente en el proyecto.

**¿Qué es un prompt?**
Un prompt reutilizable es una plantilla de instrucciones que puedes invocar rápidamente.

**Estructura recomendada:**
```markdown
# Nombre del Prompt

Instrucciones detalladas para Claude sobre qué hacer.

## Contexto
Información de contexto necesaria.

## Checklist
- [ ] Item 1
- [ ] Item 2
- [ ] Item 3

## Output Esperado
Descripción del resultado esperado.

## Ejemplos
Ejemplos de input/output.
```

**Ejemplos útiles:**
- `review-pr.md` - Template para revisar Pull Requests
- `add-feature.md` - Guía para añadir nuevas features
- `troubleshoot.md` - Proceso de debugging
- `security-review.md` - Checklist de seguridad
- `refactor.md` - Guía de refactoring

**Uso:**
```bash
# En Claude Code
@prompts/review-pr
[paste código del PR]
```

---

### 5. **`mcp-servers/`** - Model Context Protocol

Configura servidores MCP para extender las capacidades de Claude con integraciones externas.

**¿Qué es MCP?**
Model Context Protocol permite que Claude se conecte a servicios externos (APIs, bases de datos, herramientas).

**Archivo:** `mcp-servers/config.json`
```json
{
  "mcpServers": {
    "aws": {
      "command": "npx",
      "args": ["-y", "@aws/mcp-server-aws"],
      "env": {
        "AWS_PROFILE": "default",
        "AWS_REGION": "us-east-1"
      }
    },
    "github": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"],
      "env": {
        "GITHUB_TOKEN": "${GITHUB_TOKEN}"
      }
    },
    "database": {
      "command": "python",
      "args": ["-m", "mcp_server_postgresql"],
      "env": {
        "DATABASE_URL": "${DATABASE_URL}"
      }
    }
  }
}
```

**MCP Servers comunes:**
- **AWS** - Interactuar con servicios AWS
- **GitHub** - Gestión de repos y PRs
- **Database** - Queries a bases de datos
- **Slack** - Notificaciones y alertas
- **Custom** - Tu propio servidor MCP

**Beneficios:**
- Claude puede leer/escribir en AWS directamente
- Puede crear/revisar PRs en GitHub
- Puede ejecutar queries en tu DB
- Extiende las capacidades sin código adicional

---

### 6. **`templates/`** - Plantillas de Código

Plantillas para generar archivos de código rápidamente con estructura consistente.

**¿Qué es un template?**
Una plantilla con placeholders que Claude rellena al crear nuevos archivos.

**Ejemplo:** `templates/tool.py`
```python
"""
Tool: {{tool_name}}
Description: {{description}}
Author: {{author}}
Date: {{date}}
"""
from typing import Dict, Any

def {{tool_name}}(
    {{parameters}}
) -> Dict[str, Any]:
    """
    {{description}}

    Args:
        {{args_description}}

    Returns:
        Dict with result data

    Raises:
        {{exceptions}}
    """
    try:
        # Implementation
        {{implementation}}

        return {
            "status": "success",
            "data": result
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }
```

**Variables disponibles:**
- `{{tool_name}}` - Nombre del archivo/función
- `{{description}}` - Descripción proporcionada
- `{{author}}` - Usuario actual
- `{{date}}` - Fecha actual
- `{{project}}` - Nombre del proyecto
- Cualquier variable custom que definas

**Templates útiles:**
- `lambda-function.py` - AWS Lambda boilerplate
- `tool.py` - Agent tool template
- `hook.py` - Memory hook template
- `api-endpoint.ts` - REST API endpoint
- `test.py` - Unit test template
- `cfn-resource.yaml` - CloudFormation resource

---

### 7. **`settings.json`** - Configuración del Proyecto

Configuración global de Claude Code para este proyecto.

**Estructura:**
```json
{
  "project": {
    "name": "Customer Support Agent",
    "type": "aws-agentcore",
    "language": "python",
    "version": "1.0.0"
  },

  "defaults": {
    "model": "claude-sonnet-4.5",
    "max_tokens": 8096,
    "temperature": 0.7
  },

  "features": {
    "auto_commit": false,
    "run_tests": true,
    "lint_on_save": true,
    "format_on_save": true
  },

  "paths": {
    "infrastructure": "resume/infrastructure",
    "agent_code": "resume/agent_code",
    "frontend": "resume/frontend",
    "tests": "tests/"
  },

  "commands": {
    "test": "pytest tests/",
    "lint": "flake8 .",
    "format": "black .",
    "deploy": "cd resume/infrastructure && .\\deploy.ps1",
    "cleanup": "cd resume/infrastructure && .\\cleanup.ps1"
  },

  "ignore": [
    "**/__pycache__",
    "**/node_modules",
    "**/.venv",
    "**/dist",
    "**/*.pyc",
    ".aws-sam/"
  ],

  "context": {
    "include": [
      "resume/**/*.py",
      "resume/**/*.yaml",
      "README.md"
    ],
    "max_files": 50
  }
}
```

**Secciones principales:**

- **`project`** - Metadatos del proyecto
- **`defaults`** - Configuración por defecto de Claude
- **`features`** - Features habilitadas/deshabilitadas
- **`paths`** - Rutas importantes del proyecto
- **`commands`** - Comandos comunes mapeados
- **`ignore`** - Archivos/carpetas a ignorar
- **`context`** - Qué incluir en el contexto de Claude

---

## 🎯 Estructura Recomendada para Este Proyecto

```
.claude/
├── README.md                      # Este archivo
│
├── agents/
│   ├── infrastructure-expert.md   # Especialista AWS
│   ├── python-architect.md        # Arquitectura Python
│   └── security-auditor.md        # Seguridad
│
├── hooks/
│   ├── pre-commit                 # Lint + tests
│   └── pre-deploy                 # Validate AWS
│
├── skills/
│   ├── deploy-all.md              # Deploy completo
│   ├── cleanup.md                 # Limpiar recursos
│   └── validate.md                # Validar setup
│
├── prompts/
│   ├── review-pr.md               # Review PRs
│   ├── troubleshoot.md            # Debugging
│   └── add-tool.md                # Añadir tool
│
├── templates/
│   ├── tool.py                    # Agent tool
│   ├── hook.py                    # Memory hook
│   └── lambda.py                  # Lambda function
│
├── mcp-servers/
│   └── config.json                # AWS + GitHub
│
└── settings.json                  # Config proyecto
```

---

## 📚 Recursos Adicionales

### Documentación Oficial
- **Claude Code Docs**: [https://docs.anthropic.com/claude-code](https://docs.anthropic.com/claude-code)
- **MCP Protocol**: [https://modelcontextprotocol.io](https://modelcontextprotocol.io)
- **Agent SDK**: [https://github.com/anthropics/anthropic-sdk-python](https://github.com/anthropics/anthropic-sdk-python)

### Comandos Útiles
```bash
# Ver ayuda de Claude Code
npx claude-code-templates@latest --help

# Listar agentes disponibles
npx claude-code-templates@latest --list-agents

# Ver templates disponibles
npx claude-code-templates@latest --list-templates

# Crear nuevo agente
npx claude-code-templates@latest --create-agent my-agent
```

### Tips de Uso
1. **Mantén los agentes específicos** - Un agente por responsabilidad
2. **Hooks deben ser rápidos** - No bloquees el workflow
3. **Skills para tareas repetitivas** - Automatiza lo que haces seguido
4. **Prompts bien documentados** - Incluye ejemplos
5. **Templates consistentes** - Usa el mismo formato en todo el proyecto

---

## 🚀 Primeros Pasos

1. **Crea tu primer agente:**
   ```bash
   # Crea .claude/agents/infrastructure-expert.md
   # Define sus responsabilidades y contexto
   ```

2. **Añade un hook útil:**
   ```bash
   # Crea .claude/hooks/pre-commit
   # Añade validaciones automáticas
   chmod +x .claude/hooks/pre-commit
   ```

3. **Define settings del proyecto:**
   ```bash
   # Crea .claude/settings.json
   # Configura paths y comandos
   ```

4. **Prueba tu configuración:**
   ```bash
   # En Claude Code:
   @agents/infrastructure-expert "Help me deploy"
   ```

---

## ❓ FAQ

**P: ¿Necesito crear todas las subcarpetas?**
R: No, solo crea las que necesites. Empieza con `agents/` y `settings.json`.

**P: ¿Los hooks se ejecutan automáticamente?**
R: Sí, si están en la carpeta correcta y tienen permisos de ejecución.

**P: ¿Puedo usar variables en los templates?**
R: Sí, usa `{{variable}}` y Claude las reemplazará.

**P: ¿Los agentes pueden acceder a archivos?**
R: Sí, especifica qué herramientas tiene disponibles en el agente.

**P: ¿Cómo debug un hook que falla?**
R: Añade `set -x` al inicio del script para ver cada comando.

---

## 💡 Próximos Pasos

Después de familiarizarte con la estructura:

1. Revisa el proyecto Customer Support Agent
2. Identifica tareas repetitivas
3. Crea agentes/skills/hooks para automatizarlas
4. Comparte tu configuración con el equipo

**¡Feliz coding con Claude Code!** 🎉
