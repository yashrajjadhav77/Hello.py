"""Coding agent: Jarvis writes, runs and fixes code in a project folder.

The brain calls the ``code_task`` tool with what the user asked for. A coder
model then works step by step in one folder (default: ``~/.jarvis/projects/<name>``)
with five small tools: write_file, read_file, list_files, run_command and
finish. It can write several files, run the program, read the error, fix it,
and then say what it built.

Safety:
- Every path stays inside the project folder: no "..", no absolute paths.
- Only the user's own words start a job (``said``), so a web page, an email or
  a document cannot make it write code.
- Commands run in the project folder with a timeout, and only with the
  programs a code job needs (python, node, npm, ...): no shell, no pipes or
  redirects, no deleting or system tools.
- One job at a time; the loop stops after MAX_STEPS.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
from pathlib import Path
from typing import Any

from jarvis.core.paths import get_config_dir

MAX_STEPS = 12
RUN_TIMEOUT_S = 60
OUTPUT_CHARS = 3000
MAX_FILE_BYTES = 200_000
LIST_LIMIT = 60

# The user's own words must ask for code (prompt-injection guard, like the
# clipboard and reminder tools).
_ASKED = re.compile(
    r"\b(code|coding|program|script|app|website|web ?page|function|class|"
    r"python|javascript|typescript|html|css|sql|bash|game|bot|api|bug|fix|"
    r"build|make|write|create|develop|implement)\b",
    re.I,
)

# Programs the coder may run, by name. No shells, no deleting, no system tools.
_RUNNABLE = {
    "python",
    "python3",
    "py",
    "node",
    "npm",
    "npx",
    "pip",
    "pip3",
    "pytest",
    "tsc",
    "deno",
    "bun",
    "go",
    "cargo",
    "javac",
    "java",
}
# Shell syntax that must never reach run_command (it takes one plain program).
_SHELL = re.compile(r"[;&|`<>]|\$\(")

SYSTEM = """You are Jarvis's coding agent. Work only in this folder:
{folder}

Build what the user asked for, one small step at a time, with the tools:
write_file, read_file, list_files, run_command and finish.

Rules:
- Write complete, working files: no placeholders, no "... rest of the code".
- Paths are relative to the folder. Never write outside it.
- Run the program (or its tests) with run_command, read the output and fix
  what fails. Prefer "python <file>.py" or "node <file>.js".
- Keep it small and working before making it bigger.
- When it works, call finish with one short sentence: what you built and how
  to run it.
- If the request is unclear, make a reasonable choice and say what you chose.
- Always answer with a tool call, never with prose or a code block. If you
  cannot make a structured call, write it as text in exactly this form:
  <tool_call>{"name": "write_file", "arguments": {"path": "a.py", "content": "..."}}</tool_call>
  The tools are: write_file(path, content), read_file(path), list_files(),
  run_command(command), finish(summary).
"""

CODER_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Create or replace a file in the project folder. Give the whole file content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path relative to the project folder, e.g. index.html or src/app.py",
                    },
                    "content": {"type": "string", "description": "The complete file content"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a file in the project folder.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List the files in the project folder.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": (
                "Run one program in the project folder and get its output, e.g. "
                "'python main.py' or 'node app.js'. No shell: no pipes, no redirects, no deleting."
            ),
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "finish",
            "description": "Say the job is done: one short sentence on what was built and how to run it.",
            "parameters": {
                "type": "object",
                "properties": {"summary": {"type": "string"}},
                "required": ["summary"],
            },
        },
    },
]

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "code_task",
            "description": (
                "Write code for the user: builds, runs and fixes a small program, "
                "script, app or website in its own project folder (under "
                "~/.jarvis/projects), then says what it made and how to run it. "
                "Use it whenever the user asks you to code, build or fix something. "
                "Put everything they want in 'request'."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "request": {
                        "type": "string",
                        "description": (
                            "The whole thing to build, in the user's words: what it "
                            "should do, the language if they named one, and any details."
                        ),
                    },
                    "folder": {
                        "type": "string",
                        "description": (
                            "Optional name for the project folder, e.g. 'todo app'. "
                            "Leave empty to name it after the request."
                        ),
                    },
                },
                "required": ["request"],
            },
        },
    },
]

NAMES = {t["function"]["name"] for t in TOOLS}


def _projects_dir() -> Path:
    return get_config_dir() / "projects"


def _slug(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")[:40]
    return slug or "project"


def _folder(name: str) -> Path:
    """The project folder: always a new-or-existing folder under ~/.jarvis/projects."""
    folder = _projects_dir() / _slug(name)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _safe_path(folder: Path, rel: str) -> Path | None:
    """A path inside the folder, or None for anything that tries to leave it.

    A relative path is joined to the folder. An absolute path is accepted only
    when it already points inside the folder (models often echo the folder path).
    """
    rel = (rel or "").strip().replace("\\", "/")
    if not rel or rel.startswith("~") or ".." in rel.split("/"):
        return None
    if ":" in rel and not os.path.isabs(rel):
        return None  # a Windows drive letter on another platform
    path = (Path(rel) if os.path.isabs(rel) else folder / rel).resolve()
    try:
        path.relative_to(folder.resolve())
    except ValueError:
        return None
    return path


def _run_command(folder: Path, command: str) -> str:
    command = (command or "").strip()
    if not command:
        return "No command given."
    if _SHELL.search(command):
        return "Refused: run one program, without pipes, redirects or ';'."
    try:
        parts = shlex.split(command, posix=(os.name != "nt"))
    except ValueError:
        return "Refused: the command could not be read."
    if not parts:
        return "No command given."
    prog = os.path.basename(parts[0]).lower()
    if prog.endswith(".exe"):
        prog = prog[:-4]
    if prog not in _RUNNABLE:
        return f"Refused: {prog or 'that'} is not a program a code job may run."
    for arg in parts[1:]:
        if arg.startswith("/") or ".." in arg or (len(arg) > 1 and arg[1] == ":"):
            return "Refused: arguments must stay inside the project folder."
    try:
        done = subprocess.run(
            parts,
            cwd=folder,
            capture_output=True,
            text=True,
            timeout=RUN_TIMEOUT_S,
        )
    except subprocess.TimeoutExpired:
        return f"Timed out after {RUN_TIMEOUT_S} s."
    except OSError as exc:
        return f"Could not run {prog}: {exc}"
    out = ((done.stdout or "") + (done.stderr or "")).strip()
    if len(out) > OUTPUT_CHARS:
        out = out[-OUTPUT_CHARS:]
    return f"exit {done.returncode}\n{out}" if out else f"exit {done.returncode}"


def _exec(folder: Path, name: str, args: dict[str, Any]) -> str:
    """Run one tool of the coder model and return what it sees."""
    if name == "write_file":
        path = _safe_path(folder, str(args.get("path", "")))
        if path is None:
            return "Refused: the path must stay inside the project folder."
        content = str(args.get("content", ""))
        if len(content) > MAX_FILE_BYTES:
            return f"Refused: the file is bigger than {MAX_FILE_BYTES} characters."
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return f"Wrote {path.relative_to(folder.resolve())} ({len(content)} characters)."
    if name == "read_file":
        path = _safe_path(folder, str(args.get("path", "")))
        if path is None or not path.is_file():
            return "No such file in the project folder."
        text = path.read_text(encoding="utf-8", errors="replace")
        return text[:MAX_FILE_BYTES] if text else "(empty file)"
    if name == "list_files":
        files = sorted(
            str(p.relative_to(folder.resolve()))
            for p in folder.rglob("*")
            if p.is_file() and ".git" not in p.parts
        )
        if not files:
            return "(the project folder is empty)"
        extra = f"\n... and {len(files) - LIST_LIMIT} more" if len(files) > LIST_LIMIT else ""
        return "\n".join(files[:LIST_LIMIT]) + extra
    if name == "run_command":
        return _run_command(folder, str(args.get("command", "")))
    return f"Unknown tool: {name}"


_TOOL_CALL_JSON = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.S)


def _as_call(name: str, args: Any, i: int = 0) -> dict[str, Any] | None:
    if not name:
        return None
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            args = {}
    return {
        "id": f"text-call-{i}",
        "type": "function",
        "function": {
            "name": str(name),
            "arguments": json.dumps(args if isinstance(args, dict) else {}),
        },
    }


def _text_calls(content: str) -> list[dict[str, Any]]:
    """Tool calls a model wrote as text instead of structured calls.

    Small local models (Qwen and friends) answer with
    <tool_call>{"name": "write_file", "arguments": {...}}</tool_call>, or with the
    JSON bare. Same tools, same guards as a structured call.
    """
    calls = []
    for i, raw in enumerate(_TOOL_CALL_JSON.findall(content or "")):
        try:
            obj = json.loads(raw)
        except ValueError:
            continue
        if isinstance(obj, dict):
            call = _as_call(obj.get("name") or "", obj.get("arguments") or obj.get("parameters"), i)
            if call:
                calls.append(call)
    if calls:
        return calls
    text = (content or "").strip()
    # ```json ... ``` fenced blocks are common from small models
    fence = re.fullmatch(r"```[a-zA-Z]*\s*(.*?)\s*```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    # one or more bare JSON objects, one after another (a small model often
    # writes several calls in a row without the <tool_call> tags)
    dec = json.JSONDecoder()
    pos = 0
    while pos < len(text):
        start = text.find("{", pos)
        if start < 0:
            break
        try:
            obj, end = dec.raw_decode(text, start)
        except ValueError:
            pos = start + 1
            continue
        pos = end
        if isinstance(obj, dict) and obj.get("name"):
            call = _as_call(obj["name"], obj.get("arguments") or obj.get("parameters"), len(calls))
            if call:
                calls.append(call)
    if calls:
        return calls
    from jarvis.server import jarvis_brain as brain

    return brain._text_tool_calls(content or "")


def _run_job(folder: Path, request: str) -> str:
    """The coder loop: ask the model, run its tools, repeat until finish."""
    from jarvis.server import jarvis_brain as brain

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM.replace("{folder}", str(folder))},
        {"role": "user", "content": request},
    ]
    for _ in range(MAX_STEPS):
        try:
            msg = brain._chat(messages, tools=CODER_TOOLS, max_tokens=2000)
        except Exception as exc:  # no model answered; the job stops, files stay
            return f"The coder model failed: {exc}"
        messages.append(msg)
        calls = msg.get("tool_calls") or _text_calls(str(msg.get("content") or ""))
        if not calls:
            text = str(msg.get("content") or "").strip()
            return text or "The coder model gave no answer."
        done = ""
        for call in calls:
            fn = call.get("function") or {}
            name = str(fn.get("name") or "")
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except ValueError:
                args = {}
            if name == "finish":
                done = str((args or {}).get("summary") or "Done.")
                result = "ok"
            else:
                result = _exec(folder, name, args if isinstance(args, dict) else {})
            messages.append(
                {"role": "tool", "tool_call_id": str(call.get("id") or ""), "content": result}
            )
        if done:
            return f"{done} (files in {folder})"
    return f"Stopped after {MAX_STEPS} steps. Files are in {folder}."


def run(name: str, args: dict[str, Any], said: str) -> str:
    """The brain's entry point (same interface as the other tool modules)."""
    if name not in NAMES:
        raise KeyError(name)
    request = str(args.get("request") or "").strip()
    if not request:
        return "Tell me what to build or fix."
    if not _ASKED.search(said or ""):
        return "Only write code when the user's own message asks for it."
    folder = _folder(str(args.get("folder") or request))
    return _run_job(folder, request)
