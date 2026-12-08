"""tau/sigma: журналирование настраивается и работает."""

from __future__ import annotations

import logging

from hellen_agent.psi.contracts.sigma import LoggingConfig, get_logger, setup_logging


def test_get_logger_without_setup() -> None:
    assert get_logger("check").name == "hellen_agent.check"


def test_setup_sets_level() -> None:
    setup_logging(LoggingConfig(level="DEBUG"))
    assert logging.getLogger("hellen_agent").level == logging.DEBUG
