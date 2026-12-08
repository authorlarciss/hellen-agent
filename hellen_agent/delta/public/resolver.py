"""Фабрики адаптеров рантайма."""

from __future__ import annotations

from pathlib import Path

from hellen_ledger.psi.core import Ledger

from hellen_agent.delta.public.interfaces import IResponder, ISessionLog


class AgentResolver:
    """Собрать адаптеры, не раскрывая `_internal` наружу."""

    def make_session_log(self, ledger: Ledger) -> ISessionLog:
        from hellen_agent.delta._internal.ledger_log import LedgerSessionLog

        return LedgerSessionLog(ledger)

    def make_echo_responder(self) -> IResponder:
        from hellen_agent.delta._internal.responder import EchoResponder

        return EchoResponder()

    def make_command_responder(
        self,
        command: tuple[str, ...],
        *,
        timeout: float = 60.0,
        cwd: Path | None = None,
    ) -> IResponder:
        from hellen_agent.delta._internal.command import CommandResponder

        return CommandResponder(command=command, timeout=timeout, cwd=cwd)


__all__ = ["AgentResolver"]
