"""Jarvis's look: the orb, or the humanoid 3D hologram (Sentinel mode).

The choice is saved here; the Jarvis window reads it and draws the hologram in place of
the orb. The desktop app reports its voice state so the hologram also reacts to
wake-word conversations.
"""

from __future__ import annotations

import json
import time
from typing import Any

from jarvis.core.paths import get_config_dir

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "sentinel_mode",
            "description": (
                "Switch Jarvis's look between the humanoid 3D hologram (Sentinel "
                "mode; also called humanoid, human version, hologram, avatar) and "
                "the usual orb. on=true shows the humanoid, on=false the orb."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "on": {"type": "boolean"},
                    "look": {"type": "string", "enum": ["orb", "humanoid", "holo"]},
                },
            },
        },
    },
]
NAMES = {t["function"]["name"] for t in TOOLS}

_FILE = get_config_dir() / "jarvis-look.json"
_presence = {"state": "idle", "at": 0.0}


def look() -> str:
    try:
        return json.loads(_FILE.read_text())["look"]
    except Exception:
        return "orb"


def set_look(value: str) -> None:
    _FILE.parent.mkdir(parents=True, exist_ok=True)
    _FILE.write_text(json.dumps({"look": value}))


def set_presence(state: str) -> None:
    _presence.update(state=state, at=time.time())


def last_presence() -> dict[str, Any]:
    """The desktop app's last report and how old it is. Stale is not news: a state from
    ten minutes ago says nothing about the microphone now, so the age comes with it."""
    return {
        "state": _presence["state"],
        "at": _presence["at"],
        "age": time.time() - _presence["at"],
    }


def presence() -> dict[str, Any]:
    # A desktop app that stopped reporting is treated as idle.
    fresh = time.time() - _presence["at"] < 120
    return {"state": _presence["state"] if fresh else "idle", "look": look()}


LOOKS = ("orb", "humanoid", "holo")
_SAID = {
    "orb": "Back to the orb.",
    "humanoid": "Switching to my humanoid form.",
    "holo": "Switching to my holographic form.",
}


def run(name: str, args: dict[str, Any], said: str) -> str:
    look = str(args.get("look") or "").strip().lower()
    if look in LOOKS:
        set_look(look)
        return _SAID[look]
    on = args.get("on") is not False
    set_look("humanoid" if on else "orb")
    return _SAID["humanoid" if on else "orb"]
