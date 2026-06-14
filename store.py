"""Dead-simple per-caller conversation memory, saved to a JSON file.

Keyed by the caller's phone number. Good enough for the first customer;
swap for SQLite/Postgres when you have more volume.
"""

import json
from pathlib import Path

DB = Path(__file__).parent / "conversations.json"


def _load() -> dict:
    if DB.exists():
        return json.loads(DB.read_text())
    return {}


def _save(data: dict) -> None:
    DB.write_text(json.dumps(data, indent=2))


def reset(caller: str) -> None:
    """Start a fresh conversation for this caller (new missed call)."""
    data = _load()
    data[caller] = {"messages": [], "done": False}
    _save(data)


def append(caller: str, role: str, content: str) -> None:
    data = _load()
    convo = data.setdefault(caller, {"messages": [], "done": False})
    convo["messages"].append({"role": role, "content": content})
    _save(data)


def history(caller: str) -> list[dict]:
    return _load().get(caller, {}).get("messages", [])


def is_done(caller: str) -> bool:
    return _load().get(caller, {}).get("done", False)


def mark_done(caller: str) -> None:
    data = _load()
    if caller in data:
        data[caller]["done"] = True
        _save(data)
