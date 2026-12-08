"""Порты рантайма: журнал сессий и responder."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from hellen_ledger.psi.contracts.alpha import (
    ClientId,
    Lease,
    LogRecord,
    Session,
    SessionId,
    Turn,
    TurnAuthor,
    TurnId,
)

from hellen_agent.psi.contracts.alpha import ChatRequest


class ISessionLog(Protocol):
    """Что рантайму нужно от летописи; ledger не знает модель."""

    async def create_session(self, session: Session) -> Session: ...

    async def session(self, session_id: SessionId) -> Session: ...

    async def sessions(self) -> tuple[Session, ...]: ...

    async def read(self, session_id: SessionId) -> tuple[LogRecord, ...]: ...

    async def acquire(
        self,
        session_id: SessionId,
        *,
        client_id: ClientId,
        host: str,
        pid: int,
        ttl_seconds: int,
        now: datetime,
    ) -> Lease: ...

    async def append_turn(
        self,
        session_id: SessionId,
        *,
        author: TurnAuthor,
        text: str,
        now: datetime,
        client_id: ClientId,
        parent_id: TurnId | None = None,
        frame_id: str | None = None,
    ) -> Turn: ...

    async def release(
        self,
        session_id: SessionId,
        *,
        client_id: ClientId,
        now: datetime,
    ) -> None: ...


class IResponder(Protocol):
    """Кто производит ответ агента; в первом срезе — echo."""

    async def respond(self, request: ChatRequest) -> str: ...


__all__ = ["IResponder", "ISessionLog"]
