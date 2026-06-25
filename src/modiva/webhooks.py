"""Stateless helpers to verify and parse inbound Modiva webhook deliveries."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from typing import Optional, Union

from .types import WebhookEvent

DEFAULT_TOLERANCE_SECONDS = 5 * 60


class WebhookVerificationError(Exception):
    """Raised by :func:`construct_event` when a signature cannot be verified."""


def _parse_signature_header(header: str) -> Optional[tuple[int, str]]:
    """Parse a ``t=<unix>,v1=<hex>`` header into ``(timestamp, signature)``."""
    parts: dict[str, str] = {}
    for piece in header.split(","):
        key, _, value = piece.partition("=")
        parts[key.strip()] = value.strip()
    timestamp = parts.get("t")
    signature = parts.get("v1")
    if not timestamp or not signature:
        return None
    try:
        return int(timestamp), signature
    except ValueError:
        return None


def verify(
    raw_body: Union[str, bytes],
    signature_header: Optional[str],
    secret: str,
    tolerance_seconds: int = DEFAULT_TOLERANCE_SECONDS,
) -> bool:
    """Verify a Modiva webhook delivery.

    The signature header is ``t=<unixSeconds>,v1=<hex>``; the signed string is
    ``"{t}.{rawBody}"`` HMAC-SHA256'd with the endpoint secret. Pass the RAW
    request body exactly as received (do not re-serialize). Returns ``False`` on
    any mismatch or when the timestamp is older than ``tolerance_seconds``.
    """
    if not signature_header:
        return False
    parsed = _parse_signature_header(signature_header)
    if parsed is None:
        return False
    timestamp, signature = parsed

    if abs(int(time.time()) - timestamp) > tolerance_seconds:
        return False

    body = raw_body.decode("utf-8") if isinstance(raw_body, bytes) else raw_body
    signed = f"{timestamp}.{body}".encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()

    return hmac.compare_digest(expected, signature)


def construct_event(
    raw_body: Union[str, bytes],
    signature_header: Optional[str],
    secret: str,
    tolerance_seconds: int = DEFAULT_TOLERANCE_SECONDS,
) -> WebhookEvent:
    """Verify a delivery and parse it into an event, raising on an invalid signature."""
    if not verify(raw_body, signature_header, secret, tolerance_seconds):
        raise WebhookVerificationError("Invalid Modiva webhook signature")
    body = raw_body.decode("utf-8") if isinstance(raw_body, bytes) else raw_body
    return json.loads(body)
