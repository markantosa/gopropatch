"""In-memory timestamped event log with export, as in the Android app."""
from __future__ import annotations

import threading
import time
from collections import deque
from typing import Callable

_lock = threading.Lock()
_events: "deque[str]" = deque(maxlen=20000)
_listeners: list[Callable[[str], None]] = []
_t0 = time.time()


def log(tag: str, msg: str) -> None:
    line = f"{time.strftime('%H:%M:%S')} [{tag}] {msg}"
    with _lock:
        _events.append(line)
        listeners = list(_listeners)
    for fn in listeners:
        try:
            fn(line)
        except Exception:
            pass


def on_line(fn: Callable[[str], None]) -> None:
    _listeners.append(fn)


def dump() -> str:
    with _lock:
        return "\n".join(_events) + "\n"


def export(path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(dump())
