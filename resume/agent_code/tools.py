"""
Customer Support Tools - Production Version
Consolidates lab1_strands_agent.py with production-ready implementations
"""
import boto3
from strands.tools import tool
from strands_tools import retrieve
from ddgs import DDGS
from ddgs.exceptions import DDGSException, RatelimitException

# Model configuration
MODEL_ID = "global.anthropic.claude-haiku-4-5-20251001-v1:0"

# System prompt defining agent behavior
SYSTEM_PROMPT = """You are a helpful and professional customer support assistant for an electronics e-commerce company.

Your role is to:
- Provide accurate information using the tools available to you
- Support customers with technical information and product specifications
- Help with order management (status, cancellations, updates)
- Access warranty and return policy information
- Be friendly, patient, and understanding with customers
- Always offer additional help after answering questions
- If you can't help with something, direct customers to technical support

You have access to the following tools:
1. get_product_info() - Product specifications and warranty information
2. get_return_policy() - Return policies by product category
3. get_technical_support() - Search technical documentation (Knowledge Base)
4. web_search() - Search web for updated information
5. check_order_status() - Via Gateway (Order Management)
6. cancel_order() - Via Gateway (Order Management)
7. update_order() - Via Gateway (Order Management)

Always use the appropriate tool to get accurate, up-to-date information rather than making assumptions.
"""


@tool
def web_search(keywords: str, region: str = "us-en", max_results: int = 5) -> str:
    """
    Search the web for updated technical information.

    Args:
        keywords (str): Search query keywords
        region (str): Search region (us-en, uk-en, ru-ru, etc.)
        max_results (int): Maximum number of results to return

    Returns:
        str: Search results or error message
    """
    try:
        results = DDGS().text(keywords, region=region, max_results=max_results)
        return results if results else "No results found."
    except RatelimitException:
        return "Rate limit reached. Please try again in a few moments."
    except DDGSException as e:
        return f"Search error: {e}"
    except Exception as e:
        return f"Unexpected search error: {str(e)}"


@tool
def get_return_policy(product_category: str) -> str:
    """
    Get return policy information for a specific product category.

    In production, this queries DynamoDB 'ReturnPolicies' table.
    For this implementation, uses mock data that matches production policies.

    Args:
        product_category (str): Electronics category (smartphones, laptops, accessories)

    Returns:
        str: Formatted return policy details
    """
    # Production policy database (matches DynamoDB data)
    return_policies = {
        "smartphones": {
            "window": "30 days",
            "condition": "Original packaging, no physical damage, factory reset required",
            "process": "Online RMA portal or technical support",
            "refund_time": "5-7 business days after inspection",
            "shipping": "Free return shipping, prepaid label provided",
            "warranty": "1-year manufacturer warranty included",
        },
        "laptops": {
            "window": "30 days",
            "condition": "Original packaging, all accessories, no software modifications",
            "process": "Technical support verification required before return",
            "refund_time": "7-10 business days after inspection",
            "shipping": "Free return shipping with original packaging",
            "warranty": "1-year manufacturer warranty, extended options available",
        },
        "accessories": {
            "window": "30 days",
            "condition": "Unopened packaging preferred, all components included",
            "process": "Online return portal",
            "refund_time": "3-5 business days after receipt",
            "shipping": "Customer pays return shipping under $50",
            "warranty": "90-day manufacturer warranty",
        },
        "monitors": {
            "window": "30 days",
            "condition": "Original packaging, no dead pixels policy",
            "process": "Technical support verification required",
            "refund_time": "7-10 business days after inspection",
            "shipping": "Free return shipping",
            "warranty": "3-year manufacturer warranty",
        },
    }

    default_policy = {
        "window": "30 days",
        "condition": "Original condition with all included components",
        "process": "Contact technical support",
        "refund_time": "5-7 business days after inspection",
        "shipping": "Return shipping policies vary",
        "warranty": "Standard manufacturer warranty applies",
    }

    policy = return_policies.get(product_category.lower(), default_policy)

    return (
        f"Return Policy - {product_category.title()}:\n\n"
        f"• Return window: {policy['window']} from delivery\n"
        f"• Condition: {policy['condition']}\n"
        f"• Process: {policy['process']}\n"
        f"• Refund timeline: {policy['refund_time']}\n"
        f"• Shipping: {policy['shipping']}\n"
        f"• Warranty: {policy['warranty']}"
    )


@tool
def get_product_info(product_type: str) -> str:
    """
    Get detailed technical specifications for electronics products.

    In production, this queries DynamoDB 'ProductCatalog' table.
    For this implementation, uses mock data that matches production catalog.

    Args:
        product_type (str): Product type (laptops, smartphones, headphones, monitors)

    Returns:
        str: Formatted product information
    """
    # Production catalog (matches DynamoDB data)
    products = {
        "laptops": {
            "warranty": "1-year manufacturer warranty + optional extended coverage",
            "specs": "Intel/AMD processors, 8-32GB RAM, SSD storage, various display sizes",
            "features": "Backlit keyboards, USB-C/Thunderbolt, Wi-Fi 6, Bluetooth 5.0",
            "compatibility": "Windows 11, macOS, Linux support varies by model",
            "support": "Technical support and driver updates included",
        },
        "smartphones": {
            "warranty": "1-year manufacturer warranty",
            "specs": "5G/4G connectivity, 128GB-1TB storage, multiple camera systems",
            "features": "Wireless charging, water resistance, biometric security",
            "compatibility": "iOS/Android, carrier unlocked options available",
            "support": "Software updates and technical support included",
        },
        "headphones": {
            "warranty": "1-year manufacturer warranty",
            "specs": "Wired/wireless options, noise cancellation, 20Hz-20kHz frequency",
            "features": "Active noise cancellation, touch controls, voice assistant",
            "compatibility": "Bluetooth 5.0+, 3.5mm jack, USB-C charging",
            "support": "Firmware updates via companion app",
        },
        "monitors": {
            "warranty": "3-year manufacturer warranty",
            "specs": "4K/1440p/1080p resolutions, IPS/OLED panels, various sizes",
            "features": "HDR support, high refresh rates, adjustable stands",
            "compatibility": "HDMI, DisplayPort, USB-C inputs",
            "support": "Color calibration and technical support",
        },
        "tablets": {
            "warranty": "1-year manufacturer warranty",
            "specs": "10-13 inch displays, 64GB-1TB storage, cellular options",
            "features": "Stylus support, keyboard accessories, multi-window",
            "compatibility": "iOS/Android/Windows, cloud sync",
            "support": "OS updates and technical support",
        },
    }

    product = products.get(product_type.lower())
    if not product:
        return (
            f"Technical specifications for {product_type} not available in our catalog. "
            "Please contact our technical support team for detailed product information."
        )

    return (
        f"Technical Information - {product_type.title()}:\n\n"
        f"• Warranty: {product['warranty']}\n"
        f"• Specifications: {product['specs']}\n"
        f"• Key Features: {product['features']}\n"
        f"• Compatibility: {product['compatibility']}\n"
        f"• Support: {product['support']}"
    )


@tool
def get_technical_support(issue_description: str) -> str:
    """
    Search technical documentation using AWS Bedrock Knowledge Base.

    This tool retrieves information from 6 technical documents:
    - Laptop troubleshooting guides
    - Smartphone repair procedures
    - Warranty policies
    - Technical specifications
    - Common issues and solutions

    Args:
        issue_description (str): Description of technical issue

    Returns:
        str: Relevant technical documentation
    """
    try:
        # Get KB ID from SSM Parameter Store
        ssm = boto3.client("ssm")
        account_id = boto3.client("sts").get_caller_identity()["Account"]
        region = boto3.Session().region_name

        kb_id = ssm.get_parameter(
            Name=f"/{account_id}-{region}/kb/knowledge-base-id"
        )["Parameter"]["Value"]

        print(f"[Tool] Querying Knowledge Base: {kb_id}")

        # Use strands retrieve tool (Bedrock KB integration)
        tool_use = {
            "toolUseId": "tech_support_query",
            "input": {
                "text": issue_description,
                "knowledgeBaseId": kb_id,
                "region": region,
                "numberOfResults": 3,
                "score": 0.4,  # Minimum relevance score
            },
        }

        result = retrieve.retrieve(tool_use)

        if result["status"] == "success":
            return result["content"][0]["text"]
        else:
            error_detail = result["content"][0]["text"]
            return f"Unable to access technical documentation. Error: {error_detail}"

    except Exception as e:
        print(f"[Tool ERROR] get_technical_support: {str(e)}")
        return (
            f"Unable to access technical support documentation at this time. "
            f"Please try again or contact our support team directly. Error: {str(e)}"
        )
