"""Tests for phone_cmd: the PC queues a phone command, the phone picks it up."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from jarvis.server import jarvis_brain as brain
from jarvis.server import phone_cmds as pc


@pytest.fixture(autouse=True)
def _clean():
    pc._PENDING.clear()
    pc._RESULTS.clear()
    yield
    pc._PENDING.clear()
    pc._RESULTS.clear()


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(brain.jarvis_router)
    return TestClient(app, base_url="http://127.0.0.1:8000")


def test_phone_cmd_needs_a_paired_phone(monkeypatch) -> None:
    monkeypatch.setattr(pc.phone_link, "paired", lambda: False)
    out = pc.run("phone_cmd", {"command": "flashlight on"}, "turn on the flashlight on my phone")
    assert "No phone is linked" in out
    assert pc.take_pending() == []


def test_phone_cmd_is_queued_once(monkeypatch) -> None:
    monkeypatch.setattr(pc.phone_link, "paired", lambda: True)
    out = pc.run("phone_cmd", {"command": "flashlight on"}, "turn on the flashlight on my phone")
    assert "Sent to your phone: flashlight on" in out
    got = pc.take_pending()
    assert [c["command"] for c in got] == ["flashlight on"]
    assert pc.take_pending() == []  # handed over once only
    pc.report(got[0]["id"], "Flashlight on.")
    assert pc.last_result(got[0]["id"]) == "Flashlight on."


def test_the_phone_picks_up_commands_through_the_routes(client, monkeypatch) -> None:
    monkeypatch.setattr(pc.phone_link, "paired", lambda: True)
    pc.run("phone_cmd", {"command": "volume 40"}, "set my phone volume to 40")

    r = client.get("/v1/jarvis/phone/next")
    assert r.status_code == 200
    cmds = r.json()["cmds"]
    assert len(cmds) == 1 and cmds[0]["command"] == "volume 40"
    assert client.get("/v1/jarvis/phone/next").json()["cmds"] == []

    r = client.post(
        "/v1/jarvis/phone/done",
        json={"id": cmds[0]["id"], "result": "Volume 40."},
        headers={"content-type": "application/json"},
    )
    assert r.status_code == 200 and r.json() == {"ok": True}
    assert pc.last_result(cmds[0]["id"]) == "Volume 40."


def test_the_tool_is_offered_and_described() -> None:
    names = {t["function"]["name"] for t in brain._tools()}
    assert "phone_cmd" in names
    assert "phone_cmd" in brain._guard_prompt()
