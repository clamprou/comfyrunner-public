"""Shared authorization for server-to-server api-server endpoints."""

from fastapi import Request

from app.config import settings


def is_internal_request_authorized(request: Request) -> bool:
    """
    Allow requests from localhost (local dev) or with a matching internal service token.
    """
    client_host = request.client.host if request.client else None
    if client_host in ("127.0.0.1", "localhost", "::1"):
        return True
    expected_token = settings.internal_service_token
    provided_token = request.headers.get("X-Internal-Service-Token")
    return bool(expected_token and provided_token and provided_token == expected_token)
