from orion.server import orion_brain


def test_self_coding_is_off_unless_opted_in(monkeypatch):
    monkeypatch.delenv("ORION_SELF_DEV", raising=False)
    said = orion_brain._run_tool_raw(
        "t", "self_dev", {"action": "start", "request": "x"}
    )
    assert "switched off" in said
