"""Publish a post to the first connected account.

Run with:  MODIVA_API_KEY=mk_... python examples/publish_post.py
"""

from __future__ import annotations

import modiva


def main() -> None:
    client = modiva.Modiva()  # reads MODIVA_API_KEY

    connections = client.connections.list()
    if not connections:
        print("No connected accounts. Create one with connections.create_url(...).")
        return

    connection = connections[0]
    print(f"Publishing to {connection['integrationSlug']} ({connection['id']})")

    post = client.social.posts.create(
        connection_id=connection["id"],
        text="Hello from the Modiva Python SDK 👋",
        # scheduled_at="2026-07-01T09:00:00Z",  # omit to publish now
    )
    print(f"Created post {post['id']} (status: {post['status']})")


if __name__ == "__main__":
    main()
