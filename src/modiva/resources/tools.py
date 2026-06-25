"""The ``tools`` resource — generic access to the full per-integration tool surface."""

from __future__ import annotations

from typing import Any, List, Optional
from urllib.parse import quote

from .._http import HttpClient
from ..types import Tool, ToolResult


class Tools:
    """Call any of the 100+ tools across connected integrations without hand-typing each."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self) -> List[Tool]:
        """List every tool available to your connected integrations."""
        return self._http.request("GET", "/tools")

    def execute(
        self,
        integration: str,
        tool: str,
        *,
        connection_id: Optional[str] = None,
        params: Optional[dict[str, Any]] = None,
    ) -> ToolResult:
        """Execute a tool against a connected integration. Idempotent."""
        body: dict[str, Any] = {}
        if connection_id is not None:
            body["connectionId"] = connection_id
        if params is not None:
            body["params"] = params
        return self._http.request(
            "POST",
            f"/tools/{quote(integration)}/{quote(tool)}",
            body=body,
            idempotency_key=True,
        )
