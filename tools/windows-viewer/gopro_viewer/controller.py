"""Stream state machine: network, camera wake-up, stream start, keep-alive and watchdog.

Ported from the Android app (StreamController.kt). It runs on its own asyncio thread; the UI gets state
through the `on_ui` callback (the Qt layer forwards it with a signal). Blocking work (netsh, HTTP) runs in
worker threads so the loop never stalls.
"""
from __future__ import annotations

import asyncio
import collections
import enum
import socket
import threading
import time
from dataclasses import dataclass, field, replace
from typing import Callable, Optional, Protocol

from . import wifi_win
from .ble import GoProBle, NeedsPairingMode
from .camera import GoProHttp
from .log import log
from .settings import Settings
from .wifi_win import LinkInfo


class StreamState(enum.Enum):
    IDLE = "Idle"
    CHECKING_NETWORK = "Checking network"
    CONNECTING_BLUETOOTH = "Connecting Bluetooth"
    ENABLING_WIFI = "Turning on camera Wi-Fi"
    JOINING_WIFI = "Joining camera Wi-Fi"
    WAITING_FOR_CAMERA = "Waiting for camera"
    STARTING_STREAM = "Starting video"
    LIVE = "Live"
    RECOVERING = "Reconnecting"


@dataclass
class UiState:
    state: StreamState = StreamState.IDLE
    detail: str = ""
    link: LinkInfo = field(default_factory=LinkInfo)
    fps: int = 0
    dropped: int = 0
    battery_pct: Optional[int] = None
    battery_bars: Optional[int] = None
    rec_local: bool = False                # copying the stream to a file on this PC
    rec_file: str = ""
    rec_since: float = 0.0                 # time.time() when Record was pressed
    rec_camera: Optional[bool] = None      # camera says it is recording to its SD card (status 10); None = unknown
    rec_note: str = ""                     # what went wrong, in plain words ("" = nothing)


@dataclass
class Sample:
    """One reading of the link, taken 4 times a second while a session is running."""
    t: float                       # time.time()
    rssi: Optional[int]            # dBm, whole dB (driver limit)
    rtt_ms: Optional[float]        # ICMP round trip to the camera; None = no reply
    fps: int
    dropped: int                   # cumulative lost frames
    rx_mbps: Optional[float]       # Wi-Fi link rate (rate adaptation)
    stream_mbps: float             # video bytes actually received per second
    errors: int                    # cumulative corrupted + discontinuous TS packets


def backoff_s(attempt: int) -> float:
    """Retry delays: 2 s, 4 s, 8 s, then capped at 10 s, forever."""
    return float(min(10, 2 << max(0, min(attempt, 3))))


class PlayerLike(Protocol):
    on_error: Optional[Callable[[str], None]]

    def play(self, udp_port: int, latency_ms: int, extra: str = "") -> None: ...
    def stop(self) -> None: ...
    def stats(self) -> tuple[int, int]: ...   # (frames displayed, frames lost)
    def start_recording(self, path: str) -> bool: ...
    def stop_recording(self, restart: bool = True) -> str: ...


class StreamController:
    HEARTBEAT_PORT = 5000                      # Hero 13: the camera wants "_GOPRO_COMMAND_" here once a second

    def __init__(self, settings: Callable[[], Settings], save_settings: Callable[[Settings], None],
                 player: PlayerLike, on_ui: Callable[[UiState], None]) -> None:
        self._settings = settings
        self._save = save_settings
        self._player = player
        self._on_ui = on_ui
        self._ui = UiState()
        self._samples: list = []
        self.history: collections.deque = collections.deque(maxlen=20000)   # Sample, ~80 min at 4 Hz
        self.marks: list = []   # (time.time(), label)
        self._ble = GoProBle()
        self._http = GoProHttp()
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run_loop, name="stream-loop", daemon=True)
        self._thread.start()
        self._job: Optional[asyncio.Future] = None

    # ------------------------------------------------------------------ public (thread-safe)
    def start(self) -> None:
        self._loop.call_soon_threadsafe(self._start)

    def stop(self) -> None:
        asyncio.run_coroutine_threadsafe(self._shutdown(), self._loop)

    def reconnect(self) -> None:
        log("USER", "Reconnect pressed")

        async def go() -> None:
            await self._shutdown()
            self._start()

        asyncio.run_coroutine_threadsafe(go(), self._loop)

    def start_recording(self) -> None:
        """Start the camera's own recording (SD card) and a copy of the stream on this PC."""
        asyncio.run_coroutine_threadsafe(self._rec_start(), self._loop)

    def stop_recording(self) -> None:
        """Stop the local copy and the camera's recording."""
        asyncio.run_coroutine_threadsafe(self._rec_stop(), self._loop)

    def stop_camera_recording_blocking(self) -> bool:
        """Used when the app closes or disconnects while the camera is still recording. True if the camera accepted it."""
        try:
            self._http.shutter_stop()
            return True
        except OSError:
            return False

    @staticmethod
    def recordings_dir() -> str:
        import os
        d = os.path.join(os.path.expanduser("~"), "Videos", "GoProViewer")
        os.makedirs(d, exist_ok=True)
        return d

    def close(self) -> None:
        """Best effort release on exit."""
        try:
            asyncio.run_coroutine_threadsafe(self._shutdown(), self._loop).result(timeout=5)
        except Exception:
            pass
        self._loop.call_soon_threadsafe(self._loop.stop)

    # ------------------------------------------------------------------ internals
    def _run_loop(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    async def _rec_start(self) -> None:
        if self._ui.state != StreamState.LIVE or self._ui.rec_local:
            return
        import os
        note = []
        cam: Optional[bool] = None
        try:
            await asyncio.to_thread(self._http.shutter_start)
            log("REC", "Camera shutter start sent")
            cam = True
        except OSError as e:
            note.append(f"camera did not start recording ({e})")
            log("REC", f"Camera shutter start failed: {e}")
        path = os.path.join(self.recordings_dir(), time.strftime("rec_%Y%m%d_%H%M%S.ts"))
        try:
            ok = await asyncio.to_thread(self._player.start_recording, path)
        except Exception as e:  # noqa: BLE001
            ok = False
            log("REC", f"Local recording failed: {e}")
        if not ok:
            note.append("PC copy did not start")
        log("REC", f"Local recording {'to ' + path if ok else 'NOT started'}")
        self._ui = replace(self._ui, rec_local=bool(ok), rec_file=path if ok else "", rec_since=time.time(),
                           rec_camera=cam, rec_note="; ".join(note))
        self._on_ui(self._ui)
        if cam:
            await asyncio.sleep(2.0)          # confirm from the camera's own status instead of trusting the command
            await self._refresh_camera_status()

    async def _rec_stop(self) -> None:
        note = []
        try:
            await asyncio.to_thread(self._http.shutter_stop)
            log("REC", "Camera shutter stop sent")
        except OSError as e:
            note.append(f"camera did not confirm stop ({e}); check the camera")
            log("REC", f"Camera shutter stop failed: {e}")
        last = await asyncio.to_thread(self._player.stop_recording)
        log("REC", f"Local recording stopped: {last or '(none)'}")
        self._ui = replace(self._ui, rec_local=False, rec_camera=False if not note else self._ui.rec_camera,
                           rec_note="; ".join(note) or (f"Saved {last}" if last else ""))
        self._on_ui(self._ui)

    async def _refresh_camera_status(self) -> None:
        try:
            st = await asyncio.to_thread(self._http.status)
        except (OSError, ValueError, AttributeError):
            return
        pct, bars = st.get("70"), st.get("2")
        enc = st.get("10")
        upd = {"battery_pct": int(pct) if pct is not None else None, "battery_bars": int(bars) if bars is not None else None}
        if enc is not None:
            upd["rec_camera"] = bool(enc)
            if self._ui.rec_local and not enc:
                upd["rec_note"] = "the camera is not recording to its SD card"
            elif enc and self._ui.rec_note.startswith("the camera is not"):
                upd["rec_note"] = ""
        self._ui = replace(self._ui, **upd)
        self._on_ui(self._ui)

    def _set(self, state: StreamState, detail: str = "") -> None:
        if self._ui.state != state or self._ui.detail != detail:
            log("STATE", f"{state.value}{': ' + detail if detail else ''}")
        self._ui = replace(self._ui, state=state, detail=detail)
        self._on_ui(self._ui)

    def _start(self) -> None:
        if self._job is None or self._job.done():
            self._job = asyncio.ensure_future(self._supervise())

    async def _shutdown(self) -> None:
        job, self._job = self._job, None
        if job is not None:
            job.cancel()
            try:
                await job
            except BaseException:  # noqa: BLE001 - cancellation or a failure we already logged
                pass
        try:
            self._player.stop_recording(restart=False)   # close the PC copy; the camera's own recording is left alone
        except Exception:
            pass
        try:
            self._player.stop()
        except Exception:
            pass
        try:
            await asyncio.wait_for(asyncio.to_thread(self._http.stop), 1.5)
        except Exception:
            pass
        await self._ble.close()
        cam = self._ui.rec_camera
        self._ui = UiState(rec_camera=cam)
        self._samples: list = []
        self._on_ui(self._ui)

    async def _supervise(self) -> None:
        attempt = 0
        while True:
            try:
                await self._run_session(lambda: None)
            except asyncio.CancelledError:
                raise
            except NeedsPairingMode as e:
                log("BLE", str(e))
                self._set(StreamState.RECOVERING, str(e))
            except BaseException as e:  # noqa: BLE001 - never let the loop die
                msg = str(e) or e.__class__.__name__
                log("SESSION", f"Ended: {msg}")
                self._set(StreamState.RECOVERING, msg)
            try:
                self._player.stop()
            except Exception:
                pass
            wait = backoff_s(attempt)
            attempt += 1
            await asyncio.sleep(wait)

    # ------------------------------------------------------------------ one session
    async def _run_session(self, on_live: Callable[[], None]) -> None:
        s = self._settings()
        self._http.ip, self._http.port = s.camera_ip, s.http_port
        self._set(StreamState.CHECKING_NETWORK)
        await self._ensure_network(s)

        self._set(StreamState.WAITING_FOR_CAMERA, f"{s.camera_ip}:{s.http_port}")
        reached = False
        for _ in range(15):
            try:
                await asyncio.to_thread(self._http.state)
                reached = True
                break
            except OSError:
                await asyncio.sleep(1.0)
        if not reached:
            raise OSError(f"Camera not responding at {s.camera_ip}. Is its Wi-Fi on, and is this PC on it?")

        self._set(StreamState.STARTING_STREAM)
        try:
            log("GOPRO", f"Camera version: {await asyncio.to_thread(self._http.version)}")
        except OSError:
            pass
        try:
            await asyncio.to_thread(self._http.stop)  # clear any stale session
        except OSError:
            pass
        await asyncio.sleep(0.5)
        resp = await asyncio.to_thread(self._http.start, s.udp_port)
        log("HTTP", f"Start response: {resp}")

        errors: "asyncio.Queue[str]" = asyncio.Queue()
        loop = self._loop
        self._player.on_error = lambda m: loop.call_soon_threadsafe(errors.put_nowait, m)
        self._player.play(s.udp_port, s.latency_ms, s.extra_vlc)

        tasks = [
            asyncio.ensure_future(self._heartbeat(s.camera_ip)),
            asyncio.ensure_future(self._keepalive()),
            asyncio.ensure_future(self._player_errors(errors)),
            asyncio.ensure_future(self._watchdog(s, on_live)),
            asyncio.ensure_future(self._link_log()),
            asyncio.ensure_future(self._probe(s.camera_ip)),
            asyncio.ensure_future(self._battery()),
        ]
        try:
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_EXCEPTION)
            for t in done:
                t.result()          # re-raise the failure that ended the session
        finally:
            for t in tasks:
                t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _ensure_network(self, s: Settings) -> None:
        if s.manual_wifi:
            log("NET", "Manual mode: expecting this PC to be on the camera's Wi-Fi already")
            return
        if s.ssid and await self._try_join(s.ssid, s.password, 10.0):
            return
        self._set(StreamState.CONNECTING_BLUETOOTH)
        creds = await self._ble.enable_wifi(s.ble_address or None, on_status=lambda m: None)
        s.ssid, s.password, s.ble_address = creds.ssid, creds.password, creds.address
        self._save(s)
        self._set(StreamState.ENABLING_WIFI)
        await asyncio.sleep(6.0)  # some cameras take a few seconds before the SSID is broadcast
        self._set(StreamState.JOINING_WIFI, creds.ssid)
        if not await self._try_join(creds.ssid, creds.password, 30.0):
            raise OSError(f"Could not join {creds.ssid}")

    async def _try_join(self, ssid: str, password: str, timeout_s: float) -> bool:
        self._set(StreamState.JOINING_WIFI, ssid)
        if await asyncio.to_thread(wifi_win.current_ssid) == ssid:
            return True
        iface = await asyncio.to_thread(wifi_win.wifi_interface_name)
        try:
            await asyncio.to_thread(wifi_win.add_profile, ssid, password, iface)
        except OSError as e:
            log("NET", str(e))
            return False
        end = time.monotonic() + timeout_s
        while time.monotonic() < end:
            try:
                await asyncio.to_thread(wifi_win.connect, ssid, iface)
            except OSError as e:
                log("NET", f"connect: {e}")
            for _ in range(6):
                await asyncio.sleep(0.5)
                if await asyncio.to_thread(wifi_win.current_ssid) == ssid:
                    log("NET", f"Joined {ssid}")
                    await asyncio.sleep(1.5)  # let DHCP finish
                    return True
        log("NET", f"Could not join {ssid} within {timeout_s:g} s")
        return False

    async def _heartbeat(self, camera_ip: str) -> None:
        """UDP keep-alive on port 5000, once a second (ported from the Android app)."""
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            count = 0
            while True:
                sock.sendto(b"_GOPRO_COMMAND_", (camera_ip, self.HEARTBEAT_PORT))
                if count % 10 == 0:
                    log("NET", f"UDP heartbeat ({count + 1}) sent to {camera_ip}:{self.HEARTBEAT_PORT}")
                count += 1
                await asyncio.sleep(1.0)
        finally:
            sock.close()

    async def _keepalive(self) -> None:
        misses = 0
        while True:
            await asyncio.sleep(3.0)
            try:
                await asyncio.to_thread(self._http.keep_alive)
                misses = 0
            except OSError:
                misses += 1
                if misses >= 3:
                    raise OSError("Camera stopped answering keep-alive")

    async def _player_errors(self, errors: "asyncio.Queue[str]") -> None:
        raise OSError(f"Player error: {await errors.get()}")

    async def _watchdog(self, s: Settings, on_live: Callable[[], None]) -> None:
        last_frames, _ = self._player.stats()
        last_change = time.monotonic()
        last_displayed = last_frames
        live = False
        while True:
            await asyncio.sleep(1.0)
            now = time.monotonic()
            frames, lost = self._player.stats()
            fps = max(0, frames - last_displayed)
            last_displayed = frames
            if frames != last_frames:
                last_frames = frames
                last_change = now
                if not live:
                    live = True
                    on_live()
                    self._set(StreamState.LIVE)
            link = await asyncio.to_thread(wifi_win.link_info)
            self._ui = replace(self._ui, link=link, fps=fps, dropped=lost)
            self._samples.append((link.rssi_dbm, link.signal_pct, link.rx_mbps, link.tx_mbps, fps, lost))
            self._on_ui(self._ui)
            limit = 5.0 if live else 20.0
            if now - last_change > limit:
                raise OSError(f"No video for {limit:g} s (if this is the first run, allow the app through the Windows firewall for UDP)")
            if not s.manual_wifi and not link.connected:
                raise OSError("Wi-Fi network lost")

    async def _link_log(self) -> None:
        """Every 5 s, summarise the 1 Hz samples: RSSI mean/min/max, signal %, link rates, fps, new drops.

        The driver's RSSI is a whole-dB value that often barely moves, so the spread, the signal %
        and the rate adaptation (rx/tx Mbps) are logged too: they show small link changes better.
        """
        last_lost = 0
        while True:
            await asyncio.sleep(5.0)
            samples, self._samples = self._samples, []
            if not samples:
                continue
            rs = [x[0] for x in samples if x[0] is not None]
            pcts = [x[1] for x in samples if x[1] is not None]
            rx = [x[2] for x in samples if x[2] is not None]
            tx = [x[3] for x in samples if x[3] is not None]
            fps = [x[4] for x in samples]
            lost = samples[-1][5]
            rssi = f"{sum(rs) / len(rs):.1f} (min {min(rs)} max {max(rs)})" if rs else "n/a"
            pct = f"{sum(pcts) / len(pcts):.1f}%" if pcts else "n/a"
            rxs = f"{sum(rx) / len(rx):.1f} (min {min(rx):g})" if rx else "n/a"
            txs = f"{sum(tx) / len(tx):.1f} (min {min(tx):g})" if tx else "n/a"
            u = self._ui
            log("LINK", f"rssi={rssi} dBm signal={pct} rx={rxs} tx={txs} Mbps band={u.link.band} "
                        f"fps={sum(fps) / len(fps):.1f} (min {min(fps)}) dropped=+{max(0, lost - last_lost)} total={lost}")
            last_lost = lost

    async def _battery(self) -> None:
        """Read the camera battery every 10 s. A failed read is skipped; keep-alive handles a dead camera."""
        while True:
            await self._refresh_camera_status()
            await asyncio.sleep(10.0)

    def mark(self, label: str = "mark") -> None:
        """Note an event (for example 'patch on') in the log and on the plot."""
        self.marks.append((time.time(), label))
        log("MARK", label)

    async def _probe(self, host: str) -> None:
        """4 Hz probe: RSSI, ping RTT and received stream rate. These show small changes that 1 Hz dBm hides."""
        pinger = wifi_win.IcmpPinger(host)
        detail = getattr(self._player, "detail", None)
        last_bytes, last_t = (detail()[0] if detail else 0), time.monotonic()
        try:
            while True:
                await asyncio.sleep(0.25)
                rssi = await asyncio.to_thread(wifi_win.native_rssi_dbm)
                rtt = await asyncio.to_thread(pinger.ping_ms)
                nbytes, errs = detail() if detail else (0, 0)
                now = time.monotonic()
                mbps = max(0.0, (nbytes - last_bytes) * 8 / 1e6 / max(1e-3, now - last_t))
                last_bytes, last_t = nbytes, now
                u = self._ui
                if rssi is not None and not -120 <= rssi <= 0:
                    rssi = None
                self.history.append(Sample(time.time(), rssi, rtt, u.fps, u.dropped, u.link.rx_mbps, mbps, errs))
        finally:
            pinger.close()
