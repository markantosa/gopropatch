"""Settings stored as JSON in %APPDATA%\\GoProViewer. The camera Wi-Fi password is saved in plain text there."""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields


def settings_dir() -> str:
    d = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "GoProViewer")
    os.makedirs(d, exist_ok=True)
    return d


@dataclass
class Settings:
    camera_ip: str = "10.5.5.9"
    http_port: int = 8080
    udp_port: int = 8554          # also the port OBS can read: udp://@:8554
    latency_ms: int = 300         # VLC network-caching
    extra_vlc: str = ""           # extra libVLC media options, e.g. ":no-audio :avcodec-fast" (experimental)
    manual_wifi: bool = False     # True: user joins the camera's Wi-Fi in Windows, no BLE
    show_stats: bool = True
    flip_h: bool = False          # mirror the picture left-right
    flip_v: bool = False          # turn the picture upside down
    ssid: str = ""
    password: str = ""
    ble_address: str = ""

    @classmethod
    def load(cls) -> "Settings":
        try:
            with open(os.path.join(settings_dir(), "settings.json"), encoding="utf-8") as f:
                raw = json.load(f)
            names = {f.name for f in fields(cls)}
            return cls(**{k: v for k, v in raw.items() if k in names})
        except (OSError, ValueError, TypeError):
            return cls()

    def save(self) -> None:
        with open(os.path.join(settings_dir(), "settings.json"), "w", encoding="utf-8") as f:
            json.dump(asdict(self), f, indent=1)
