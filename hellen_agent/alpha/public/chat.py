"""Чат-цикл: запрос к рантайму и результат двух турнов."""

from __future__ import annotations

from dataclasses import dataclass

from hellen_axis.psi.contracts.alpha import Entity
from hellen_ledger.psi.contracts.alpha import Session, Turn


@dataclass(frozen=True, slots=True)
class ChatRequest:
    """Контекст, который получает responder."""

    session: Session
    user_turn: Turn
    role: Entity
    history: tuple[Turn, ...] = ()
    prompt: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "history", tuple(self.history))


@dataclass(frozen=True, slots=True)
class ChatResult:
    """Записанные турны и отпечаток контекста ответа."""

    user_turn: Turn
    agent_turn: Turn
    frame_id: str

    def __post_init__(self) -> None:
        if not self.frame_id.strip():
            raise ValueError("chat result frame_id must be non-empty")


__all__ = ["ChatRequest", "ChatResult"]
