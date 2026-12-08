"""Сборка prompt и отпечатка контекста для responder'а.

Это первый срез: роль, история и текущий турн в детерминированном тексте.
Полная сборка из ledger (голова/окно/эффекты/пины) — отдельный долг.
"""

from __future__ import annotations

from hellen_axis.psi.contracts.alpha import CategoricalValue, Entity, MeasurableValue, TextValue
from hellen_ledger.psi.contracts.alpha import (
    ContextMode,
    DynAuthor,
    DynTurn,
    Effect,
    Pin,
    Session,
    Turn,
)


def _text(entity: Entity, axis: str) -> str:
    values = entity.facets.get(axis, ())
    if not values:
        return ""
    value = values[0]
    return value.value if isinstance(value, TextValue) else ""


def _tools(entity: Entity) -> str:
    values = entity.facets.get("tool", ())
    return ", ".join(value.value for value in values if isinstance(value, CategoricalValue))


def _number(entity: Entity, axis: str) -> str:
    values = entity.facets.get(axis, ())
    if not values:
        return ""
    value = values[0]
    return str(int(value.value)) if isinstance(value, MeasurableValue) else ""


def assemble_prompt(
    session: Session,
    role: Entity,
    history: tuple[Turn, ...],
    user_turn: Turn,
    pins: tuple[Pin, ...] = (),
    effects: tuple[Effect, ...] = (),
    dyn: tuple[DynTurn, ...] = (),
    mode: ContextMode = ContextMode.DYNAMIC,
    raw_tail: int = 0,
) -> str:
    """Детерминированный текст: роль, пины, эффекты, история, запрос."""
    lines = [
        "HELLEN CONTEXT v1",
        f"session: {session.id}",
        f"role: {role.address}",
        f"role_rev: {session.role_rev if session.role_rev is not None else '-'}",
        f"cwd: {session.cwd}",
        f"project: {session.project or '-'}",
        f"model: {_text(role, 'model') or '-'}",
        f"tools: {_tools(role) or '-'}",
        f"max_depth: {_number(role, 'max_depth') or '-'}",
        f"context_mode: {mode.value}",
        f"raw_tail: {raw_tail}",
        "persona:",
        _text(role, "persona") or "-",
    ]
    if pins:
        lines.append("pins:")
        lines.extend(f"- {pin.text}" for pin in pins)
    if effects:
        lines.append("effects:")
        for effect in effects:
            suffix = " irreversible" if effect.irreversible else ""
            undo = f" undo={effect.undo_ref}" if effect.undo_ref else ""
            lines.append(f"- {effect.kind.value} {effect.path}{suffix}{undo}")
    summaries = {
        summary.static_turn_id: summary for summary in dyn if summary.author is DynAuthor.AGENT
    }
    lines.append("history:")
    tail_start = 0 if mode is ContextMode.STATIC else max(0, len(history) - raw_tail)
    for index, turn in enumerate(history):
        summary = summaries.get(turn.id) if index < tail_start else None
        if summary is not None:
            lines.append(f"{turn.author.value} [summary]: {summary.text}")
        else:
            lines.append(f"{turn.author.value}: {turn.text}")
    lines.extend(("current user:", user_turn.text))
    return "\n".join(lines)


__all__ = ["assemble_prompt"]
