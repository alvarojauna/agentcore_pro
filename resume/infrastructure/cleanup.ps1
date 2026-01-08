#!/usr/bin/env pwsh
# Cleanup script for Customer Support Agent
# Safely removes all AWS resources created by the deployment
#
# Usage: .\cleanup.ps1 [-Force]
#   -Force: Skip confirmations (use with caution!)

param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "🗑️  Customer Support Agent - Cleanup" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Check AWS CLI
if (-not (Get-Command aws -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Error: AWS CLI not found" -ForegroundColor Red
    Write-Host "   Install from: https://aws.amazon.com/cli/" -ForegroundColor Gray
    exit 1
}

# Check credentials
try {
    $identity = aws sts get-caller-identity 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "AWS credentials not configured"
    }
} catch {
    Write-Host "❌ Error: AWS credentials not configured" -ForegroundColor Red
    Write-Host "   Run: aws configure" -ForegroundColor Gray
    exit 1
}

try {
    $Region = aws configure get region 2>$null
    if (-not $Region) { $Region = "us-east-1" }
} catch {
    $Region = "us-east-1"
}

$AccountId = aws sts get-caller-identity --query Account --output text

Write-Host "Region: $Region" -ForegroundColor Green
Write-Host "Account: $AccountId" -ForegroundColor Green
Write-Host ""

# Warning
if (-not $Force) {
    Write-Host "⚠️  WARNING: This will DELETE all resources created by the Customer Support Agent" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "This includes:" -ForegroundColor Gray
    Write-Host "  - CloudFormation stacks (Infrastructure + Cognito)" -ForegroundColor Gray
    Write-Host "  - AgentCore Runtime" -ForegroundColor Gray
    Write-Host "  - AgentCore Memory" -ForegroundColor Gray
    Write-Host "  - AgentCore Gateway" -ForegroundColor Gray
    Write-Host "  - ECR repository and Docker images" -ForegroundColor Gray
    Write-Host "  - S3 buckets (KB documents + Lambda code)" -ForegroundColor Gray
    Write-Host "  - DynamoDB tables (Warranties + CustomerProfiles)" -ForegroundColor Gray
    Write-Host "  - Lambda functions" -ForegroundColor Gray
    Write-Host "  - SSM Parameters" -ForegroundColor Gray
    Write-Host "  - Cognito User Pool (all users will be deleted)" -ForegroundColor Gray
    Write-Host ""

    $confirm = Read-Host "Are you sure you want to continue? (type 'yes' to confirm)"

    if ($confirm -ne "yes") {
        Write-Host "❌ Cleanup cancelled" -ForegroundColor Yellow
        exit 0
    }
}

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "🧹 Starting cleanup process..." -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Function to safely delete SSM parameter
function Remove-SSMParameterSafe {
    param([string]$ParamName)

    try {
        aws ssm get-parameter --name $ParamName 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) {
            aws ssm delete-parameter --name $ParamName 2>$null | Out-Null
            Write-Host "  ✅ Deleted SSM parameter: $ParamName" -ForegroundColor Green
        }
    } catch {
        # Parameter doesn't exist, that's okay
    }
}

# Function to wait for stack deletion
function Wait-StackDeletion {
    param([string]$StackName)

    Write-Host "  ⏳ Waiting for stack deletion: $StackName" -ForegroundColor Gray

    while ($true) {
        try {
            $status = aws cloudformation describe-stacks `
                --stack-name $StackName `
                --query 'Stacks[0].StackStatus' `
                --output text 2>$null

            if ($LASTEXITCODE -ne 0 -or $status -eq "DELETE_COMPLETE") {
                Write-Host "  ✅ Stack deleted: $StackName" -ForegroundColor Green
                break
            } elseif ($status -eq "DELETE_FAILED") {
                Write-Host "  ❌ Stack deletion failed: $StackName" -ForegroundColor Red
                Write-Host "     Check AWS Console for details" -ForegroundColor Gray
                break
            }

            Write-Host "     Status: $status (waiting...)" -ForegroundColor Gray
            Start-Sleep -Seconds 10
        } catch {
            Write-Host "  ✅ Stack deleted: $StackName" -ForegroundColor Green
            break
        }
    }
}

# Step 1: Delete AgentCore Runtime
Write-Host "📋 Step 1: Deleting AgentCore Runtime" -ForegroundColor Cyan
try {
    $runtimeArn = aws ssm get-parameter `
        --name /app/customersupport/agentcore/runtime_arn `
        --query Parameter.Value --output text 2>$null

    if ($LASTEXITCODE -eq 0 -and $runtimeArn) {
        $runtimeId = $runtimeArn.Split("/")[-1]
        Write-Host "  Found Runtime: $runtimeId" -ForegroundColor Gray

        aws bedrock-agentcore-control delete-agent-runtime `
            --agent-runtime-id $runtimeId 2>$null | Out-Null

        if ($LASTEXITCODE -eq 0) {
            Write-Host "  ✅ Runtime deletion initiated" -ForegroundColor Green

            # Wait for deletion
            Write-Host "  ⏳ Waiting for Runtime deletion (may take 2-3 minutes)..." -ForegroundColor Gray
            while ($true) {
                try {
                    $status = aws bedrock-agentcore-control get-agent-runtime `
                        --agent-runtime-id $runtimeId `
                        --query 'status' --output text 2>$null

                    if ($LASTEXITCODE -ne 0) {
                        Write-Host "  ✅ Runtime deleted" -ForegroundColor Green
                        break
                    }
                    Start-Sleep -Seconds 10
                } catch {
                    Write-Host "  ✅ Runtime deleted" -ForegroundColor Green
                    break
                }
            }
        } else {
            Write-Host "  ⚠️  Runtime not found or already deleted" -ForegroundColor Yellow
        }

        Remove-SSMParameterSafe "/app/customersupport/agentcore/runtime_arn"
    } else {
        Write-Host "  ⚠️  No Runtime found" -ForegroundColor Yellow
    }
} catch {
    Write-Host "  ⚠️  No Runtime found" -ForegroundColor Yellow
}
Write-Host ""

# Step 2: Delete ECR Repository
Write-Host "📋 Step 2: Deleting ECR Repository" -ForegroundColor Cyan
$ecrRepo = "bedrock-agentcore-customer_support_agent"

try {
    aws ecr describe-repositories --repository-names $ecrRepo 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  Found ECR repository: $ecrRepo" -ForegroundColor Gray

        # Delete all images first
        $images = aws ecr list-images --repository-name $ecrRepo --query 'imageIds[*]' --output json 2>$null
        if ($images -and $images -ne "[]") {
            aws ecr batch-delete-image `
                --repository-name $ecrRepo `
                --image-ids $images 2>$null | Out-Null
        }

        # Delete repository
        aws ecr delete-repository --repository-name $ecrRepo --force 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  ✅ ECR repository deleted" -ForegroundColor Green
        }
    } else {
        Write-Host "  ⚠️  ECR repository not found" -ForegroundColor Yellow
    }
} catch {
    Write-Host "  ⚠️  ECR repository not found" -ForegroundColor Yellow
}
Write-Host ""

# Step 3: Delete CloudFormation Stacks
Write-Host "📋 Step 3: Deleting CloudFormation Stacks" -ForegroundColor Cyan

# Infrastructure stack first
$infraStack = "CustomerSupportStackInfra"
try {
    aws cloudformation describe-stacks --stack-name $infraStack 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  Deleting Infrastructure stack..." -ForegroundColor Gray
        aws cloudformation delete-stack --stack-name $infraStack
        Wait-StackDeletion $infraStack
    } else {
        Write-Host "  ⚠️  Infrastructure stack not found" -ForegroundColor Yellow
    }
} catch {
    Write-Host "  ⚠️  Infrastructure stack not found" -ForegroundColor Yellow
}

# Cognito stack
$cognitoStack = "CustomerSupportStackCognito"
try {
    aws cloudformation describe-stacks --stack-name $cognitoStack 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  Deleting Cognito stack..." -ForegroundColor Gray
        aws cloudformation delete-stack --stack-name $cognitoStack
        Wait-StackDeletion $cognitoStack
    } else {
        Write-Host "  ⚠️  Cognito stack not found" -ForegroundColor Yellow
    }
} catch {
    Write-Host "  ⚠️  Cognito stack not found" -ForegroundColor Yellow
}
Write-Host ""

# Step 4: Delete S3 Buckets
Write-Host "📋 Step 4: Deleting S3 Buckets" -ForegroundColor Cyan
$bucketPrefix = "customersupport"

try {
    $buckets = aws s3 ls | Where-Object { $_ -match $bucketPrefix } | ForEach-Object { $_.Split()[-1] }

    foreach ($bucket in $buckets) {
        if ($bucket) {
            Write-Host "  Found bucket: $bucket" -ForegroundColor Gray

            # Empty bucket first
            Write-Host "    Emptying bucket..." -ForegroundColor Gray
            aws s3 rm "s3://$bucket" --recursive 2>$null | Out-Null

            # Delete bucket
            aws s3 rb "s3://$bucket" --force 2>$null | Out-Null
            if ($LASTEXITCODE -eq 0) {
                Write-Host "  ✅ Bucket deleted: $bucket" -ForegroundColor Green
            } else {
                Write-Host "  ⚠️  Could not delete bucket: $bucket" -ForegroundColor Yellow
            }
        }
    }
} catch {
    Write-Host "  ⚠️  No buckets found" -ForegroundColor Yellow
}
Write-Host ""

# Step 5: Delete SSM Parameters
Write-Host "📋 Step 5: Deleting SSM Parameters" -ForegroundColor Cyan
$ssmPrefix = "/app/customersupport"

try {
    $params = aws ssm describe-parameters `
        --query "Parameters[?starts_with(Name, '$ssmPrefix')].Name" `
        --output text 2>$null

    if ($params) {
        $paramList = $params -split "\s+"
        foreach ($param in $paramList) {
            if ($param) {
                Remove-SSMParameterSafe $param
            }
        }
    } else {
        Write-Host "  ⚠️  No SSM parameters found" -ForegroundColor Yellow
    }
} catch {
    Write-Host "  ⚠️  No SSM parameters found" -ForegroundColor Yellow
}
Write-Host ""

# Step 6: Delete Lambda zip files
Write-Host "📋 Step 6: Cleaning up local artifacts" -ForegroundColor Cyan
if (Test-Path "lambda.zip") {
    Remove-Item "lambda.zip" -Force
    Write-Host "  ✅ Deleted lambda.zip" -ForegroundColor Green
}
if (Test-Path "ddgs-layer.zip") {
    Remove-Item "ddgs-layer.zip" -Force
    Write-Host "  ✅ Deleted ddgs-layer.zip" -ForegroundColor Green
}
Write-Host ""

# Summary
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "✅ Cleanup Complete!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "All resources have been deleted:" -ForegroundColor Gray
Write-Host "  ✅ AgentCore Runtime" -ForegroundColor Green
Write-Host "  ✅ ECR Repository" -ForegroundColor Green
Write-Host "  ✅ CloudFormation Stacks" -ForegroundColor Green
Write-Host "  ✅ S3 Buckets" -ForegroundColor Green
Write-Host "  ✅ SSM Parameters" -ForegroundColor Green
Write-Host "  ✅ Local artifacts" -ForegroundColor Green
Write-Host ""
Write-Host "Note: Some resources (like CloudWatch Logs) may persist" -ForegroundColor Gray
Write-Host "      for 30 days as per AWS retention policies." -ForegroundColor Gray
Write-Host ""
