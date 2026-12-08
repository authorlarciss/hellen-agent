"""Echo-responder: доказывает цикл без модели и сети."""

from __future__ import annotations

from hellen_agent.psi.contracts.alpha import ChatRequest


class EchoResponder:
    """Детерминированный ответ: `echo: <текст>`."""

    async def respond(self, request: ChatRequest) -> str:
        return f"echo: {request.user_turn.text}"


__all__ = ["EchoResponder"]
