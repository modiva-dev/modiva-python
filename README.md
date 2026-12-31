# modiva

Official Python SDK for the [Modiva API](https://modiva.ai) — one typed client
for social media, ads and CRM integrations. Auth, retries, pagination, idempotency and the
full tool surface, already handled.

```bash
pip install modiva
```

Requires Python 3.9+.

## Check search, ad spend and CRM tools without a key

From a checkout of this repository, use Python 3.9 or later. This example uses
only the standard library and reads public MCP documentation.

```bash
python3 examples/compare_search_tools.py
```

[The example](examples/compare_search_tools.py) verifies the names, parameters
and read access of six reporting operations. Each line contains a source URL.
Check the [operation catalog in CSV format](https://modiva.ai/mcp-permissions.csv)
for provider availability. Compare the output with your workspace's `tools/list`
before querying an account.

To [compare Threads mentions with Google Ads spend](https://modiva.ai/mcp/threads#workflow),
separate keyword matches from tagged mentions and keep the reporting dates aligned.
For a [Google Ads, Search Console and HubSpot report](https://modiva.ai/mcp/google-search-console#workflow),
keep paid costs, organic clicks and potential deal matches in separate columns.
A matching deal name alone does not establish attribution.

## Authentication

All requests use a Bearer key. The SDK reads `MODIVA_API_KEY` from the
environment by default (create one in the dashboard → MCP keys), or pass it
explicitly.

```python
import modiva

client = modiva.Modiva()                    # reads MODIVA_API_KEY
client = modiva.Modiva(api_key="mk_...")    # or pass it directly
```

The default API base is `https://modiva.ai/api/sdk`. The client appends `/api/v1`.
Override the base URL with `MODIVA_BASE_URL` or `base_url=`. The client also
accepts `timeout=` (seconds, default 30) and `max_retries=` (default 2).

## Discover connected tools without publishing

Set `MODIVA_API_KEY` in your environment and use a key with `social:read` access.
This example lists available Instagram tools using their MCP names. It does not
publish anything or print account data.

```python
import modiva

with modiva.Modiva() as client:
    for tool in client.tools.list():
        if tool["integrationSlug"] == "instagram":
            print(f"{tool['integrationSlug']}__{tool['toolName']}")
```

If you see `instagram__accounts_get`, you can read the connected profile using
the [equivalent JSON-RPC request](https://modiva.ai/tools/mcp-request-builder#instagram).
An empty list can mean that Instagram is not connected or the key cannot access it.
The [Python SDK guide](https://modiva.ai/sdks/python) covers installation and setup.

## Publishing example

```python
import modiva

client = modiva.Modiva()

# List connected accounts
connections = client.connections.list()

# Publish now (or schedule with scheduled_at)
post = client.social.posts.create(
    connection_id=connections[0]["id"],
    text="Hello from Modiva 👋",
    scheduled_at="2026-07-01T09:00:00Z",
)

# Reply to comments / send DMs
client.social.comments.reply("comment_123", text="Thanks!")
client.social.messages.send(
    integration_slug="instagram",
    thread_id="t_1",
    text="On it!",
)

# Account analytics
client.social.analytics.account("instagram")

# The full tool surface, for anything not covered by a typed method
tools = client.tools.list()
client.tools.execute("youtube", "analytics_post", params={"videoId": "..."})

# Generate a hosted OAuth connect URL for one of your users
link = client.connections.create_url("instagram", redirect_uri="https://app.example.com/done")
```

The client is also a context manager that cleans up its connection pool:

```python
with modiva.Modiva() as client:
    client.connections.list()
```

## Pagination

List calls return the `data` list directly. For endpoints that paginate, use the
`list_all()` auto-pager to walk every page lazily:

```python
for post in client.social.posts.list_all():
    print(post["id"])

for connection in client.connections.list_all():
    print(connection["id"])
```

## Errors

```python
from modiva import RateLimitError, NotFoundError

try:
    client.connections.get("missing")
except NotFoundError as err:
    print(err.status, err.code, err.request_id)
except RateLimitError as err:
    print("retry after", err.retry_after)
```

Every error is a `modiva.ModivaError` carrying `status`, `code`, `message`,
`details` and `request_id` (from the `x-request-id` header). Subclasses map to
HTTP status:

| HTTP | Exception |
|------|-----------|
| 400 | `BadRequestError` |
| 401 | `AuthenticationError` |
| 403 | `PermissionError` |
| 404 | `NotFoundError` |
| 409 | `ConflictError` |
| 429 | `RateLimitError` (`.retry_after`) |
| 5xx | `ServerError` |

`429` and `5xx` (and connection errors) are retried automatically with
exponential backoff (honoring `Retry-After`). Create calls send an
`Idempotency-Key` so those retries are safe.

## Webhooks

Verify and parse inbound deliveries. The `Modiva-Signature` header is
`t=<unix>,v1=<hex>`; pass the **raw** request body, not parsed JSON.

```python
import modiva

# In your web handler:
raw_body = request.get_data()                       # bytes or str, untouched
signature = request.headers["Modiva-Signature"]
secret = "whsec_..."

if modiva.verify(raw_body, signature, secret):
    ...

# Or verify-and-parse in one call (raises on an invalid signature):
event = modiva.construct_event(raw_body, signature, secret)
if event["type"] == "message.received":
    ...
```

Signatures older than `tolerance_seconds` (default 300) are rejected for replay
protection, and digests are compared in constant time.

## License

MIT © Modiva 2026
