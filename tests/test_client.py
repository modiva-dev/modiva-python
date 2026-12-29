"""Tests for the Modiva Python SDK (httpx mocked via respx)."""

from __future__ import annotations

import hashlib
import hmac
import json
import time

import httpx
import pytest
import respx

import modiva
from modiva import Modiva
from modiva.exceptions import NotFoundError

BASE = "https://modiva.ai/api/sdk/api/v1"


def make_client(**kwargs) -> Modiva:
    return Modiva(api_key="mk_test", **kwargs)


@respx.mock
def test_sends_bearer_header_and_returns_data():
    route = respx.get(f"{BASE}/connections").mock(
        return_value=httpx.Response(200, json={"data": [{"id": "c_1", "status": "connected"}]})
    )
    client = make_client()
    result = client.connections.list()

    assert result == [{"id": "c_1", "status": "connected"}]
    assert route.calls.last.request.headers["authorization"] == "Bearer mk_test"


def test_missing_api_key_raises(monkeypatch):
    monkeypatch.delenv("MODIVA_API_KEY", raising=False)
    with pytest.raises(ValueError):
        Modiva()


@respx.mock
def test_env_var_fallback(monkeypatch):
    monkeypatch.setenv("MODIVA_API_KEY", "mk_env")
    route = respx.get(f"{BASE}/connections").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    Modiva().connections.list()
    assert route.calls.last.request.headers["authorization"] == "Bearer mk_env"


@respx.mock
def test_create_post_sends_idempotency_key_and_body():
    route = respx.post(f"{BASE}/social/posts").mock(
        return_value=httpx.Response(200, json={"data": {"id": "p_1", "status": "scheduled"}})
    )
    client = make_client()
    post = client.social.posts.create(connection_id="c_1", text="hi")

    assert post["id"] == "p_1"
    req = route.calls.last.request
    assert "idempotency-key" in req.headers
    assert len(req.headers["idempotency-key"]) > 0
    assert json.loads(req.content) == {"connectionId": "c_1", "text": "hi"}


@respx.mock
def test_create_url_sends_idempotency_key():
    route = respx.post(f"{BASE}/connect/url").mock(
        return_value=httpx.Response(200, json={"data": {"url": "https://connect.modiva.ai/x"}})
    )
    client = make_client()
    result = client.connections.create_url("instagram")

    assert result["url"].startswith("https://")
    assert "idempotency-key" in route.calls.last.request.headers


@respx.mock
def test_404_raises_not_found():
    respx.get(f"{BASE}/connections/missing").mock(
        return_value=httpx.Response(
            404,
            json={"error": {"code": "NOT_FOUND", "message": "no such connection"}},
            headers={"x-request-id": "req_abc"},
        )
    )
    client = make_client()
    with pytest.raises(NotFoundError) as exc:
        client.connections.get("missing")

    assert exc.value.status == 404
    assert exc.value.code == "NOT_FOUND"
    assert exc.value.request_id == "req_abc"
    assert exc.value.is_not_found


@respx.mock
def test_429_retries_then_succeeds():
    route = respx.get(f"{BASE}/connections").mock(
        side_effect=[
            httpx.Response(
                429,
                json={"error": {"code": "RATE_LIMITED", "message": "slow down"}},
                headers={"retry-after": "0"},
            ),
            httpx.Response(200, json={"data": [{"id": "c_1"}]}),
        ]
    )
    client = make_client()
    result = client.connections.list()

    assert result == [{"id": "c_1"}]
    assert route.call_count == 2


@respx.mock
def test_post_not_retried_without_idempotency_key():
    # messages.send is a POST with no idempotency key -> not retried.
    route = respx.post(f"{BASE}/social/messages").mock(
        return_value=httpx.Response(
            503, json={"error": {"code": "INTERNAL_ERROR", "message": "down"}}
        )
    )
    client = make_client()
    with pytest.raises(modiva.ServerError):
        client.social.messages.send(
            thread_id="t_1", text="hi", integration_slug="instagram"
        )
    assert route.call_count == 1


@respx.mock
def test_auto_pager_walks_pages():
    respx.get(f"{BASE}/social/posts", params={"page": "1"}).mock(
        return_value=httpx.Response(
            200,
            json={
                "data": [{"id": "p_1"}, {"id": "p_2"}],
                "meta": {"page": 1, "pageSize": 2, "total": 3, "totalPages": 2},
            },
        )
    )
    respx.get(f"{BASE}/social/posts", params={"page": "2"}).mock(
        return_value=httpx.Response(
            200,
            json={
                "data": [{"id": "p_3"}],
                "meta": {"page": 2, "pageSize": 2, "total": 3, "totalPages": 2},
            },
        )
    )
    client = make_client()
    ids = [p["id"] for p in client.social.posts.list_all()]
    assert ids == ["p_1", "p_2", "p_3"]


@respx.mock
def test_query_params_for_comments():
    route = respx.get(f"{BASE}/social/comments").mock(
        return_value=httpx.Response(200, json={"data": {"success": True}})
    )
    client = make_client()
    client.social.comments.list("instagram", connection_id="c_1")
    url = route.calls.last.request.url
    assert url.params["integrationSlug"] == "instagram"
    assert url.params["connectionId"] == "c_1"


# -- webhooks --------------------------------------------------------------


def _sign(body: str, secret: str, ts: int) -> str:
    sig = hmac.new(secret.encode(), f"{ts}.{body}".encode(), hashlib.sha256).hexdigest()
    return f"t={ts},v1={sig}"


def test_webhook_verify_valid():
    secret = "whsec_test"
    body = json.dumps({"id": "evt_1", "type": "post.published"})
    header = _sign(body, secret, int(time.time()))
    assert modiva.verify(body, header, secret) is True


def test_webhook_verify_tampered_body():
    secret = "whsec_test"
    header = _sign('{"id":"evt_1"}', secret, int(time.time()))
    assert modiva.verify('{"id":"evt_TAMPERED"}', header, secret) is False


def test_webhook_verify_old_timestamp():
    secret = "whsec_test"
    body = '{"id":"evt_1"}'
    old = int(time.time()) - 10_000
    header = _sign(body, secret, old)
    assert modiva.verify(body, header, secret) is False


def test_webhook_construct_event_valid():
    secret = "whsec_test"
    body = json.dumps({"id": "evt_1", "type": "post.published", "data": {}})
    header = _sign(body, secret, int(time.time()))
    event = modiva.construct_event(body, header, secret)
    assert event["type"] == "post.published"


def test_webhook_construct_event_invalid_raises():
    with pytest.raises(modiva.WebhookVerificationError):
        modiva.construct_event('{"id":"evt"}', "t=1,v1=deadbeef", "whsec_test")
