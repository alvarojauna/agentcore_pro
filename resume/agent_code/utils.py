"""
Utility functions - Production Version
Consolidates lab_helpers/utils.py with only production-needed functions
"""
import boto3
from boto3.session import Session


def get_ssm_parameter(name: str, with_decryption: bool = True) -> str:
    """
    Get parameter from AWS Systems Manager Parameter Store

    Args:
        name: Parameter name (e.g., "/app/customersupport/agentcore/memory_id")
        with_decryption: Decrypt SecureString parameters

    Returns:
        str: Parameter value

    Example:
        memory_id = get_ssm_parameter("/app/customersupport/agentcore/memory_id")
    """
    ssm = boto3.client("ssm")
    response = ssm.get_parameter(Name=name, WithDecryption=with_decryption)
    return response["Parameter"]["Value"]


def put_ssm_parameter(
    name: str,
    value: str,
    parameter_type: str = "String",
    with_encryption: bool = False,
) -> None:
    """
    Store parameter in AWS Systems Manager Parameter Store

    Args:
        name: Parameter name
        value: Parameter value
        parameter_type: Type (String or SecureString)
        with_encryption: Use SecureString encryption

    Example:
        put_ssm_parameter("/app/customersupport/gateway_id", "gw-123")
    """
    ssm = boto3.client("ssm")

    put_params = {
        "Name": name,
        "Value": value,
        "Type": parameter_type,
        "Overwrite": True,
    }

    if with_encryption:
        put_params["Type"] = "SecureString"

    ssm.put_parameter(**put_params)


def get_aws_region() -> str:
    """Get current AWS region from session"""
    session = Session()
    return session.region_name


def get_aws_account_id() -> str:
    """Get AWS account ID"""
    sts = boto3.client("sts")
    return sts.get_caller_identity()["Account"]
