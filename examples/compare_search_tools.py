"""Read the public MCP reference with Python 3.9+. No credentials or account calls."""

import json
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ENDPOINT = "https://docs.modiva.ai/mcp/research"
OPERATIONS = {
    "threads__threads_keyword_search": ("query",),
    "threads__threads_mentions_list": (),
    "google-ads__analytics_spend": ("range",),
    "google-search-console__sites_list": (),
    "google-search-console__search_performance_report": ("site_url", "start_date", "end_date"),
    "hubspot__deals_search": ("query",),
}


def main():
    for index, (name, fields) in enumerate(OPERATIONS.items(), 1):
        packet = {
            "jsonrpc": "2.0",
            "id": index,
            "method": "tools/call",
            "params": {"name": "fetch", "arguments": {"id": name}},
        }
        request = Request(
            ENDPOINT,
            data=json.dumps(packet).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            },
        )
        with urlopen(request, timeout=15) as response:
            reply = json.load(response)
        result = reply.get("result", {})
        if reply.get("id") != index or reply.get("error") or result.get("isError"):
            raise ValueError(f"Could not fetch {name}")
        ref = result["structuredContent"]
        url = urlparse(ref["url"])
        if url.scheme != "https" or url.netloc != "docs.modiva.ai":
            raise ValueError("Unexpected documentation origin")
        if not all(token in ref["text"] for token in (name, "Access: read", *fields)):
            raise ValueError(f"Review the access level or parameters for {name}")
        print(name, "read", ref["url"])


if __name__ == "__main__":
    main()
