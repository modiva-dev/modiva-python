"""The :class:`Modiva` client — one typed entry point for 94 integrations."""

from __future__ import annotations

from typing import Optional

from . import webhooks as _webhooks
from ._http import HttpClient
from .resources import Connections, Social, Tools


class Modiva:
    """The Modiva client.

    Reads ``MODIVA_API_KEY`` / ``MODIVA_BASE_URL`` from the environment when not
    passed explicitly.

    Example::

        import modiva

        client = modiva.Modiva()  # reads MODIVA_API_KEY
        connections = client.connections.list()
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
    ) -> None:
        self._http = HttpClient(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
        )
        self.connections = Connections(self._http)
        self.social = Social(self._http)
        self.tools = Tools(self._http)
        #: Stateless helpers to verify inbound webhook deliveries.
        self.webhooks = _webhooks

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        self._http.close()

    def __enter__(self) -> "Modiva":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
