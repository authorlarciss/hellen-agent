"""tau/gamma: HTTP-контракт рантайма без сокета."""

from __future__ import annotations

from pathlib import Path

from hellen_alphabet.psi.contracts.alpha import Actor

from hellen_agent.gamma.public.http_api import AgentApi, accepts_api
from hellen_agent.psi.bootstrap import build_runtime
from hellen_agent.psi.contracts.alpha import PolicySpec, RoleSpec


async def test_routes_and_message(tmp_path: Path) -> None:
    runtime = await build_runtime(tmp_path / "ledger", tmp_path / "model")
    await runtime.put_role(RoleSpec(id="role-dev", model="echo"))
    session = await runtime.create_session("role-dev", cwd="/work")
    api = AgentApi(runtime)

    health = await api.handle("GET", "/api/v1/agent/health", "")
    assert health.status == 200 and health.body["status"] == "ok"

    created = await api.handle(
        "POST",
        "/api/v1/agent/sessions",
        "",
        {"role": "role-dev", "cwd": "/new", "project": "p"},
    )
    assert created.status == 201
    assert created.body["session"]["role"].endswith("/role-dev")
    assert created.body["session"]["role_rev"] == 1

    sessions = await api.handle("GET", "/api/v1/agent/sessions", "")
    assert sessions.status == 200
    assert len(sessions.body["sessions"]) == 2
    assert sessions.body["sessions"][0]["id"] == str(session.id)

    bad = await api.handle("POST", "/api/v1/agent/sessions", "", {"role": "role-dev"})
    assert bad.status == 400

    turns = await api.handle("GET", f"/api/v1/agent/sessions/{session.id}/turns", "")
    assert turns.status == 200 and turns.body["turns"] == []

    roles = await api.handle("GET", "/api/v1/agent/roles", "")
    assert roles.status == 200 and roles.body["roles"][0]["id"] == "role-dev"

    message = await api.handle(
        "POST",
        f"/api/v1/agent/sessions/{session.id}/messages",
        "",
        {"text": "hello"},
    )
    assert message.status == 200
    assert message.body["agent"]["text"] == "echo: hello"
    assert message.body["frame_id"].startswith("sha256:")

    missing = await api.handle("POST", "/api/v1/agent/sessions/missing/messages", "", {"text": "x"})
    assert missing.status == 404
    bad = await api.handle(
        "POST", f"/api/v1/agent/sessions/{session.id}/messages", "", {"text": ""}
    )
    assert bad.status == 400


async def test_policy_denied_maps_to_403(tmp_path: Path) -> None:
    runtime = await build_runtime(tmp_path / "ledger", tmp_path / "model")
    await runtime.put_role(RoleSpec(id="role-dev", model="echo"))
    session = await runtime.create_session("role-dev", cwd="/work")
    await runtime.put_policy(
        PolicySpec(
            id="deny",
            role="hellen://axis/entity/role-dev",
            actor=Actor.USER,
            allow=False,
        )
    )
    api = AgentApi(runtime)
    response = await api.handle(
        "POST", f"/api/v1/agent/sessions/{session.id}/messages", "", {"text": "x"}
    )
    assert response.status == 403
    assert response.body["error"]["code"] == "policy_denied"

    assert accepts_api("1")
    assert not accepts_api(None)
