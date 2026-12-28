"""Tests for the coding agent tool (code_task)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from jarvis.server import coding_agent as ca
from jarvis.server import jarvis_brain as brain


@pytest.fixture(autouse=True)
def _home(tmp_path, monkeypatch):
    """Every test gets its own ~/.jarvis, so projects land in tmp_path."""
    monkeypatch.setenv("JARVIS_HOME", str(tmp_path))
    return tmp_path


def test_code_task_is_offered_and_described_to_the_model() -> None:
    names = {t["function"]["name"] for t in brain._tools()}
    assert "code_task" in names
    assert "code_task" in brain._guard_prompt()


def test_paths_cannot_leave_the_project_folder(tmp_path) -> None:
    folder = tmp_path / "proj"
    folder.mkdir()
    assert ca._safe_path(folder, "app.py") == (folder / "app.py").resolve()
    assert ca._safe_path(folder, "src/app.py") is not None
    assert ca._safe_path(folder, "../outside.py") is None
    assert ca._safe_path(folder, "/etc/passwd") is None
    assert ca._safe_path(folder, "C:\\Windows\\x.py") is None
    assert ca._safe_path(folder, "") is None


def test_write_file_stays_in_the_folder(tmp_path) -> None:
    folder = tmp_path / "proj"
    folder.mkdir()
    assert ca._exec(folder, "write_file", {"path": "../evil.py", "content": "x"}).startswith("Refused")
    assert not (tmp_path / "evil.py").exists()
    assert ca._exec(folder, "write_file", {"path": "hello.py", "content": "print(1)\n"}).startswith("Wrote")
    assert (folder / "hello.py").read_text(encoding="utf-8") == "print(1)\n"
    assert "hello.py" in ca._exec(folder, "list_files", {})
    assert "print(1)" in ca._exec(folder, "read_file", {"path": "hello.py"})


def test_run_command_refuses_a_shell_and_other_programs(tmp_path) -> None:
    folder = tmp_path / "proj"
    folder.mkdir()
    for bad in [
        "rm -rf .",
        "python a.py && del b.py",
        "python a.py | more",
        "python a.py > out.txt",
        "curl https://example.com",
        "python ../other.py",
        "python /etc/passwd",
    ]:
        out = ca._run_command(folder, bad)
        assert out.startswith("Refused") or out.startswith("Timed out"), (bad, out)


def test_run_command_runs_a_program_in_the_folder(tmp_path) -> None:
    folder = tmp_path / "proj"
    folder.mkdir()
    (folder / "hello.py").write_text("print('hi from the project')\n", encoding="utf-8")
    out = ca._run_command(folder, "python hello.py")
    assert out.startswith("exit 0")
    assert "hi from the project" in out


def test_only_the_users_own_words_start_a_job(monkeypatch) -> None:
    called = []
    monkeypatch.setattr(ca, "_run_job", lambda *a: called.append(a) or "ran")
    assert ca.run("code_task", {"request": "write a snake game"}, "what's the weather?").startswith("Only write code")
    assert not called
    assert ca.run("code_task", {"request": "write a snake game"}, "Jarvis, write me a snake game in python") == "ran"


def _call(name: str, **args) -> dict:
    return {
        "id": f"call_{name}",
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(args)},
    }


def test_the_coder_loop_writes_a_file_then_finishes(tmp_path, monkeypatch) -> None:
    replies = [
        {"role": "assistant", "content": "", "tool_calls": [_call("write_file", path="main.py", content="print(2 + 2)\n")]},
        {"role": "assistant", "content": "", "tool_calls": [_call("run_command", command="python main.py")]},
        {"role": "assistant", "content": "", "tool_calls": [_call("finish", summary="Built main.py, run it with python main.py")]},
    ]
    seen = []

    def fake_chat(messages, tools=False, *, max_tokens=700):
        seen.append(([dict(m) for m in messages], tools, max_tokens))
        return replies.pop(0)

    monkeypatch.setattr(brain, "_chat", fake_chat)

    out = ca.run("code_task", {"request": "a script that prints 4", "folder": "adder"}, "write me a script that prints 4")

    project = tmp_path / "projects" / "adder"
    assert (project / "main.py").read_text(encoding="utf-8") == "print(2 + 2)\n"
    assert "Built main.py" in out
    assert str(project) in out
    # the coder model got the coder's own tools, not the assistant's
    assert seen[0][1] == ca.CODER_TOOLS
    assert seen[0][2] == 2000
    # and it saw the result of running the program
    tool_msgs = [m for m in seen[2][0] if m.get("role") == "tool"]
    assert "exit 0" in tool_msgs[-1]["content"] and "4" in tool_msgs[-1]["content"]


def test_the_loop_stops_after_max_steps(tmp_path, monkeypatch) -> None:
    calls = {"n": 0}

    def fake_chat(messages, tools=False, *, max_tokens=700):
        calls["n"] += 1
        return {"role": "assistant", "content": "", "tool_calls": [_call("list_files")]}

    monkeypatch.setattr(brain, "_chat", fake_chat)
    out = ca.run("code_task", {"request": "something", "folder": "loop"}, "write code for something")
    assert calls["n"] == ca.MAX_STEPS
    assert "Stopped after" in out


def test_a_plain_text_answer_ends_the_loop(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(brain, "_chat", lambda *a, **k: {"role": "assistant", "content": "I cannot do that."})
    out = ca.run("code_task", {"request": "something", "folder": "plain"}, "write code for something")
    assert out == "I cannot do that."


def test_tool_calls_written_as_text_are_used(tmp_path, monkeypatch) -> None:
    """A small local model (Qwen) writes the call as text, not a structured call."""
    replies = [
        {
            "role": "assistant",
            "content": '<tool_call>{"name": "write_file", "arguments": {"path": "a.py", "content": "print(7 * 6)\\n"}}</tool_call>',
        },
        {"role": "assistant", "content": '<tool_call>{"name": "run_command", "arguments": {"command": "python a.py"}}</tool_call>'},
        {"role": "assistant", "content": '<tool_call>{"name": "finish", "arguments": {"summary": "Made a.py"}}</tool_call>'},
    ]
    monkeypatch.setattr(brain, "_chat", lambda *a, **k: replies.pop(0))
    out = ca.run("code_task", {"request": "print 42", "folder": "textcalls"}, "write code that prints 42")
    project = tmp_path / "projects" / "textcalls"
    assert (project / "a.py").read_text(encoding="utf-8") == "print(7 * 6)\n"
    assert "Made a.py" in out


def test_a_fenced_json_call_is_used(tmp_path, monkeypatch) -> None:
    """A small model that wraps its call in ```json ... ``` still gets a turn."""
    replies = [
        {"role": "assistant", "content": '```json\n{"name": "write_file", "arguments": {"path": "b.py", "content": "print(1)\\n"}}\n```'},
        {"role": "assistant", "content": '```json\n{"name": "finish", "arguments": {"summary": "Made b.py"}}\n```'},
    ]
    monkeypatch.setattr(brain, "_chat", lambda *a, **k: replies.pop(0))
    out = ca.run("code_task", {"request": "print 1", "folder": "fenced"}, "write code that prints 1")
    assert (tmp_path / "projects" / "fenced" / "b.py").read_text(encoding="utf-8") == "print(1)\n"
    assert "Made b.py" in out


def test_several_bare_json_calls_in_a_row_and_absolute_paths(tmp_path, monkeypatch) -> None:
    """Qwen-0.5B wrote five bare JSON objects in one fence, with the folder's
    absolute path in 'path'. All of them should run, inside the folder."""
    folder = tmp_path / "projects" / "multi"
    folder.mkdir(parents=True)
    blob = "\n".join(
        [
            '{"name": "write_file", "arguments": {"path": "%s", "content": "print(3 * 14)\\n"}}' % (folder / "m.py"),
            '{"name": "run_command", "arguments": {"command": "python m.py"}}',
            '{"name": "finish", "arguments": {"summary": "Made m.py"}}',
        ]
    )
    monkeypatch.setattr(brain, "_chat", lambda *a, **k: {"role": "assistant", "content": "```json\n" + blob + "\n```"})
    out = ca.run("code_task", {"request": "print 42", "folder": "multi"}, "write code that prints 42")
    assert (folder / "m.py").read_text(encoding="utf-8") == "print(3 * 14)\n"
    assert "Made m.py" in out


def test_an_absolute_path_outside_the_folder_is_still_refused(tmp_path) -> None:
    folder = tmp_path / "proj"
    folder.mkdir()
    assert ca._safe_path(folder, str(tmp_path / "elsewhere.py")) is None
    assert ca._safe_path(folder, str(folder / "ok.py")) == (folder / "ok.py").resolve()
