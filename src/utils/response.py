"""
Standardized API response builder.

Creates consistent JSON responses for API Gateway
with proper status codes, headers, and body format.
"""

import json
from typing import Any


def success(body: dict[str, Any], status_code: int = 200) -> dict:
    """Return a successful API response."""
    return _build_response(status_code, body)


def created(body: dict[str, Any]) -> dict:
    """Return a 201 Created response."""
    return _build_response(201, body)


def bad_request(message: str) -> dict:
    """Return a 400 Bad Request response."""
    return _build_response(400, {"error": "Bad Request", "message": message})


def not_found(message: str = "Resource not found") -> dict:
    """Return a 404 Not Found response."""
    return _build_response(404, {"error": "Not Found", "message": message})


def conflict(message: str) -> dict:
    """Return a 409 Conflict response."""
    return _build_response(409, {"error": "Conflict", "message": message})


def internal_error(message: str = "Internal server error") -> dict:
    """Return a 500 Internal Server Error response."""
    return _build_response(500, {"error": "Internal Server Error", "message": message})


def _build_response(status_code: int, body: dict[str, Any]) -> dict:
    """Build a properly formatted API Gateway response."""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
        },
        "body": json.dumps(body, default=str),
    }
