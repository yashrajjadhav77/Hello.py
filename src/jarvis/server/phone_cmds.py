"""Phone commands: the PC can ask the linked phone to do something.

The phone reaches the PC (Tailscale), not the other way round, so the PC leaves
the command in a small queue and the phone picks it up on its next check-in
(every few seconds while the app is open). The phone runs it with the instant
commands it already has — flashlight, volume, an alarm, a timer, open an app,
next song, battery, call — and reports the result back.
"""

from __future__ import annotations

import threading
import time
import uuid
from collections import deque
from typing import Any

from jarvis import phone_link

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "phone_cmd",
            "description": (
                "Send one instant command to the user's linked phone: 'flashlight on', "
                "'volume 40', 'set an alarm for 7:30 am', 'set a timer for 10 minutes', "
                "'open WhatsApp', 'next song', 'what's my battery', 'call 98765 43210'. "
                "The phone runs it when it next checks in (a few seconds). Use it only "
                "when the user asks for something on their phone."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The phone command, in the phone's own words.",
                    }
                },
                "required": ["command"],
            },
        },
    },
]
NAMES = {t["function"]["name"] for t in TOOLS}

_LOCK = threading.Lock()
_PENDING: deque[dict[str, Any]] = deque(maxlen=20)
_RESULTS: dict[str, str] = {}
_LIMIT = 50


def queue_command(command: str) -> dict[str, Any]:
    with _LOCK:
        item = {"id": uuid.uuid4().hex[:12], "command": command, "at": time.time()}
        _PENDING.append(item)
        return item


def take_pending() -> list[dict[str, Any]]:
    """The phone's check-in: hand over the queued commands (once)."""
    with _LOCK:
        out = list(_PENDING)
        _PENDING.clear()
        return out


def report(cmd_id: str, result: str) -> None:
    with _LOCK:
        _RESULTS[cmd_id] = result[:300]
        while len(_RESULTS) > _LIMIT:
            _RESULTS.pop(next(iter(_RESULTS)))


def last_result(cmd_id: str) -> str:
    with _LOCK:
        return _RESULTS.get(cmd_id, "")


def run(name: str, args: dict[str, Any], said: str) -> str:
    if name not in NAMES:
        raise KeyError(name)
    command = str(args.get("command") or "").strip()
    if not command:
        return "Say what the phone should do."
    if not phone_link.paired():
        return "No phone is linked. Pair it from Settings > Phone first."
    queue_command(command)
    return f"Sent to your phone: {command}. It runs the next time the phone checks in."
