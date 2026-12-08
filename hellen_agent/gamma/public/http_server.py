"""HTTP-сервер рантайма: JSON API для AgentPanel."""

from __future__ import annotations

import asyncio
import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlsplit

from hellen_agent.gamma.public.http_api import (
    API_HEADER,
    API_VERSION,
    AgentApi,
    accepts_api,
)
from hellen_agent.psi.contracts.delta import IAgentRuntime

logger = logging.getLogger(__name__)

#: Максимальный размер тела сообщения.
MAX_BODY = 1 << 20


def make_handler(runtime: IAgentRuntime) -> type[BaseHTTPRequestHandler]:
    api = AgentApi(runtime)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802 - имя диктует http.server
            self._dispatch("GET")

        def do_POST(self) -> None:  # noqa: N802
            self._dispatch("POST")

        def do_PUT(self) -> None:  # noqa: N802
            self._method_not_allowed()

        def do_PATCH(self) -> None:  # noqa: N802
            self._method_not_allowed()

        def do_DELETE(self) -> None:  # noqa: N802
            self._method_not_allowed()

        def _method_not_allowed(self) -> None:
            self._send(405, {"error": {"code": "method_not_allowed", "message": "read/send only"}})

        def _dispatch(self, method: str) -> None:
            if not accepts_api(self.headers.get(API_HEADER)):
                self._send(
                    400,
                    {
                        "error": {
                            "code": "api_version",
                            "message": f"required header {API_HEADER}: {API_VERSION}",
                        }
                    },
                )
                return
            parsed = urlsplit(self.path)
            body = self._body() if method == "POST" else None
            if body is None and method == "POST":
                self._send(400, {"error": {"code": "bad_request", "message": "json body required"}})
                return
            response = asyncio.run(api.handle(method, parsed.path, parsed.query, body))
            self._send(response.status, response.body)

        def _body(self) -> dict[str, Any] | None:
            length = self.headers.get("Content-Length")
            if length is None:
                return None
            try:
                size = int(length)
            except ValueError:
                return None
            if size < 0 or size > MAX_BODY:
                return None
            payload = self.rfile.read(size)
            try:
                value = json.loads(payload)
            except json.JSONDecodeError:
                return None
            return value if isinstance(value, dict) else None

        def _send(self, status: int, body: dict[str, Any]) -> None:
            payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header(API_HEADER, API_VERSION)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            logger.info("%s - %s", self.address_string(), format % args)

    return Handler


def serve(
    runtime: IAgentRuntime,
    host: str = "127.0.0.1",
    port: int = 8767,
) -> ThreadingHTTPServer:
    """Создать HTTP-сервер; запуск — на вызывающем."""
    server = ThreadingHTTPServer((host, port), make_handler(runtime))
    server.daemon_threads = True
    return server


__all__ = ["MAX_BODY", "make_handler", "serve"]
