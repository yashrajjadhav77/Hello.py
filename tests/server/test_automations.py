"""Tests for scheduled automations (the `automation` tool)."""

from __future__ import annotations

from datetime import datetime

import pytest

from jarvis.server import automations as au
from jarvis.server import jarvis_brain as brain


@pytest.fixture(autouse=True)
def _home(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_HOME", str(tmp_path))
    yield


def test_add_list_remove() -> None:
    out = au.run("automation", {"action": "add", "at": "08:00", "days": "weekdays", "prompt": "read me the headlines"}, "")
    assert "Automation" in out and "08:00" in out and "weekdays" in out
    items = au._load()
    assert len(items) == 1 and items[0]["at"] == "08:00" and items[0]["days"] == [0, 1, 2, 3, 4]
    assert "read me the headlines" in au.run("automation", {"action": "list"}, "")
    assert "removed" in au.run("automation", {"action": "remove", "id": items[0]["id"]}, "")
    assert au._load() == []


def test_add_needs_a_time_and_a_prompt() -> None:
    assert "HH:MM" in au.run("automation", {"action": "add", "at": "eight", "prompt": "x"}, "")
    assert "what to do" in au.run("automation", {"action": "add", "at": "08:00", "prompt": ""}, "")


def test_due_matches_time_and_weekday() -> None:
    items = [{"id": "a", "at": "08:00", "days": [0, 1, 2, 3, 4], "prompt": "p", "last": ""}]
    monday_8 = datetime(2026, 12, 28, 8, 0)  # a Monday
    assert [a["id"] for a in au.due(items, monday_8)] == ["a"]
    assert au.due(items, datetime(2026, 12, 28, 8, 1)) == []
    assert au.due(items, datetime(2026, 12, 27, 8, 0)) == []  # Sunday
    items[0]["last"] = "2026-12-28 08:00"
    assert au.due(items, monday_8) == []  # already ran this minute


def test_tick_fires_once(monkeypatch) -> None:
    au._save([{"id": "a", "at": "08:00", "days": [0, 1, 2, 3, 4, 5, 6], "prompt": "p", "last": ""}])
    fired: list[str] = []
    monkeypatch.setattr(au, "_fire", lambda a: fired.append(a["id"]))
    now = datetime(2026, 12, 28, 8, 0)
    au.tick(now)
    au.tick(now)
    assert fired == ["a"]
    assert au._load()[0]["last"] == "2026-12-28 08:00"


def test_the_tool_is_offered_and_described() -> None:
    names = {t["function"]["name"] for t in brain._tools()}
    assert "automation" in names
    assert "automation" in brain._guard_prompt()
