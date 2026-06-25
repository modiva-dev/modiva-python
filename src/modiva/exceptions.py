"""Typed exception hierarchy for the Modiva SDK.

Every failure surfaced by the client is a :class:`ModivaError` (or subclass),
carrying the HTTP ``status``, the API error ``code``, a ``message``, optional
``details`` and the ``request_id`` from the ``x-request-id`` response header.
"""

from __future__ import annotations

from typing import Any, Optional


class ModivaError(Exception):
    """Base class for every error raised by the SDK."""

    def __init__(
        self,
        message: str,
        *,
        status: Optional[int] = None,
        code: Optional[str] = None,
        details: Any = None,
        request_id: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
        self.details = details
        self.request_id = request_id

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return (
            f"{type(self).__name__}(message={self.message!r}, status={self.status!r}, "
            f"code={self.code!r}, request_id={self.request_id!r})"
        )

    @property
    def is_rate_limited(self) -> bool:
        return self.status == 429

    @property
    def is_auth_error(self) -> bool:
        return self.status == 401

    @property
    def is_not_found(self) -> bool:
        return self.status == 404


class BadRequestError(ModivaError):
    """HTTP 400 — validation or malformed-request error."""


class AuthenticationError(ModivaError):
    """HTTP 401 — missing or invalid API key."""


class PermissionError(ModivaError):  # noqa: A001 - intentional API name
    """HTTP 403 — the key lacks access to the resource."""


class NotFoundError(ModivaError):
    """HTTP 404 — the resource does not exist."""


class ConflictError(ModivaError):
    """HTTP 409 — the request conflicts with current state."""


class RateLimitError(ModivaError):
    """HTTP 429 — too many requests."""

    def __init__(self, message: str, *, retry_after: Optional[float] = None, **kwargs: Any) -> None:
        super().__init__(message, **kwargs)
        #: Seconds to wait before retrying, parsed from the ``Retry-After`` header.
        self.retry_after = retry_after


class ServerError(ModivaError):
    """HTTP 5xx — something went wrong on Modiva's side."""


class ConnectionError(ModivaError):  # noqa: A001 - intentional API name
    """A transport-level failure (timeout, DNS, refused connection)."""


def error_from_response(
    status: int,
    body: Optional[dict[str, Any]],
    request_id: Optional[str] = None,
    retry_after: Optional[float] = None,
) -> ModivaError:
    """Map an HTTP status + error envelope to the right typed exception."""
    error = (body or {}).get("error") or {}
    code = error.get("code")
    message = error.get("message") or f"HTTP {status}"
    details = error.get("details")
    common = {"status": status, "code": code, "details": details, "request_id": request_id}

    if status == 400:
        return BadRequestError(message, **common)
    if status == 401:
        return AuthenticationError(message, **common)
    if status == 403:
        return PermissionError(message, **common)
    if status == 404:
        return NotFoundError(message, **common)
    if status == 409:
        return ConflictError(message, **common)
    if status == 429:
        return RateLimitError(message, retry_after=retry_after, **common)
    if status >= 500:
        return ServerError(message, **common)
    return ModivaError(message, **common)
