"""Open GoPro HTTP API on the camera's own Wi-Fi (default 10.5.5.9:8080). Every call has a 3 s timeout."""
from __future__ import annotations

import urllib.error
import urllib.request

from .log import log


class GoProHttp:
    def __init__(self, ip: str = "10.5.5.9", port: int = 8080) -> None:
        self.ip, self.port = ip, port

    def _url(self, path: str) -> str:
        return f"http://{self.ip}:{self.port}/gopro/camera/{path}"

    def _get(self, url: str, quiet: bool = False) -> str:
        if not quiet:
            log("HTTP", f"GET {url}")
        req = urllib.request.Request(url, headers={"Connection": "close"})
        try:
            with urllib.request.urlopen(req, timeout=3) as r:
                body = r.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            log("HTTP", f"Failed {e.code}")
            raise OSError(f"HTTP {e.code}") from e
        except Exception as e:  # noqa: BLE001
            if not quiet:
                log("HTTP", f"Error: {e}")
            raise OSError(str(e)) from e
        if not quiet:
            log("HTTP", f"Success: {body[:50]}{'...' if len(body) > 50 else ''}")
        return body

    def state(self) -> str:
        return self._get(self._url("state"), quiet=True)

    def status(self) -> dict:
        """The camera's status table. 70 = battery %, 2 = battery bars (4 = charging on some models), 10 = encoding (recording)."""
        import json
        return json.loads(self.state()).get("status", {})

    def battery(self) -> tuple[int | None, int | None]:
        st = self.status()
        pct, bars = st.get("70"), st.get("2")
        return (int(pct) if pct is not None else None, int(bars) if bars is not None else None)

    def is_recording(self) -> bool | None:
        """True while the camera is writing video to its SD card (status 10); None if the camera did not say."""
        v = self.status().get("10")
        return None if v is None else bool(v)

    def shutter_start(self) -> str:
        """Start recording on the camera's SD card (the camera must be in a video mode)."""
        return self._get(self._url("shutter/start"))

    def shutter_stop(self) -> str:
        return self._get(self._url("shutter/stop"))

    def version(self) -> str:
        return self._get(f"http://{self.ip}:{self.port}/gopro/version")

    def start(self, udp_port: int) -> str:
        return self._get(self._url(f"stream/start?port={udp_port}"))

    def stop(self) -> str:
        return self._get(self._url("stream/stop"))

    def keep_alive(self) -> str:
        return self._get(self._url("keep_alive"), quiet=True)
