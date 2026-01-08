"""
Deploy Customer Support Agent Runtime to AWS AgentCore
Automates the complete deployment process
"""
import subprocess
import time
import boto3
from utils import get_ssm_parameter, put_ssm_parameter, get_aws_region, get_aws_account_id

# Configuration
RUNTIME_NAME = "customer_support_agent"
REGION = get_aws_region()
ACCOUNT_ID = get_aws_account_id()
ECR_REPOSITORY = f"bedrock-agentcore-{RUNTIME_NAME}"


def create_ecr_repository():
    """Create ECR repository if it doesn't exist"""
    ecr = boto3.client("ecr", region_name=REGION)

    try:
        response = ecr.describe_repositories(repositoryNames=[ECR_REPOSITORY])
        repo_uri = response["repositories"][0]["repositoryUri"]
        print(f"✅ ECR repository already exists: {repo_uri}")
        return repo_uri
    except ecr.exceptions.RepositoryNotFoundException:
        print(f"Creating ECR repository: {ECR_REPOSITORY}")
        response = ecr.create_repository(
            repositoryName=ECR_REPOSITORY,
            imageScanningConfiguration={"scanOnPush": True},
            encryptionConfiguration={"encryptionType": "AES256"},
        )
        repo_uri = response["repository"]["repositoryUri"]
        print(f"✅ Created ECR repository: {repo_uri}")
        return repo_uri


def build_and_push_docker_image(repo_uri):
    """Build Docker image and push to ECR"""
    print("\n📦 Building Docker image...")

    # Build image
    build_cmd = f"docker build -t {RUNTIME_NAME}:latest ."
    print(f"Running: {build_cmd}")
    subprocess.run(build_cmd, shell=True, check=True)
    print("✅ Docker image built successfully")

    # Get ECR login token
    print("\n🔐 Logging into ECR...")
    login_cmd = f"aws ecr get-login-password --region {REGION} | docker login --username AWS --password-stdin {ACCOUNT_ID}.dkr.ecr.{REGION}.amazonaws.com"
    subprocess.run(login_cmd, shell=True, check=True)
    print("✅ Logged into ECR")

    # Tag image
    print("\n🏷️  Tagging image...")
    tag_cmd = f"docker tag {RUNTIME_NAME}:latest {repo_uri}:latest"
    subprocess.run(tag_cmd, shell=True, check=True)
    print(f"✅ Tagged image: {repo_uri}:latest")

    # Push image
    print("\n⬆️  Pushing image to ECR...")
    push_cmd = f"docker push {repo_uri}:latest"
    subprocess.run(push_cmd, shell=True, check=True)
    print("✅ Image pushed successfully")

    return f"{repo_uri}:latest"


def get_or_create_execution_role():
    """Get or create IAM execution role for Runtime"""
    try:
        role_arn = get_ssm_parameter("/app/customersupport/agentcore/runtime_execution_role_arn")
        print(f"✅ Using existing execution role: {role_arn}")
        return role_arn
    except Exception:
        print("⚠️  Execution role not found in SSM")
        print("Please run the infrastructure deployment first (prerequisite scripts)")
        raise


def create_or_update_runtime(image_uri, execution_role_arn):
    """Create or update AgentCore Runtime"""
    agentcore = boto3.client("bedrock-agentcore-control", region_name=REGION)

    runtime_config = {
        "name": RUNTIME_NAME,
        "description": "Customer Support Agent with Memory + Gateway",
        "imageUri": image_uri,
        "executionRoleArn": execution_role_arn,
        "containerResourceRequirements": {
            "cpu": "2 vCPU",
            "memory": "4 GB",
        },
        "timeouts": {
            "idleTimeoutSeconds": 300,  # 5 minutes
        },
    }

    try:
        # Check if runtime already exists
        runtime_arn = get_ssm_parameter("/app/customersupport/agentcore/runtime_arn")
        runtime_id = runtime_arn.split("/")[-1]

        print(f"\n🔄 Updating existing runtime: {runtime_id}")
        response = agentcore.update_agent_runtime(
            agentRuntimeId=runtime_id,
            imageUri=image_uri,
            description=runtime_config["description"],
        )

        print(f"✅ Runtime updated: {response['agentRuntimeArn']}")
        return response["agentRuntimeArn"]

    except Exception:
        print("\n🆕 Creating new runtime...")
        response = agentcore.create_agent_runtime(**runtime_config)

        runtime_arn = response["agentRuntimeArn"]
        print(f"✅ Runtime created: {runtime_arn}")

        # Store ARN in SSM
        put_ssm_parameter("/app/customersupport/agentcore/runtime_arn", runtime_arn)

        # Wait for runtime to be ready
        print("\n⏳ Waiting for runtime to be ready (this may take 2-3 minutes)...")
        runtime_id = runtime_arn.split("/")[-1]

        while True:
            status_response = agentcore.get_agent_runtime(agentRuntimeId=runtime_id)
            status = status_response["status"]
            print(f"   Status: {status}")

            if status == "ACTIVE":
                print("✅ Runtime is now active!")
                break
            elif status in ["FAILED", "DELETING", "DELETED"]:
                raise Exception(f"Runtime deployment failed with status: {status}")

            time.sleep(15)

        return runtime_arn


def create_runtime_endpoint(runtime_arn):
    """Create endpoint for Runtime"""
    agentcore = boto3.client("bedrock-agentcore-control", region_name=REGION)

    try:
        # Check if endpoint already exists
        endpoint_arn = get_ssm_parameter("/app/customersupport/agentcore/endpoint_arn")
        print(f"✅ Endpoint already exists: {endpoint_arn}")
        return endpoint_arn

    except Exception:
        print("\n🔌 Creating runtime endpoint...")

        endpoint_config = {
            "endpointName": f"{RUNTIME_NAME}_endpoint",
            "agentRuntimeArn": runtime_arn,
            "qualifier": "DEFAULT",
            "instanceType": "ml.g4dn.xlarge",  # GPU instance for faster inference
            "instanceCount": 1,
        }

        response = agentcore.create_runtime_endpoint(**endpoint_config)
        endpoint_arn = response["endpointArn"]

        print(f"✅ Endpoint created: {endpoint_arn}")

        # Store in SSM
        put_ssm_parameter("/app/customersupport/agentcore/endpoint_arn", endpoint_arn)

        return endpoint_arn


def main():
    """Main deployment function"""
    print("=" * 80)
    print("🚀 Customer Support Agent Runtime Deployment")
    print("=" * 80)

    try:
        # Step 1: Create ECR repository
        print("\n📋 Step 1: ECR Repository")
        repo_uri = create_ecr_repository()

        # Step 2: Build and push Docker image
        print("\n📋 Step 2: Docker Image")
        image_uri = build_and_push_docker_image(repo_uri)

        # Step 3: Get execution role
        print("\n📋 Step 3: IAM Execution Role")
        execution_role_arn = get_or_create_execution_role()

        # Step 4: Create or update runtime
        print("\n📋 Step 4: AgentCore Runtime")
        runtime_arn = create_or_update_runtime(image_uri, execution_role_arn)

        # Step 5: Create endpoint (optional for production)
        # print("\n📋 Step 5: Runtime Endpoint")
        # endpoint_arn = create_runtime_endpoint(runtime_arn)

        print("\n" + "=" * 80)
        print("✅ DEPLOYMENT COMPLETE!")
        print("=" * 80)
        print(f"\n📦 Image URI: {image_uri}")
        print(f"🚀 Runtime ARN: {runtime_arn}")
        # print(f"🔌 Endpoint ARN: {endpoint_arn}")

        print("\n🧪 Test your runtime:")
        print(f"""
import boto3
import json

client = boto3.client('bedrock-agentcore-runtime', region_name='{REGION}')

response = client.invoke_runtime(
    runtimeArn='{runtime_arn}',
    payload=json.dumps({{'prompt': 'Hello, I need help with my laptop'}}),
    sessionId='test-session',
    authenticationData={{'bearerToken': 'YOUR_JWT_TOKEN'}}
)

print(json.loads(response['body'].read()))
        """)

    except Exception as e:
        print(f"\n❌ Deployment failed: {str(e)}")
        raise


if __name__ == "__main__":
    main()
