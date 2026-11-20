"""libVLC player for the raw UDP MPEG-TS preview, rendering into a native window handle."""
from __future__ import annotations

import os
import sys
from typing import Callable, Optional

from .log import log


def _find_vlc_dir() -> Optional[str]:
    """Locate the VLC install (bundled next to the exe, or Program Files)."""
    base = getattr(sys, "_MEIPASS", None)
    candidates = [os.path.join(base, "vlc")] if base else []
    candidates += [r"C:\Program Files\VideoLAN\VLC", r"C:\Program Files (x86)\VideoLAN\VLC"]
    for c in candidates:
        if os.path.exists(os.path.join(c, "libvlc.dll")):
            return c
    return None


def _import_vlc():
    d = _find_vlc_dir()
    if d:
        os.environ.setdefault("PYTHON_VLC_LIB_PATH", os.path.join(d, "libvlc.dll"))
        os.environ.setdefault("PYTHON_VLC_MODULE_PATH", os.path.join(d, "plugins"))
        if hasattr(os, "add_dll_directory"):
            os.add_dll_directory(d)
    import vlc  # noqa: PLC0415 - must come after the environment is prepared
    return vlc


class VlcMissing(RuntimeError):
    pass


class VlcPlayer:
    def __init__(self) -> None:
        try:
            self._vlc = _import_vlc()
            self._instance = self._vlc.Instance("--no-video-title-show", "--quiet")
        except Exception as e:  # noqa: BLE001
            raise VlcMissing(
                "VLC (64-bit) is required. Install it from videolan.org, then start this app again."
            ) from e
        if self._instance is None:
            raise VlcMissing("VLC could not start. Install the 64-bit VLC from videolan.org.")
        self._player = self._instance.media_player_new()
        self._media = None
        self.on_error: Optional[Callable[[str], None]] = None
        ev = self._player.event_manager()
        ev.event_attach(self._vlc.EventType.MediaPlayerEncounteredError, self._on_error)

    def attach(self, hwnd: int) -> None:
        self._player.set_hwnd(hwnd)

    def _on_error(self, _event) -> None:
        log("PLAYER", "libVLC reported an error")
        if self.on_error:
            self.on_error("libVLC error")

    def play(self, udp_port: int, latency_ms: int, extra: str = "") -> None:
        self.stop()
        url = f"udp://@:{udp_port}"
        m = self._instance.media_new(url)
        # Known-good set (worked on the real camera, about 2.5 s delay at 300 ms). Anything else is opt-in
        # through Settings > Extra VLC options, so experiments cannot break the default.
        opts = [f":network-caching={latency_ms}", ":clock-jitter=0", ":clock-synchro=0"]
        opts += [o for o in extra.split() if o.startswith(":")]
        for opt in opts:
            m.add_option(opt)
        self._media = m
        self._player.set_media(m)
        log("PLAYER", f"play {url} options: {' '.join(opts)}")
        self._player.play()

    def stop(self) -> None:
        try:
            self._player.stop()
        except Exception:
            pass

    def stats(self) -> tuple[int, int]:
        """(frames displayed, frames lost) since play() started."""
        m = self._media
        if m is None:
            return 0, 0
        st = self._vlc.MediaStats()
        if m.get_stats(st):
            return int(st.displayed_pictures), int(st.lost_pictures)
        return 0, 0

    def detail(self) -> tuple[int, int]:
        """(bytes read from the network, corrupted + discontinuous transport-stream packets): link-loss counters."""
        m = self._media
        if m is None:
            return 0, 0
        st = self._vlc.MediaStats()
        if m.get_stats(st):
            return int(st.read_bytes), int(st.demux_corrupted) + int(st.demux_discontinuity)
        return 0, 0

    def snapshot(self, path: str) -> bool:
        return self._player.video_take_snapshot(0, path, 0, 0) == 0

    def release(self) -> None:
        self.stop()
        try:
            self._player.release()
            self._instance.release()
        except Exception:
            pass
