"""The ``social`` resource — posts, comments, messages and analytics."""

from __future__ import annotations

from typing import Any, Iterator, List, Optional
from urllib.parse import quote

from .._http import HttpClient, auto_paginate
from ..types import DeleteResult, Post, ToolResult


class Posts:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def create(
        self,
        connection_id: str,
        *,
        text: Optional[str] = None,
        link: Optional[str] = None,
        media_urls: Optional[List[str]] = None,
        scheduled_at: Optional[str] = None,
        options: Optional[dict[str, Any]] = None,
    ) -> Post:
        """Publish now, or schedule when ``scheduled_at`` is set. Idempotent."""
        body: dict[str, Any] = {"connectionId": connection_id}
        if text is not None:
            body["text"] = text
        if link is not None:
            body["link"] = link
        if media_urls is not None:
            body["mediaUrls"] = media_urls
        if scheduled_at is not None:
            body["scheduledAt"] = scheduled_at
        if options is not None:
            body["options"] = options
        return self._http.request(
            "POST", "/social/posts", body=body, idempotency_key=True
        )

    def list(self) -> List[Post]:
        return self._http.request("GET", "/social/posts")

    def list_all(self) -> Iterator[Post]:
        """Iterate every post across all pages."""
        return auto_paginate(self._http, "/social/posts")

    def get(self, post_id: str) -> Post:
        return self._http.request("GET", f"/social/posts/{quote(post_id)}")

    def delete(self, post_id: str) -> DeleteResult:
        return self._http.request("DELETE", f"/social/posts/{quote(post_id)}")


class Comments:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(
        self, integration_slug: str, connection_id: Optional[str] = None
    ) -> ToolResult:
        return self._http.request(
            "GET",
            "/social/comments",
            query={"integrationSlug": integration_slug, "connectionId": connection_id},
        )

    def reply(
        self, comment_id: str, *, text: str, cid: Optional[str] = None
    ) -> ToolResult:
        body: dict[str, Any] = {"text": text}
        if cid is not None:
            body["cid"] = cid
        return self._http.request(
            "POST", f"/social/comments/{quote(comment_id)}/reply", body=body
        )


class Messages:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(
        self, integration_slug: str, connection_id: Optional[str] = None
    ) -> ToolResult:
        return self._http.request(
            "GET",
            "/social/messages",
            query={"integrationSlug": integration_slug, "connectionId": connection_id},
        )

    def send(
        self,
        *,
        thread_id: str,
        text: str,
        integration_slug: str,
        connection_id: Optional[str] = None,
    ) -> ToolResult:
        body: dict[str, Any] = {
            "threadId": thread_id,
            "text": text,
            "integrationSlug": integration_slug,
        }
        if connection_id is not None:
            body["connectionId"] = connection_id
        return self._http.request("POST", "/social/messages", body=body)


class Analytics:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def account(
        self, integration_slug: str, connection_id: Optional[str] = None
    ) -> ToolResult:
        return self._http.request(
            "GET",
            "/social/analytics",
            query={"integrationSlug": integration_slug, "connectionId": connection_id},
        )


class Social:
    def __init__(self, http: HttpClient) -> None:
        self.posts = Posts(http)
        self.comments = Comments(http)
        self.messages = Messages(http)
        self.analytics = Analytics(http)
