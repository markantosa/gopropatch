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

    def version(self) -> str:
        return self._get(f"http://{self.ip}:{self.port}/gopro/version")

    def start(self, udp_port: int) -> str:
        return self._get(self._url(f"stream/start?port={udp_port}"))

    def stop(self) -> str:
        return self._get(self._url("stream/stop"))

    def keep_alive(self) -> str:
        return self._get(self._url("keep_alive"), quiet=True)
