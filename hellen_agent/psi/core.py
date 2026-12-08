"""Фасад рантайма: роли, политики, сессии и чат."""

from __future__ import annotations

from dataclasses import dataclass

from hellen_alphabet.psi.contracts.alpha import Actor
from hellen_axis.psi.contracts.alpha import Entity
from hellen_ledger.psi.contracts.alpha import Budget, ContextMode, Session, SessionId, Turn

from hellen_agent.beta.public.policy import PolicyEngine
from hellen_agent.beta.public.roles import RoleRepository
from hellen_agent.beta.public.sessions import SessionService
from hellen_agent.psi.contracts.alpha import ChatResult, PolicySpec, RoleSpec


@dataclass(frozen=True, slots=True)
class AgentRuntime:
    """Один вход для CLI/HTTP/UI: данные ролей и чат-цикл."""

    roles: RoleRepository
    policy: PolicyEngine
    sessions: SessionService

    async def put_role(self, spec: RoleSpec) -> Entity:
        return await self.roles.put_role(spec)

    async def put_policy(self, spec: PolicySpec) -> Entity:
        return await self.roles.put_policy(spec)

    async def list_roles(self) -> tuple[Entity, ...]:
        return await self.roles.list_roles()

    async def create_session(
        self,
        role_id: str,
        *,
        cwd: str,
        project: str | None = None,
        context_mode: ContextMode = ContextMode.DYNAMIC,
        budget: Budget | None = None,
        actor: Actor = Actor.USER,
    ) -> Session:
        return await self.sessions.create_session(
            role_id,
            cwd=cwd,
            project=project,
            context_mode=context_mode,
            budget=budget,
            actor=actor,
        )

    async def send(
        self,
        session_id: SessionId,
        text: str,
        *,
        actor: Actor = Actor.USER,
    ) -> ChatResult:
        return await self.sessions.send(session_id, text, actor=actor)

    async def history(self, session_id: SessionId) -> tuple[Turn, ...]:
        return await self.sessions.history(session_id)

    async def list_sessions(self) -> tuple[Session, ...]:
        return await self.sessions.sessions()


__all__ = ["AgentRuntime"]
