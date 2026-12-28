"""Ambient presence: Jarvis keeps watching in the background and speaks up
without being asked.

On by default. A small loop checks a few cheap things every minute and, when
something matters, pushes an ambient event to the HUD (which speaks it) and to
Telegram:

- battery low (20% or less, not charging)
- disk almost full (90% or more used)
- memory nearly full (92% or more used)
- a calendar event starting within 15 minutes

Quiet hours (22:00-07:00 by default) hold everything except a low battery.
Each watcher fires at most once an hour, so it never nags. ``ambient off``
stops the whole loop.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from datetime import datetime, timedelta
from typing import Any

from jarvis.core.paths import get_config_dir

logger = logging.getLogger(__name__)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "ambient",
            "description": (
                "Ambient presence: Jarvis watches in the background (battery, disk, "
                "memory, an upcoming calendar event) and speaks up by itself when "
                "something matters. action=on, action=off, action=status."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["on", "off", "status"]}
                },
                "required": ["action"],
            },
        },
    },
]
NAMES = {t["function"]["name"] for t in TOOLS}

DEFAULTS: dict[str, Any] = {"on": True, "quiet_start": 22, "quiet_end": 7}
_COOLDOWN_S = 3600
_LAST: dict[str, float] = {}
_started = {"on": False}
_LOCK = threading.Lock()


def settings() -> dict[str, Any]:
    try:
        return {**DEFAULTS, **json.loads((get_config_dir() / "ambient.json").read_text(encoding="utf-8"))}
    except Exception:
        return dict(DEFAULTS)


def _save(**changes: Any) -> None:
    cfg = settings()
    cfg.update(changes)
    f = get_config_dir() / "ambient.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(cfg), encoding="utf-8")


def enabled() -> bool:
    return bool(settings().get("on", True))


def _quiet(now: datetime | None = None) -> bool:
    now = now or datetime.now()
    start = int(settings().get("quiet_start", 22))
    end = int(settings().get("quiet_end", 7))
    hour = now.hour
    return (start <= hour or hour < end) if start > end else (start <= hour < end)


def _fire(kind: str, text: str, urgent: bool = False) -> bool:
    """Push one ambient message (HUD + Telegram). False when held back."""
    with _LOCK:
        now = time.time()
        if not urgent and _quiet():
            return False
        if now - _LAST.get(kind, 0.0) < _COOLDOWN_S:
            return False
        _LAST[kind] = now
    from jarvis.server import assistant_tools

    assistant_tools.push_event("ambient", text)
    try:
        assistant_tools._telegram(f"🔔 {text}")
    except Exception:
        logger.debug("ambient telegram failed", exc_info=True)
    return True


# -- watchers ---------------------------------------------------------------------


def _check_battery() -> None:
    try:
        import psutil

        b = psutil.sensors_battery()
        if b is None or b.power_plugged or b.percent is None:
            return
        if b.percent <= 20:
            _fire("battery", f"Battery is at {int(b.percent)}%. Plug in.", urgent=True)
    except Exception:
        pass


def _check_disk() -> None:
    try:
        import psutil

        root = os.path.abspath(os.sep)
        d = psutil.disk_usage(root)
        if d.percent >= 90:
            _fire("disk", f"Disk is {d.percent:.0f}% full. Space is running out.")
    except Exception:
        pass


def _check_memory() -> None:
    try:
        import psutil

        m = psutil.virtual_memory()
        if m.percent >= 92:
            _fire("memory", f"Memory is {m.percent:.0f}% used.")
    except Exception:
        pass


def _check_calendar() -> None:
    try:
        import recurring_ical_events

        from jarvis.server import assistant_tools as at

        now = datetime.now().astimezone()
        cal = at._calendar()
        for ev in recurring_ical_events.of(cal).between(now, now + timedelta(minutes=15)):
            start = ev.get("DTSTART").dt
            if isinstance(start, datetime):
                mins = max(0, int((start.astimezone() - now).total_seconds() // 60))
                title = str(ev.get("SUMMARY", "(no title)"))[:80]
                _fire("calendar", f"Coming up in {mins} min: {title}", urgent=True)
                return
    except Exception:
        pass


_WATCHERS = (_check_battery, _check_disk, _check_memory, _check_calendar)


def tick() -> None:
    """One pass over the watchers (also used by the tests)."""
    if not enabled():
        return
    for check in _WATCHERS:
        try:
            check()
        except Exception:
            logger.debug("ambient watcher failed", exc_info=True)


def _loop() -> None:
    while True:
        try:
            tick()
        except Exception:
            logger.warning("ambient loop error", exc_info=True)
        time.sleep(60)


def start() -> None:
    """Start the ambient loop once (called at server start-up)."""
    if _started["on"]:
        return
    _started["on"] = True
    threading.Thread(target=_loop, name="jarvis-ambient", daemon=True).start()


def run(name: str, args: dict[str, Any], said: str) -> str:
    action = str(args.get("action") or "").strip().lower()
    if action == "on":
        _save(on=True)
        start()
        return "Ambient presence is on: I will speak up when something matters."
    if action == "off":
        _save(on=False)
        return "Ambient presence is off."
    if action == "status":
        return "Ambient presence is on." if enabled() else "Ambient presence is off."
    return "Say on, off or status."
