from __future__ import annotations

from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
import json

counters: dict[str, int] = {}


def send_json(handler: BaseHTTPRequestHandler, status: int, data: dict) -> None:
    body = json.dumps(data).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type")
    handler.end_headers()
    handler.wfile.write(body)


def parse_page_id(path: str) -> str | None:
    """Return the page_id from /views/{page_id}, or None if the path doesn't match."""
    parts = path.strip("/").split("/")
    if len(parts) == 2 and parts[0] == "views" and parts[1]:
        return parts[1]
    return None


def read_and_validate_json_body(handler: BaseHTTPRequestHandler) -> tuple[bool, str]:
    """Read the request body and validate it is present and valid JSON.

    Returns (True, "") on success, or (False, error_message) on failure.
    The parsed content is intentionally discarded — only validity matters.
    """
    content_length = int(handler.headers.get("Content-Length", 0))
    if content_length == 0:
        return False, "Missing JSON body"

    raw_body = handler.rfile.read(content_length)
    try:
        json.loads(raw_body)
    except (json.JSONDecodeError, ValueError):
        return False, "Malformed JSON body"

    return True, ""


class ViewCounterHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        # Suppress default access log noise; replace with a cleaner line.
        print(f"[mock-server] {self.address_string()} - {format % args}")

    def do_OPTIONS(self) -> None:
        send_json(self, 200, {})

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        page_id = parse_page_id(parsed.path)

        if page_id is None:
            send_json(self, 404, {"error": "Not found"})
            return

        count = counters.get(page_id, 0)
        send_json(self, 200, {"count": count})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        page_id = parse_page_id(parsed.path)

        if page_id is None:
            send_json(self, 404, {"error": "Not found"})
            return

        valid, error = read_and_validate_json_body(self)
        if not valid:
            send_json(self, 400, {"error": error})
            return

        counters[page_id] = counters.get(page_id, 0) + 1
        send_json(self, 200, {"count": counters[page_id]})


if __name__ == "__main__":
    server = HTTPServer(("localhost", 3001), ViewCounterHandler)
    print("Mock counter server running on http://localhost:3001")
    server.serve_forever()
