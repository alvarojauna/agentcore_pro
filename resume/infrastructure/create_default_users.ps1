#!/usr/bin/env pwsh
# Create default users for Customer Support Agent
# Usage: .\create_default_users.ps1

$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "🔐 Creating Default Users" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Check if AWS CLI is configured
try {
    aws sts get-caller-identity *>$null
    if ($LASTEXITCODE -ne 0) {
        throw "AWS CLI not configured"
    }
} catch {
    Write-Host "❌ Error: AWS CLI not configured" -ForegroundColor Red
    Write-Host "   Run: aws configure" -ForegroundColor Gray
    exit 1
}

# Get User Pool ID from SSM
Write-Host "📋 Getting User Pool ID from SSM..." -ForegroundColor Cyan
try {
    $poolId = aws ssm get-parameter `
        --name /app/customersupport/agentcore/pool_id `
        --query Parameter.Value --output text 2>$null

    if ($LASTEXITCODE -ne 0 -or -not $poolId) {
        throw "User Pool ID not found in SSM"
    }
} catch {
    Write-Host "❌ Error: User Pool ID not found in SSM" -ForegroundColor Red
    Write-Host "   Make sure you've deployed the infrastructure first:" -ForegroundColor Gray
    Write-Host "   cd resume\infrastructure" -ForegroundColor White
    Write-Host "   .\deploy.ps1" -ForegroundColor White
    exit 1
}

Write-Host "✅ Found User Pool: $poolId" -ForegroundColor Green
Write-Host ""

# Function to create a user
function New-CognitoUser {
    param(
        [string]$Email,
        [string]$Password,
        [string]$Group
    )

    Write-Host "👤 Creating user: $Email" -ForegroundColor Cyan

    # Create user
    try {
        aws cognito-idp admin-create-user `
            --user-pool-id $poolId `
            --username $Email `
            --user-attributes Name=email,Value=$Email Name=email_verified,Value=true `
            --temporary-password "TempPass123!" `
            --message-action SUPPRESS 2>$null | Out-Null

        if ($LASTEXITCODE -eq 0) {
            Write-Host "   ✅ User created" -ForegroundColor Green
        } else {
            Write-Host "   ⚠️  User already exists, continuing..." -ForegroundColor Yellow
        }
    } catch {
        Write-Host "   ⚠️  User already exists, continuing..." -ForegroundColor Yellow
    }

    # Add to group
    try {
        aws cognito-idp admin-add-user-to-group `
            --user-pool-id $poolId `
            --username $Email `
            --group-name $Group 2>$null | Out-Null

        if ($LASTEXITCODE -eq 0) {
            Write-Host "   ✅ Added to group: $Group" -ForegroundColor Green
        } else {
            Write-Host "   ℹ️  Already in group: $Group" -ForegroundColor Gray
        }
    } catch {
        Write-Host "   ℹ️  Already in group: $Group" -ForegroundColor Gray
    }

    # Set permanent password
    try {
        aws cognito-idp admin-set-user-password `
            --user-pool-id $poolId `
            --username $Email `
            --password $Password `
            --permanent 2>$null | Out-Null

        if ($LASTEXITCODE -eq 0) {
            Write-Host "   ✅ Password set" -ForegroundColor Green
        } else {
            Write-Host "   ℹ️  Password already configured" -ForegroundColor Gray
        }
    } catch {
        Write-Host "   ℹ️  Password already configured" -ForegroundColor Gray
    }

    Write-Host "   🎉 User ready: $Email" -ForegroundColor Green
    Write-Host ""
}

# Create default users
Write-Host "Creating default users..." -ForegroundColor Cyan
Write-Host ""

New-CognitoUser -Email "testuser@example.com" -Password "Test123!" -Group "customer"
New-CognitoUser -Email "admin@example.com" -Password "Admin123!" -Group "admin"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "✅ Default Users Created!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "📝 Login credentials:" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Customer User:" -ForegroundColor Gray
Write-Host "    Email:    testuser@example.com" -ForegroundColor White
Write-Host "    Password: Test123!" -ForegroundColor White
Write-Host "    Group:    customer" -ForegroundColor Gray
Write-Host ""
Write-Host "  Admin User:" -ForegroundColor Gray
Write-Host "    Email:    admin@example.com" -ForegroundColor White
Write-Host "    Password: Admin123!" -ForegroundColor White
Write-Host "    Group:    admin" -ForegroundColor Gray
Write-Host ""
Write-Host "🌐 Login URL:" -ForegroundColor Cyan
try {
    $region = aws configure get region
    $domain = aws ssm get-parameter `
        --name /app/customersupport/agentcore/cognito_domain `
        --query Parameter.Value --output text 2>$null

    if ($domain) {
        $loginUrl = $domain.Replace("https://", "") + "/login"
        Write-Host "   $loginUrl" -ForegroundColor White
    }
} catch {
    Write-Host "   Check SSM Parameter Store for cognito_domain" -ForegroundColor Gray
}
Write-Host ""
Write-Host "💡 To add more users, use:" -ForegroundColor Cyan
Write-Host "   cd ..\scripts" -ForegroundColor White
Write-Host "   python add_user.py add --email newuser@example.com --group customer" -ForegroundColor White
Write-Host ""
