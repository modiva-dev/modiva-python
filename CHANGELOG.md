# Changelog

All notable changes to the Modiva Python SDK are documented here. This project
adheres to [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-06-25

### Added

- Initial release of the hand-written Python SDK.
- `Modiva` client with `connections`, `social` (`posts`, `comments`,
  `messages`, `analytics`), `tools` and `webhooks`.
- Bearer auth with `MODIVA_API_KEY` / `MODIVA_BASE_URL` env fallbacks.
- Typed exception hierarchy (`ModivaError` + per-status subclasses) with
  `request_id` support.
- Automatic retries on 429/5xx/connection errors with exponential backoff and
  `Retry-After` support.
- `Idempotency-Key` on create calls (`posts.create`, `connections.create_url`,
  `tools.execute`).
- Auto-pagination via `list_all()` on list resources.
- Webhook signature verification (`verify` / `construct_event`).
