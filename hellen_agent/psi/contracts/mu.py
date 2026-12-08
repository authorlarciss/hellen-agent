"""Контракт mu для внешнего использования."""

from hellen_agent.mu.public import AXIS_CONTRACT as AXIS_CONTRACT
from hellen_agent.mu.public import CONTRACT_VERSION as CONTRACT_VERSION
from hellen_agent.mu.public import LEDGER_CONTRACT as LEDGER_CONTRACT
from hellen_agent.mu.public import __version__ as __version__

__all__ = [
    "AXIS_CONTRACT",
    "CONTRACT_VERSION",
    "LEDGER_CONTRACT",
    "__version__",
]
