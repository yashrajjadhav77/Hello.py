"""Scheduled automations: at a set time Jarvis does something on its own.

“Every weekday at 8, read me the headlines” is an automation: a time, the days it
runs, and a prompt. A small loop checks once a minute; when one is due it asks
the brain (same model) and pushes the answer as an event — the HUD speaks it and
Telegram gets it.

Stored in ~/.jarvis/automations.json.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
import uuid
from datetime import datetime
from typing import Any

from jarvis.core.paths import get_config_dir

logger = logging.getLogger(__name__)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "automation",
            "description": (
                "Schedule something Jarvis does by itself at a time, every day or on chosen "
                "days: 'every weekday at 8, read me the headlines'. action=add makes one "
                "(give at, days and prompt), action=list shows them, action=remove deletes one (give id)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["add", "list", "remove"]},
                    "at": {"type": "string", "description": "24-hour time, HH:MM"},
                    "days": {
                        "type": "string",
                        "description": "daily, weekdays, weekends, or a list like mon,tue,wed",
                    },
                    "prompt": {
                        "type": "string",
                        "description": "What to say or do at that time, e.g. 'read me the headlines'",
                    },
                    "id": {"type": "string", "description": "the id of the automation to remove"},
                },
                "required": ["action"],
            },
        },
    },
]
NAMES = {t["function"]["name"] for t in TOOLS}

_WEEK = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
_DAYS = {"daily": [0, 1, 2, 3, 4, 5, 6], "weekdays": [0, 1, 2, 3, 4], "weekends": [5, 6]}


def _file():
    return get_config_dir() / "automations.json"


def _load() -> list[dict[str, Any]]:
    try:
        items = json.loads(_file().read_text(encoding="utf-8"))
        return [a for a in items if isinstance(a, dict)]
    except (OSError, ValueError, TypeError):
        return []


def _save(items: list[dict[str, Any]]) -> None:
    _file().parent.mkdir(parents=True, exist_ok=True)
    _file().write_text(json.dumps(items, indent=1), encoding="utf-8")


def _parse_at(raw: str) -> tuple[int, int] | None:
    m = re.fullmatch(r"\s*(\d{1,2})[:.](\d{2})\s*(am|pm)?\s*", (raw or "").lower())
    if not m:
        return None
    h, mi = int(m.group(1)), int(m.group(2))
    if m.group(3) == "pm" and h < 12:
        h += 12
    if m.group(3) == "am" and h == 12:
        h = 0
    if not (0 <= h <= 23 and 0 <= mi <= 59):
        return None
    return h, mi


def _parse_days(raw: str) -> list[int] | None:
    spec = (raw or "daily").strip().lower()
    if spec in _DAYS:
        return _DAYS[spec]
    out = [_WEEK[p[:3]] for p in re.split(r"[\s,]+", spec) if p[:3] in _WEEK]
    return sorted(set(out)) or None


def _describe(a: dict[str, Any]) -> str:
    days = a.get("days") or list(range(7))
    if days == list(range(7)):
        word = "every day"
    elif days == [0, 1, 2, 3, 4]:
        word = "weekdays"
    elif days == [5, 6]:
        word = "weekends"
    else:
        word = ",".join(n for n, d in _WEEK.items() if d in days)
    return f"{a.get('id')} · {a.get('at')} · {word} · {a.get('prompt')}"


def run(name: str, args: dict[str, Any], said: str) -> str:
    if name not in NAMES:
        raise KeyError(name)
    action = str(args.get("action") or "").strip().lower()
    items = _load()
    if action == "list":
        return "Automations:\n" + "\n".join(_describe(a) for a in items) if items else "No automations yet."
    if action == "add":
        at = _parse_at(str(args.get("at") or ""))
        if not at:
            return "Give the time as HH:MM (24-hour), e.g. 08:00."
        days = _parse_days(str(args.get("days") or "daily"))
        if not days:
            return "Say which days: daily, weekdays, weekends, or mon,tue,…"
        prompt = str(args.get("prompt") or "").strip()
        if not prompt:
            return "Say what to do at that time, e.g. 'read me the headlines'."
        item = {
            "id": uuid.uuid4().hex[:6],
            "at": f"{at[0]:02d}:{at[1]:02d}",
            "days": days,
            "prompt": prompt[:300],
            "last": "",
        }
        items.append(item)
        _save(items)
        return f"Automation {item['id']} set: {item['at']} · {_describe(item)}"
    if action == "remove":
        target = str(args.get("id") or "").strip()
        keep = [a for a in items if str(a.get("id")) != target]
        if len(keep) == len(items):
            return f"No automation with id {target}."
        _save(keep)
        return f"Automation {target} removed."
    return "Say add, list or remove."


def due(items: list[dict[str, Any]], now: datetime) -> list[dict[str, Any]]:
    """The automations that should run at this minute (pure: the tests use it)."""
    out = []
    for a in items:
        try:
            hh, mm = (int(x) for x in str(a.get("at", "")).split(":"))
        except ValueError:
            continue
        if (now.hour, now.minute) != (hh, mm):
            continue
        if now.weekday() not in (a.get("days") or []):
            continue
        if a.get("last") == now.strftime("%Y-%m-%d %H:%M"):
            continue
        out.append(a)
    return out


def _answer(prompt: str) -> str:
    from jarvis.server import jarvis_brain as brain

    msg = brain._chat(
        [
            {"role": "system", "content": "You are Jarvis. Reply in one to three short spoken sentences, no markdown."},
            {"role": "user", "content": prompt},
        ],
        tools=False,
        max_tokens=400,
    )
    return str(msg.get("content") or "").strip()


def _fire(a: dict[str, Any]) -> None:
    text = _answer(str(a.get("prompt") or ""))
    if not text:
        return
    from jarvis.server import assistant_tools

    assistant_tools.push_event("automation", text)
    try:
        assistant_tools._telegram(f"⏰ {text}")
    except Exception:
        logger.debug("automation telegram failed", exc_info=True)


def tick(now: datetime | None = None) -> None:
    """One pass: run whatever is due and mark it as done for this minute."""
    now = now or datetime.now()
    items = _load()
    due_now = due(items, now)
    if not due_now:
        return
    for a in due_now:
        a["last"] = now.strftime("%Y-%m-%d %H:%M")
        try:
            _fire(a)
        except Exception:
            logger.warning("automation %s failed", a.get("id"), exc_info=True)
    _save(items)


def _loop() -> None:
    while True:
        try:
            tick()
        except Exception:
            logger.warning("automation loop error", exc_info=True)
        time.sleep(20)


_started = {"on": False}


def start() -> None:
    if _started["on"]:
        return
    _started["on"] = True
    threading.Thread(target=_loop, name="jarvis-automations", daemon=True).start()
