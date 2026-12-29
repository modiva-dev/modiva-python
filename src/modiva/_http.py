"""Internal HTTP transport: auth, retries, idempotency and envelope unwrapping."""

from __future__ import annotations

import os
import random
import time
import uuid
from typing import Any, Optional, Union

import httpx

from .exceptions import ConnectionError, error_from_response

DEFAULT_BASE_URL = "https://modiva.ai/api/sdk"
API_PREFIX = "/api/v1"
DEFAULT_TIMEOUT = 30.0
DEFAULT_MAX_RETRIES = 2
_MAX_BACKOFF = 8.0

# Query values get coerced to strings; ``None`` entries are dropped.
QueryValue = Union[str, int, float, bool, None]


class HttpClient:
    """Thin wrapper over :class:`httpx.Client` implementing the Modiva contract."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
    ) -> None:
        key = api_key or os.environ.get("MODIVA_API_KEY")
        if not key:
            raise ValueError(
                "Missing Modiva API key. Pass api_key= or set the MODIVA_API_KEY env var."
            )
        self._api_key = key

        base = base_url or os.environ.get("MODIVA_BASE_URL") or DEFAULT_BASE_URL
        self._base_url = base.rstrip("/") + API_PREFIX
        self.timeout = DEFAULT_TIMEOUT if timeout is None else timeout
        self.max_retries = DEFAULT_MAX_RETRIES if max_retries is None else max_retries

        self._client = httpx.Client(
            base_url=self._base_url,
            timeout=self.timeout,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Accept": "application/json",
                "User-Agent": "modiva-python/0.1.0",
            },
        )

    # -- public API --------------------------------------------------------

    def request(
        self,
        method: str,
        path: str,
        *,
        query: Optional[dict[str, QueryValue]] = None,
        body: Any = None,
        idempotency_key: Union[str, bool, None] = None,
    ) -> Any:
        """Make a request and return the unwrapped ``data`` field of the envelope."""
        envelope = self.request_envelope(
            method, path, query=query, body=body, idempotency_key=idempotency_key
        )
        return envelope.get("data")

    def request_envelope(
        self,
        method: str,
        path: str,
        *,
        query: Optional[dict[str, QueryValue]] = None,
        body: Any = None,
        idempotency_key: Union[str, bool, None] = None,
    ) -> dict[str, Any]:
        """Make a request and return the full ``{data, meta?}`` envelope."""
        params = {k: _stringify(v) for k, v in (query or {}).items() if v is not None}

        headers: dict[str, str] = {}
        if idempotency_key:
            headers["Idempotency-Key"] = (
                str(uuid.uuid4()) if idempotency_key is True else str(idempotency_key)
            )

        # GET/DELETE are always retry-safe; POST only when an idempotency key was sent.
        retryable = method in ("GET", "DELETE") or (
            method == "POST" and bool(idempotency_key)
        )

        attempt = 0
        while True:
            try:
                response = self._client.request(
                    method,
                    path,
                    params=params or None,
                    json=body if body is not None else None,
                    headers=headers or None,
                )
            except httpx.HTTPError as exc:
                if retryable and attempt < self.max_retries:
                    attempt += 1
                    time.sleep(_backoff(attempt))
                    continue
                raise ConnectionError(
                    f"Request to {method} {path} failed: {exc}"
                ) from exc

            request_id = response.headers.get("x-request-id")

            if response.is_success:
                if response.status_code == 204 or not response.content:
                    return {"data": None}
                return response.json()

            retry_after = _parse_retry_after(response.headers.get("retry-after"))
            if (
                retryable
                and _should_retry_status(response.status_code)
                and attempt < self.max_retries
            ):
                attempt += 1
                time.sleep(_backoff(attempt, retry_after))
                continue

            try:
                err_body = response.json()
            except ValueError:
                err_body = None
            raise error_from_response(
                response.status_code, err_body, request_id, retry_after
            )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "HttpClient":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()


def auto_paginate(
    http: "HttpClient",
    path: str,
    query: Optional[dict[str, QueryValue]] = None,
):
    """Lazily walk every page of a list endpoint.

    Yields items one at a time, advancing ``page`` until ``page >= totalPages``.
    Endpoints returning a bare ``{data}`` (no ``meta``) yield a single page.
    """
    base_query = dict(query or {})
    page = 1
    while True:
        envelope = http.request_envelope(
            "GET", path, query={**base_query, "page": page}
        )
        items = envelope.get("data") or []
        yield from items

        meta = envelope.get("meta")
        if not meta or not items or page >= meta.get("totalPages", page):
            return
        page += 1


def _stringify(value: QueryValue) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _should_retry_status(status: int) -> bool:
    return status == 429 or status >= 500


def _parse_retry_after(header: Optional[str]) -> Optional[float]:
    if not header:
        return None
    try:
        return float(header)
    except ValueError:
        return None


def _backoff(attempt: int, retry_after: Optional[float] = None) -> float:
    if retry_after is not None:
        return retry_after
    base = min(2 ** (attempt - 1), _MAX_BACKOFF)
    return base + random.uniform(0, 0.25)  # jitter
