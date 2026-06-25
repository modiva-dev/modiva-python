"""The ``connections`` resource — manage connected accounts."""

from __future__ import annotations

from typing import Iterator, List, Optional
from urllib.parse import quote

from .._http import HttpClient, auto_paginate
from ..types import Connection, DeleteResult


class Connections:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self) -> List[Connection]:
        """List connected accounts."""
        return self._http.request("GET", "/connections")

    def list_all(self) -> Iterator[Connection]:
        """Iterate every connection across all pages."""
        return auto_paginate(self._http, "/connections")

    def get(self, connection_id: str) -> Connection:
        """Get a single connection by id."""
        return self._http.request("GET", f"/connections/{quote(connection_id)}")

    def delete(self, connection_id: str) -> DeleteResult:
        """Disconnect an account."""
        return self._http.request("DELETE", f"/connections/{quote(connection_id)}")

    def create_url(
        self, integration_slug: str, redirect_uri: Optional[str] = None
    ) -> dict:
        """Generate a hosted OAuth connect URL for one of your users.

        Returns a dict shaped ``{"url": ...}``. Sends an ``Idempotency-Key``.
        """
        body: dict = {"integrationSlug": integration_slug}
        if redirect_uri is not None:
            body["redirectUri"] = redirect_uri
        return self._http.request(
            "POST", "/connect/url", body=body, idempotency_key=True
        )
