#!/usr/bin/env pwsh
# Script para subir el proyecto a tu repositorio de GitHub
# Uso: .\push_to_github.ps1 -Username "tu-usuario"

param(
    [Parameter(Mandatory=$true)]
    [string]$Username,

    [string]$RepoName = "bedrock-agent-production",

    [string]$CommitMessage = "Initial commit: Customer Support Agent production-ready

- Added resume/ folder with production code
- Infrastructure scripts (validate.ps1, deploy.ps1, cleanup.ps1)
- User management scripts (create_default_users.ps1, add_user.py)
- Complete documentation (README, QUICKSTART, ARCHITECTURE)
- .claude/ configuration with MCP GitHub support
- PowerShell-only scripts (no bash dependencies)"
)

$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "🚀 Push to GitHub" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

$RepoUrl = "https://github.com/$Username/$RepoName.git"

Write-Host "Repository: $RepoUrl" -ForegroundColor Green
Write-Host ""

# Paso 1: Verificar que estamos en el directorio correcto
$CurrentDir = Get-Location
if (-not (Test-Path ".git")) {
    Write-Host "❌ Error: No estás en un repositorio Git" -ForegroundColor Red
    Write-Host "   Navega a la raíz del proyecto primero" -ForegroundColor Gray
    exit 1
}

Write-Host "✅ Directorio Git encontrado" -ForegroundColor Green
Write-Host ""

# Paso 2: Remover origin anterior si existe
Write-Host "📋 Paso 1: Configurando remotes..." -ForegroundColor Cyan
try {
    git remote remove origin 2>$null
    Write-Host "  ✅ Remote anterior removido" -ForegroundColor Gray
} catch {
    Write-Host "  ℹ️  No había remote anterior" -ForegroundColor Gray
}

# Paso 3: Añadir nuevo remote
Write-Host "  Añadiendo nuevo remote: $RepoUrl" -ForegroundColor Gray
git remote add origin $RepoUrl

if ($LASTEXITCODE -eq 0) {
    Write-Host "  ✅ Remote configurado" -ForegroundColor Green
} else {
    Write-Host "  ❌ Error configurando remote" -ForegroundColor Red
    exit 1
}
Write-Host ""

# Paso 4: Verificar remotes
Write-Host "📋 Paso 2: Verificando configuración..." -ForegroundColor Cyan
git remote -v
Write-Host ""

# Paso 5: Stage todos los archivos
Write-Host "📋 Paso 3: Staging archivos..." -ForegroundColor Cyan
git add .

$StagedFiles = git diff --cached --numstat | Measure-Object | Select-Object -ExpandProperty Count
Write-Host "  ✅ $StagedFiles archivos staged" -ForegroundColor Green
Write-Host ""

# Paso 6: Commit
Write-Host "📋 Paso 4: Creando commit..." -ForegroundColor Cyan
git commit -m $CommitMessage

if ($LASTEXITCODE -eq 0) {
    Write-Host "  ✅ Commit creado" -ForegroundColor Green
} else {
    Write-Host "  ℹ️  No hay cambios para commitear o ya existe el commit" -ForegroundColor Yellow
}
Write-Host ""

# Paso 7: Push
Write-Host "📋 Paso 5: Pushing a GitHub..." -ForegroundColor Cyan
Write-Host "  Subiendo a: $RepoUrl" -ForegroundColor Gray

git push -u origin main

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host "✅ PUSH COMPLETADO!" -ForegroundColor Green
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "🌐 Tu repositorio:" -ForegroundColor Cyan
    Write-Host "   https://github.com/$Username/$RepoName" -ForegroundColor White
    Write-Host ""
    Write-Host "📝 Próximos pasos:" -ForegroundColor Cyan
    Write-Host "   1. Ve a tu repo en GitHub" -ForegroundColor Gray
    Write-Host "   2. Verifica que todos los archivos estén ahí" -ForegroundColor Gray
    Write-Host "   3. (Opcional) Añade descripción y topics al repo" -ForegroundColor Gray
    Write-Host ""
} else {
    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host "❌ ERROR EN PUSH" -ForegroundColor Red
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Posibles causas:" -ForegroundColor Yellow
    Write-Host "  1. El repositorio no existe en GitHub" -ForegroundColor Gray
    Write-Host "     Solución: Crea el repo primero en https://github.com/new" -ForegroundColor White
    Write-Host ""
    Write-Host "  2. No tienes permisos de push" -ForegroundColor Gray
    Write-Host "     Solución: Verifica tus credenciales de GitHub" -ForegroundColor White
    Write-Host ""
    Write-Host "  3. El branch main ya existe en remoto" -ForegroundColor Gray
    Write-Host "     Solución: Usa 'git push --force origin main' (¡CUIDADO!)" -ForegroundColor White
    Write-Host ""
    exit 1
}
