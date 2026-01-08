"""
Customer Support Agent - Production Runtime
Consolidates lab1 (agent), lab2 (memory), lab3 (gateway), lab4 (runtime)
"""
import boto3
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from mcp.client.streamable_http import streamablehttp_client
from strands import Agent
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient

# Import production modules
from tools import (
    MODEL_ID,
    SYSTEM_PROMPT,
    get_product_info,
    get_return_policy,
    get_technical_support,
    web_search,
)
from memory_hooks import CustomerSupportMemoryHooks
from utils import get_ssm_parameter

# AWS clients
REGION = boto3.session.Session().region_name
memory_client = boto3.client("bedrock-agentcore-memory", region_name=REGION)

# Initialize model
model = BedrockModel(model_id=MODEL_ID)

# Initialize AgentCore Runtime App
app = BedrockAgentCoreApp()


@app.entrypoint
async def invoke(payload, context=None):
    """
    Production entrypoint for Customer Support Agent

    Flow:
    1. Extract user input and JWT token from request
    2. Retrieve Memory ID and Gateway ID from SSM
    3. Initialize memory hooks (retrieves context + saves interactions)
    4. Connect to Gateway to get enterprise tools (Order Management, etc.)
    5. Combine local tools + gateway tools
    6. Create agent with memory hooks
    7. Invoke agent and return response

    Args:
        payload: {"prompt": str, "actor_id": str (optional)}
        context: Runtime context with request_headers

    Returns:
        str: Agent response text
    """
    user_input = payload.get("prompt", "")
    actor_id = payload.get("actor_id", "default-customer")

    # Access request headers (JWT token for Gateway auth)
    request_headers = context.request_headers or {}
    auth_header = request_headers.get("Authorization", "")

    if not auth_header:
        return "Error: Missing authentication token. Please login first."

    print(f"[Runtime] Processing request for actor: {actor_id}")

    try:
        # Get Memory ID from SSM (created during infrastructure deployment)
        memory_id = get_ssm_parameter("/app/customersupport/agentcore/memory_id")
        print(f"[Runtime] Using Memory ID: {memory_id}")

        # Initialize memory hooks for persistent context
        # This will:
        # - Retrieve previous interactions (SEMANTIC strategy)
        # - Retrieve user preferences (USER_PREFERENCE strategy)
        # - Save new interactions after agent responds
        memory_hooks = CustomerSupportMemoryHooks(
            memory_id=memory_id,
            memory_client=memory_client,
            actor_id=actor_id,
            session_id=payload.get("session_id", "default-session"),
        )

        # Get Gateway ID from SSM
        gateway_id = get_ssm_parameter("/app/customersupport/agentcore/gateway_id")

        # Get Gateway URL from control plane
        gateway_client = boto3.client("bedrock-agentcore-control", region_name=REGION)
        gateway_response = gateway_client.get_gateway(gatewayIdentifier=gateway_id)
        gateway_url = gateway_response["gatewayUrl"]

        print(f"[Runtime] Connecting to Gateway: {gateway_url}")

        # Connect to Gateway to get enterprise tools
        # Gateway provides:
        # - check_order_status (Lambda target)
        # - cancel_order (Lambda target)
        # - update_order (Lambda target)
        # - Future: S3 operations, external APIs, etc.
        mcp_client = MCPClient(
            lambda: streamablehttp_client(
                url=gateway_url,
                headers={"Authorization": auth_header}
            )
        )

        with mcp_client:
            # List all tools from Gateway
            gateway_tools = mcp_client.list_tools_sync()
            print(f"[Runtime] Gateway tools available: {len(gateway_tools)}")

            # Combine local tools + gateway tools
            all_tools = [
                # Local tools (KB + mock data)
                get_product_info,
                get_return_policy,
                get_technical_support,
                web_search,
            ] + gateway_tools  # Gateway tools (Order Management Lambda)

            # Create agent with all capabilities
            agent = Agent(
                model=model,
                tools=all_tools,
                system_prompt=SYSTEM_PROMPT,
                hooks=[memory_hooks],  # Persistent memory
            )

            # Invoke agent
            # Internally executes:
            # 1. MessageAddedEvent → memory_hooks.retrieve_customer_context()
            # 2. Agent processes with model + tools + memory context
            # 3. AfterInvocationEvent → memory_hooks.save_support_interaction()
            print(f"[Runtime] Invoking agent with {len(all_tools)} tools")
            response = agent(user_input)

            # Extract text response
            result = response.message["content"][0]["text"]
            print(f"[Runtime] Response generated: {len(result)} chars")

            return result

    except Exception as e:
        error_msg = f"Runtime error: {str(e)}"
        print(f"[Runtime ERROR] {error_msg}")
        return f"I apologize, but I encountered an error processing your request. Please try again or contact technical support. Error: {error_msg}"


if __name__ == "__main__":
    # Start Runtime server
    # This will listen on port 8080 for AgentCore Runtime invocations
    app.run()
