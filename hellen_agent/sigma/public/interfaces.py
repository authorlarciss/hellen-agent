"""Порт настройки журналирования."""

from __future__ import annotations

from typing import Protocol

from hellen_agent.sigma.public.config import LoggingConfig


class ILoggingSetup(Protocol):
    """Всё, что нужно от настройки логов."""

    def setup(self, config: LoggingConfig) -> None: ...
