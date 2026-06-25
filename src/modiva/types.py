"""Lightweight typed shapes for Modiva API resources.

These are :class:`~typing.TypedDict` definitions used purely for editor hints and
documentation. The client returns plain ``dict`` objects parsed from JSON, so
nothing here is enforced at runtime.
"""

from __future__ import annotations

from typing import Any, Optional

try:  # ``NotRequired`` landed in 3.11; fall back to typing_extensions style shim.
    from typing import NotRequired, TypedDict
except ImportError:  # pragma: no cover - Python 3.9/3.10
    from typing import TypedDict

    try:
        from typing_extensions import NotRequired  # type: ignore
    except ImportError:  # typing_extensions not installed

        class _NotRequiredShim:
            def __getitem__(self, item: Any) -> Any:
                return item

        NotRequired = _NotRequiredShim()  # type: ignore


class PaginationMeta(TypedDict):
    page: int
    pageSize: int
    total: int
    totalPages: int


class Connection(TypedDict):
    id: str
    integrationSlug: str
    status: str  # connected | revoked | error | pending
    externalAccountId: NotRequired[str]
    scopes: NotRequired[list[str]]
    createdAt: NotRequired[str]


class Post(TypedDict):
    id: str
    connectionId: str
    integrationSlug: str
    status: str  # draft | scheduled | publishing | published | failed
    content: NotRequired[dict[str, Any]]
    mediaUrls: NotRequired[list[str]]
    scheduledAt: NotRequired[Optional[str]]
    publishedAt: NotRequired[Optional[str]]
    externalId: NotRequired[Optional[str]]
    permalink: NotRequired[Optional[str]]


class Tool(TypedDict):
    integrationSlug: str
    toolName: str
    description: str
    parameters: dict[str, Any]


class ToolResult(TypedDict):
    success: bool
    data: NotRequired[Any]
    error: NotRequired[str]


class DeleteResult(TypedDict):
    id: str
    deleted: bool


class WebhookEvent(TypedDict):
    id: str
    type: str
    createdAt: str
    data: dict[str, Any]


# Event types Modiva emits (informational; not enforced).
WEBHOOK_EVENT_TYPES = (
    "post.published",
    "post.failed",
    "message.received",
    "comment.received",
    "connection.authorized",
    "connection.revoked",
    "connection.error",
    "analytics.updated",
)
