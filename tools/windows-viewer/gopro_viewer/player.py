"""libVLC player for the raw UDP MPEG-TS preview, rendering into a native window handle."""
from __future__ import annotations

import ctypes
import os
import sys
import threading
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
        self._media = None
        self.on_error: Optional[Callable[[str], None]] = None
        # The picture is handed to the app as raw frames (so the app can flip it when painting) instead of
        # being drawn by libVLC into a window. on_frame(width, height, bytes_BGRA) runs on a VLC thread.
        self.on_frame: Optional[Callable[[int, int, bytes], None]] = None
        self._buf = None
        # Local recording: the incoming MPEG-TS is copied to a file by libVLC's stream output (no re-encoding).
        # libVLC 3 has no record call, so starting or stopping a recording restarts playback (about 1 to 2 s glitch).
        self._last_play: Optional[tuple[int, int, str]] = None
        self._rec_base: Optional[str] = None
        self._rec_part = 0
        self._rec_used = False
        self.rec_file: str = ""
        self._w = self._h = 0
        self._buf_lock = threading.Lock()
        self._player = self._instance.media_player_new()
        self._player.event_manager().event_attach(self._vlc.EventType.MediaPlayerEncounteredError, self._on_error)
        self._install_video_callbacks()

    def _install_video_callbacks(self) -> None:
        vlc = self._vlc
        c_uint_p = ctypes.POINTER(ctypes.c_uint)

        # python-vlc types "chroma" as c_char_p, which ctypes copies, so writes to it never reach VLC.
        # Use a raw pointer instead and cast to the type libVLC's wrapper expects.
        fmt_t = ctypes.CFUNCTYPE(ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p,
                                 c_uint_p, c_uint_p, c_uint_p, c_uint_p)

        @fmt_t
        def setup(opaque, chroma, width, height, pitches, lines):
            try:
                w, h = int(width[0]), int(height[0])
                if w > 1280:                       # keep the copy per frame small; VLC scales for us
                    h = h * 1280 // w
                    w = 1280
                ctypes.memmove(chroma, b"RV32", 4)
                width[0], height[0] = w, h
                pitches[0], lines[0] = w * 4, h
                with self._buf_lock:
                    self._w, self._h = w, h
                    self._buf = ctypes.create_string_buffer(w * h * 4)
                log("PLAYER", f"video format {w}x{h}")
                return 1
            except Exception as e:  # noqa: BLE001
                log("PLAYER", f"video format setup failed: {e}")
                return 0

        @vlc.CallbackDecorators.VideoLockCb
        def lock(opaque, planes):
            planes[0] = ctypes.cast(self._buf, ctypes.c_void_p)
            return None

        @vlc.CallbackDecorators.VideoDisplayCb
        def display(opaque, picture):
            fn = self.on_frame
            if fn is None or self._buf is None:
                return
            try:
                fn(self._w, self._h, bytes(self._buf.raw))
            except Exception:
                pass

        self._cb = (setup, lock, display)          # keep alive
        self._player.video_set_format_callbacks(ctypes.cast(setup, vlc.CallbackDecorators.VideoFormatCb), None)
        self._player.video_set_callbacks(lock, None, display, None)

    def _on_error(self, _event) -> None:
        log("PLAYER", "libVLC reported an error")
        if self.on_error:
            self.on_error("libVLC error")

    @property
    def recording(self) -> bool:
        return self._rec_base is not None

    def _segment_path(self) -> str:
        """First file is rec_X.ts; if the session restarts while recording, the next one is rec_X_part2.ts, and so on."""
        if self._rec_part == 0:
            return self._rec_base
        root, ext = os.path.splitext(self._rec_base)
        return f"{root}_part{self._rec_part + 1}{ext}"

    def start_recording(self, path: str) -> bool:
        """Copy the incoming stream to `path` (.ts). Restarts playback if a stream is playing."""
        if self.recording:
            return True
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self._rec_base, self._rec_part, self._rec_used = path, 0, False
        if self._last_play is not None and self._media is not None:
            self._play(*self._last_play)
        return True

    def stop_recording(self, restart: bool = True) -> str:
        """Stop copying. Returns the last file written ('' if none). Restarts playback so the file is closed."""
        if not self.recording:
            return ""
        last = self.rec_file
        self._rec_base = None
        self.rec_file = ""
        if restart and self._last_play is not None and self._media is not None:
            self._play(*self._last_play)
        return last

    def play(self, udp_port: int, latency_ms: int, extra: str = "") -> None:
        self._play(udp_port, latency_ms, extra)

    def _play(self, udp_port: int, latency_ms: int, extra: str = "") -> None:
        self._last_play = (udp_port, latency_ms, extra)
        self.stop()
        url = f"udp://@:{udp_port}"
        m = self._instance.media_new(url)
        # Known-good set (worked on the real camera, about 2.5 s delay at 300 ms). Anything else is opt-in
        # through Settings > Extra VLC options, so experiments cannot break the default.
        opts = [f":network-caching={latency_ms}", ":clock-jitter=0", ":clock-synchro=0"]
        opts += [o for o in extra.split() if o.startswith(":")]
        if self.recording:
            if self._rec_used:
                self._rec_part += 1          # a new session while recording: start the next part file
            self._rec_used = True
            self.rec_file = self._segment_path()
            p = self.rec_file.replace("\\", "/").replace("'", "")
            opts.append(f":sout=#duplicate{{dst=display,dst=std{{access=file,mux=ts,dst='{p}'}}}}")
            log("PLAYER", f"recording to {self.rec_file}")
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
        self.on_frame = None
        self._rec_base = None
        self.stop()
        try:
            self._player.release()
            self._instance.release()
        except Exception:
            pass
