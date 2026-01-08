#!/usr/bin/env pwsh
# Pre-flight validation script for Customer Support Agent deployment
# Checks all prerequisites before running deployment
#
# Usage: .\validate.ps1

$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "🔍 Pre-flight Validation Check" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

$FAILED = 0
$WARNINGS = 0

# Function to check command existence
function Test-Command {
    param(
        [string]$Command,
        [string]$Name,
        [string]$VersionCommand
    )

    if (Get-Command $Command -ErrorAction SilentlyContinue) {
        try {
            $version = Invoke-Expression $VersionCommand 2>&1 | Out-String
            Write-Host "✅ ${Name}: $version" -ForegroundColor Green
            return $true
        } catch {
            Write-Host "✅ ${Name}: Installed" -ForegroundColor Green
            return $true
        }
    } else {
        Write-Host "❌ ${Name}: NOT FOUND" -ForegroundColor Red
        $script:FAILED++
        return $false
    }
}

# Function to check AWS credentials
function Test-AWSCredentials {
    Write-Host "🔐 Checking AWS access..." -ForegroundColor Blue
    try {
        $identity = aws sts get-caller-identity 2>&1
        if ($LASTEXITCODE -eq 0) {
            $account = aws sts get-caller-identity --query Account --output text
            $region = aws configure get region
            if (-not $region) { $region = "NOT SET" }
            $user = aws sts get-caller-identity --query Arn --output text

            Write-Host "✅ AWS Credentials: Configured" -ForegroundColor Green
            Write-Host "   Account ID: $account" -ForegroundColor Gray
            Write-Host "   Region: $region" -ForegroundColor Gray
            Write-Host "   User/Role: $user" -ForegroundColor Gray

            if ($region -eq "NOT SET") {
                Write-Host "⚠️  WARNING: Default region not set" -ForegroundColor Yellow
                Write-Host "   Run: aws configure set region us-east-1" -ForegroundColor Gray
                $script:WARNINGS++
            }

            return $true
        } else {
            Write-Host "❌ AWS Credentials: NOT CONFIGURED" -ForegroundColor Red
            Write-Host "   Run: aws configure" -ForegroundColor Gray
            $script:FAILED++
            return $false
        }
    } catch {
        Write-Host "❌ AWS Credentials: NOT CONFIGURED" -ForegroundColor Red
        Write-Host "   Run: aws configure" -ForegroundColor Gray
        $script:FAILED++
        return $false
    }
}

# Function to check Docker is running
function Test-DockerRunning {
    Write-Host "`n🐳 Checking Docker status..." -ForegroundColor Blue
    try {
        docker ps *>$null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✅ Docker: Running" -ForegroundColor Green
            return $true
        } else {
            Write-Host "❌ Docker: NOT RUNNING" -ForegroundColor Red
            Write-Host "   Start Docker Desktop" -ForegroundColor Gray
            $script:FAILED++
            return $false
        }
    } catch {
        Write-Host "❌ Docker: NOT RUNNING" -ForegroundColor Red
        Write-Host "   Start Docker Desktop" -ForegroundColor Gray
        $script:FAILED++
        return $false
    }
}

# Function to check Python version
function Test-PythonVersion {
    if (Get-Command python -ErrorAction SilentlyContinue) {
        $version = python --version 2>&1 | Out-String
        $versionNum = $version -replace "Python ", ""
        $parts = $versionNum.Split(".")
        $major = [int]$parts[0]
        $minor = [int]$parts[1]

        if ($major -ge 3 -and $minor -ge 12) {
            Write-Host "✅ Python: $versionNum (>= 3.12)" -ForegroundColor Green
            return $true
        } else {
            Write-Host "⚠️  Python: $versionNum (< 3.12 recommended)" -ForegroundColor Yellow
            $script:WARNINGS++
            return $true
        }
    } else {
        Write-Host "❌ Python: NOT FOUND" -ForegroundColor Red
        $script:FAILED++
        return $false
    }
}

# Function to check required files
function Test-RequiredFiles {
    Write-Host "`n📁 Checking required files..." -ForegroundColor Blue

    $files = @{
        "cognito.yaml" = "Cognito CloudFormation template"
        "infrastructure.yaml" = "Infrastructure CloudFormation template"
        "create_default_users.ps1" = "User creation script"
        "..\agent_code\runtime.py" = "Runtime entrypoint"
        "..\agent_code\tools.py" = "Agent tools"
        "..\agent_code\memory_hooks.py" = "Memory hooks"
        "..\agent_code\utils.py" = "Utility functions"
        "..\agent_code\deploy_runtime.py" = "Runtime deployment script"
        "..\agent_code\Dockerfile" = "Docker image definition"
        "..\agent_code\requirements.txt" = "Python dependencies"
        "..\frontend\app.py" = "Frontend application"
        "..\frontend\chat.py" = "Chat logic"
        "..\scripts\add_user.py" = "User management script"
    }

    $missing = 0
    foreach ($file in $files.Keys) {
        if (Test-Path $file) {
            Write-Host "  ✅ $($files[$file])" -ForegroundColor Green
        } else {
            Write-Host "  ❌ $($files[$file]) (missing: $file)" -ForegroundColor Red
            $missing++
        }
    }

    if ($missing -gt 0) {
        Write-Host "❌ Missing $missing required file(s)" -ForegroundColor Red
        $script:FAILED++
        return $false
    } else {
        Write-Host "✅ All required files present" -ForegroundColor Green
        return $true
    }
}

# Function to check AWS service availability
function Test-AWSServices {
    Write-Host "`n📊 Checking AWS service availability..." -ForegroundColor Blue

    $region = aws configure get region
    if (-not $region) { $region = "us-east-1" }

    # Check Bedrock
    try {
        aws bedrock list-foundation-models --region $region *>$null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  ✅ Bedrock: Available in $region" -ForegroundColor Green
        } else {
            Write-Host "  ⚠️  Bedrock: May not be available in $region" -ForegroundColor Yellow
            $script:WARNINGS++
        }
    } catch {
        Write-Host "  ⚠️  Bedrock: May not be available in $region" -ForegroundColor Yellow
        $script:WARNINGS++
    }

    # Check AgentCore
    try {
        aws bedrock-agentcore-control list-agent-runtimes --region $region *>$null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  ✅ AgentCore: Available in $region" -ForegroundColor Green
        } else {
            Write-Host "  ⚠️  AgentCore: May not be available in $region" -ForegroundColor Yellow
            $script:WARNINGS++
        }
    } catch {
        Write-Host "  ⚠️  AgentCore: May not be available in $region" -ForegroundColor Yellow
        $script:WARNINGS++
    }
}

# Function to check disk space
function Test-DiskSpace {
    $drive = (Get-Location).Drive
    $freeSpace = (Get-PSDrive $drive.Name).Free / 1GB
    Write-Host "✅ Disk Space: $([math]::Round($freeSpace, 2)) GB available" -ForegroundColor Green
}

# Run all checks
Write-Host "🔧 Checking system tools..." -ForegroundColor Blue
Test-Command "aws" "AWS CLI" "aws --version"
Test-Command "docker" "Docker" "docker --version"
Test-PythonVersion
Test-Command "git" "Git" "git --version"
Write-Host ""

Test-AWSCredentials
Write-Host ""

Test-DockerRunning
Write-Host ""

Test-RequiredFiles

Test-AWSServices

Write-Host "`n💾 Checking disk space..." -ForegroundColor Blue
Test-DiskSpace

# Summary
Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
if ($FAILED -eq 0) {
    Write-Host "✅ Pre-flight Check: PASSED" -ForegroundColor Green

    if ($WARNINGS -gt 0) {
        Write-Host "⚠️  Warnings: $WARNINGS (review above)" -ForegroundColor Yellow
    }

    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "You're ready to deploy!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "  1. Deploy infrastructure:" -ForegroundColor Gray
    Write-Host "     .\deploy.ps1" -ForegroundColor White
    Write-Host ""
    Write-Host "  2. Create default users:" -ForegroundColor Gray
    Write-Host "     .\create_default_users.ps1" -ForegroundColor White
    Write-Host ""
    Write-Host "  3. Deploy runtime:" -ForegroundColor Gray
    Write-Host "     cd ..\agent_code" -ForegroundColor White
    Write-Host "     python deploy_runtime.py" -ForegroundColor White
    Write-Host ""
    Write-Host "  4. Start frontend:" -ForegroundColor Gray
    Write-Host "     cd ..\frontend" -ForegroundColor White
    Write-Host "     streamlit run app.py" -ForegroundColor White
    Write-Host ""
    exit 0
} else {
    Write-Host "❌ Pre-flight Check: FAILED" -ForegroundColor Red
    Write-Host "   Errors: $FAILED" -ForegroundColor Red
    if ($WARNINGS -gt 0) {
        Write-Host "   Warnings: $WARNINGS" -ForegroundColor Yellow
    }
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Please fix the errors above before deploying." -ForegroundColor Red
    Write-Host ""
    exit 1
}
