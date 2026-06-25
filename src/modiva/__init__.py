"""modiva — Official Python SDK for the Modiva API.

One typed client for 94 social & ads integrations: auth, retries, pagination,
idempotency and the full tool surface, already handled.

    import modiva

    client = modiva.Modiva()  # reads MODIVA_API_KEY
    connections = client.connections.list()
"""

from __future__ import annotations

from . import webhooks
from .client import Modiva
from .exceptions import (
    AuthenticationError,
    BadRequestError,
    ConflictError,
    ConnectionError,
    ModivaError,
    NotFoundError,
    PermissionError,
    RateLimitError,
    ServerError,
)
from .webhooks import WebhookVerificationError, construct_event, verify

__version__ = "0.1.0"

__all__ = [
    "Modiva",
    "webhooks",
    "verify",
    "construct_event",
    "WebhookVerificationError",
    "ModivaError",
    "BadRequestError",
    "AuthenticationError",
    "PermissionError",
    "NotFoundError",
    "ConflictError",
    "RateLimitError",
    "ServerError",
    "ConnectionError",
    "__version__",
]
