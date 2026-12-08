"""HTTP responder: OpenAI-совместимый `/chat/completions`.

Рантайм не знает провайдера: URL, модель и ключ — конфиг. Prompt уже собран
ролью/историей, поэтому уходит одним user-сообщением.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from hellen_agent.psi.contracts.alpha import ChatRequest, ResponderError


def _content(message: dict[str, Any]) -> str:
    value = message.get("content")
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        parts = [
            part.get("text", "")
            for part in value
            if isinstance(part, dict) and part.get("type") == "text"
        ]
        return "".join(parts).strip()
    return ""


@dataclass(frozen=True, slots=True)
class HttpResponder:
    """POST в OpenAI-совместимый endpoint; ответ — message.content."""

    url: str
    model: str
    api_key: str | None = None
    timeout: float = 60.0

    def __post_init__(self) -> None:
        parsed = urlsplit(self.url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError(f"responder url must be http(s), got {self.url!r}")
        if not self.model.strip():
            raise ValueError("responder model must be non-empty")
        if self.timeout <= 0:
            raise ValueError("responder timeout must be positive")
        if self.api_key is not None and not self.api_key.strip():
            raise ValueError("responder api_key must be non-empty or None")

    async def respond(self, request: ChatRequest) -> str:
        return await asyncio.to_thread(self._respond, request)

    async def stream(self, request: ChatRequest) -> AsyncIterator[str]:
        """Первый срез: один кусок; реальный SSE — отдельный адаптер."""
        yield await self.respond(request)

    def _respond(self, request: ChatRequest) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": request.prompt}],
        }
        headers = {"Content-Type": "application/json"}
        if self.api_key is not None:
            headers["Authorization"] = f"Bearer {self.api_key}"
        http_request = Request(
            self.url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urlopen(http_request, timeout=self.timeout) as response:  # noqa: S310
                raw = response.read()
        except HTTPError as error:
            detail = error.read().decode("utf-8", "replace")[:500]
            raise ResponderError(f"http responder {error.code}: {detail}") from error
        except URLError as error:
            raise ResponderError(f"http responder unavailable: {error.reason}") from error
        except TimeoutError as error:
            raise ResponderError(f"http responder timeout after {self.timeout}s") from error

        try:
            data: Any = json.loads(raw)
        except json.JSONDecodeError as error:
            raise ResponderError("http responder returned invalid JSON") from error
        if not isinstance(data, dict):
            raise ResponderError("http responder returned non-object JSON")
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise ResponderError("http responder returned no choices")
        first = choices[0]
        if not isinstance(first, dict) or not isinstance(first.get("message"), dict):
            raise ResponderError("http responder returned bad choice")
        text = _content(first["message"])
        if not text:
            raise ResponderError("http responder returned empty content")
        return text


__all__ = ["HttpResponder"]
