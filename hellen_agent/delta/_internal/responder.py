"""Echo-responder: доказывает цикл без модели и сети."""

from __future__ import annotations

from collections.abc import AsyncIterator

from hellen_agent.psi.contracts.alpha import ChatRequest


class EchoResponder:
    """Детерминированный ответ: `echo: <текст>`."""

    async def respond(self, request: ChatRequest) -> str:
        return f"echo: {request.user_turn.text}"

    async def stream(self, request: ChatRequest) -> AsyncIterator[str]:
        text = await self.respond(request)
        for start in range(0, len(text), 8):
            yield text[start : start + 8]


__all__ = ["EchoResponder"]
