"""tau/gamma: HTTP-сервер рантайма и заголовок версии."""

from __future__ import annotations

import asyncio
import json
import threading
from collections.abc import Iterator
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
from hellen_ledger.psi.contracts.alpha import Session

from hellen_agent.gamma.public.http_server import serve
from hellen_agent.psi.bootstrap import build_runtime
from hellen_agent.psi.contracts.alpha import RoleSpec

Running = tuple[int, Session]


@pytest.fixture()
def running(tmp_path: Path) -> Iterator[Running]:
    runtime = asyncio.run(build_runtime(tmp_path / "ledger", tmp_path / "model"))
    asyncio.run(runtime.put_role(RoleSpec(id="role-dev", model="echo")))
    session = asyncio.run(runtime.create_session("role-dev", cwd="/work"))
    server = serve(runtime, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_address[1], session
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def get(port: int, path: str, *, header: bool = True) -> tuple[int, dict[str, str], bytes]:
    headers = {"X-Agent-Api": "1"} if header else {}
    try:
        with urlopen(  # noqa: S310
            Request(f"http://127.0.0.1:{port}{path}", headers=headers), timeout=5
        ) as response:
            return response.status, dict(response.headers), response.read()
    except HTTPError as error:
        return error.code, dict(error.headers), error.read()


def test_server_routes(running: Running) -> None:
    port, session = running
    status, headers, body = get(port, "/api/v1/agent/sessions")
    assert status == 200
    assert headers["X-Agent-Api"] == "1"
    assert json.loads(body)["sessions"][0]["id"] == str(session.id)

    request = Request(
        f"http://127.0.0.1:{port}/api/v1/agent/sessions",
        data=json.dumps({"role": "role-dev", "cwd": "/work"}).encode(),
        headers={"X-Agent-Api": "1", "Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=5) as response:  # noqa: S310
        created = json.load(response)
    assert created["session"]["cwd"] == "/work"

    request = Request(
        f"http://127.0.0.1:{port}/api/v1/agent/sessions/{session.id}/messages",
        data=json.dumps({"text": "hello"}).encode(),
        headers={"X-Agent-Api": "1", "Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=5) as response:  # noqa: S310
        payload = json.load(response)
    assert payload["agent"]["text"] == "echo: hello"

    status, _, body = get(port, "/api/v1/agent/sessions", header=False)
    assert status == 400
    assert json.loads(body)["error"]["code"] == "api_version"

    status, _, body = get(port, "/api/v1/agent/missing")
    assert status == 404
