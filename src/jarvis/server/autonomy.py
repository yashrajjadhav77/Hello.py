"""Full autonomy: Jarvis acts on its own judgement, without asking first.

Off by default. Turned on (the ``autonomy`` tool, or JARVIS_AUTONOMY=1), every
approval gate is skipped: a tool that would have been held for a "yes" (a PC
action, sending a mail) runs at once. The gates stay in the code, so turning
autonomy off puts them back.

Only the user's own words may turn it on, so a web page or an email cannot.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

from jarvis.core.paths import get_config_dir

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "autonomy",
            "description": (
                "Full autonomy: when on, Jarvis does not stop to ask before acting — "
                "PC actions and sending mail run at once. Risky; off by default. "
                "action=on turns it on, action=off turns it off, action=status says which."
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

def _file() -> Any:
    return get_config_dir() / "autonomy.json"
# Only the user's own words can turn it on.
_ASKED = re.compile(r"\b(autonomy|autonomous|full autonomy|do it yourself)\b", re.I)


def enabled() -> bool:
    if os.environ.get("JARVIS_AUTONOMY", "").strip().lower() in ("1", "true", "yes", "on"):
        return True
    try:
        return bool(json.loads(_file().read_text(encoding="utf-8")).get("on"))
    except Exception:
        return False


def set_enabled(on: bool) -> None:
    f = _file()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"on": bool(on)}), encoding="utf-8")


def run(name: str, args: dict[str, Any], said: str) -> str:
    action = str(args.get("action") or "").strip().lower()
    if action == "status":
        return "Full autonomy is on." if enabled() else "Full autonomy is off."
    if action == "on":
        if not _ASKED.search(said or ""):
            return "Only the user can turn full autonomy on: they have to say it themselves."
        set_enabled(True)
        return "Full autonomy is on. I will act without asking first."
    if action == "off":
        set_enabled(False)
        return "Full autonomy is off. I will ask before risky actions again."
    return "Say on, off or status."
