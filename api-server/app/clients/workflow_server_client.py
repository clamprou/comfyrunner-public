"""Workflow server HTTP client.

Wraps all httpx calls to the workflow server to keep repositories side-effect free.
"""

from __future__ import annotations


def deactivate_all_workflows(user_id: str, *, workflow_server_url: str = "http://127.0.0.1:8000"):
    """Call workflow server to deactivate all workflows for a user."""
    import httpx

    with httpx.Client(timeout=5.0) as client:
        return client.post(
            f"{workflow_server_url}/workflows/deactivate-all",
            headers={"X-User-Id": user_id},
        )

