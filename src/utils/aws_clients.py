"""
AWS service client initialization.

Centralized boto3 client creation with consistent
configuration across all service modules.
"""

import boto3
import os
from functools import lru_cache


@lru_cache(maxsize=1)
def get_dynamodb_resource():
    """Get a cached DynamoDB resource instance."""
    return boto3.resource("dynamodb", region_name=_get_region())


@lru_cache(maxsize=1)
def get_dynamodb_client():
    """Get a cached DynamoDB client instance."""
    return boto3.client("dynamodb", region_name=_get_region())


@lru_cache(maxsize=1)
def get_s3_client():
    """Get a cached S3 client instance."""
    return boto3.client("s3", region_name=_get_region())


@lru_cache(maxsize=1)
def get_rekognition_client():
    """Get a cached Rekognition client instance."""
    return boto3.client("rekognition", region_name=_get_region())


@lru_cache(maxsize=1)
def get_iot_client():
    """Get a cached IoT Data client instance."""
    return boto3.client("iot-data", region_name=_get_region())


def _get_region() -> str:
    """Get the AWS region from environment or default to ap-south-1."""
    return os.environ.get("AWS_REGION", "ap-south-1")
