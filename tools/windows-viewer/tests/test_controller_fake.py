"""Drives the real state machine against a fake camera (local HTTP server) and a fake player: no hardware needed."""
import http.server
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gopro_viewer import controller as C
from gopro_viewer.settings import Settings
from gopro_viewer.wifi_win import LinkInfo

HITS: list[str] = []


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append(self.path)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *a):
        pass


class FakePlayer:
    def __init__(self):
        self.on_error = None
        self.frames = 0
        self.playing = False

    def play(self, port, lat, extra=""):
        self.playing = True

    def stop(self):
        self.playing = False

    def start_recording(self, path):
        self.rec_path = path
        return True

    def stop_recording(self, restart=True):
        p, self.rec_path = getattr(self, "rec_path", ""), None
        return p or ""

    def stats(self):
        if self.playing:
            self.frames += 25
        return self.frames, 0


def test_session_goes_live_and_shuts_down(monkeypatch):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setattr(C.wifi_win, "link_info", lambda iface=None: LinkInfo(ssid="GPX", rssi_dbm=-50, connected=True))
    s = Settings(camera_ip="127.0.0.1", http_port=srv.server_address[1], manual_wifi=True, udp_port=18554)
    states: list[C.UiState] = []
    ctl = C.StreamController(lambda: s, lambda x: None, FakePlayer(), states.append)
    ctl.start()
    deadline = time.time() + 15
    while time.time() < deadline and not any(u.state == C.StreamState.LIVE for u in states):
        time.sleep(0.2)
    assert any(u.state == C.StreamState.LIVE for u in states), [u.state for u in states]
    paths = " ".join(HITS)
    assert "stream/stop" in paths and "stream/start?port=18554" in paths
    time.sleep(3.5)
    assert any("keep_alive" in p for p in HITS)
    ctl.close()
    assert states[-1].state == C.StreamState.IDLE
    assert HITS[-1].endswith("stream/stop")
    srv.shutdown()


def test_recovers_when_video_stops(monkeypatch):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setattr(C.wifi_win, "link_info", lambda iface=None: LinkInfo(connected=True))
    monkeypatch.setattr(C, "backoff_s", lambda n: 0.2)
    p = FakePlayer()
    s = Settings(camera_ip="127.0.0.1", http_port=srv.server_address[1], manual_wifi=True, udp_port=18555)
    states: list[C.UiState] = []
    ctl = C.StreamController(lambda: s, lambda x: None, p, states.append)
    ctl.start()
    t = time.time() + 10
    while time.time() < t and not any(u.state == C.StreamState.LIVE for u in states):
        time.sleep(0.2)
    assert any(u.state == C.StreamState.LIVE for u in states)
    p.stats = lambda: (p.frames, 0)            # frames freeze
    t = time.time() + 15
    while time.time() < t and not any(u.state == C.StreamState.RECOVERING for u in states):
        time.sleep(0.2)
    assert any(u.state == C.StreamState.RECOVERING and "No video" in u.detail for u in states)
    ctl.close()
    srv.shutdown()


class RecH(H):
    ENCODING = 1

    def do_GET(self):
        HITS.append(self.path)
        self.send_response(200)
        self.end_headers()
        if self.path.endswith("camera/state"):
            self.wfile.write(b'{"status":{"70":80,"10":%d}}' % RecH.ENCODING)
        else:
            self.wfile.write(b"{}")


def test_record_starts_and_stops_camera_and_pc_copy(monkeypatch, tmp_path):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), RecH)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setattr(C.wifi_win, "link_info", lambda iface=None: LinkInfo(connected=True))
    monkeypatch.setattr(C.StreamController, "recordings_dir", staticmethod(lambda: str(tmp_path)))
    HITS.clear()
    p = FakePlayer()
    s = Settings(camera_ip="127.0.0.1", http_port=srv.server_address[1], manual_wifi=True, udp_port=18556)
    states: list[C.UiState] = []
    ctl = C.StreamController(lambda: s, lambda x: None, p, states.append)
    ctl.start()
    t = time.time() + 15
    while time.time() < t and not any(u.state == C.StreamState.LIVE for u in states):
        time.sleep(0.2)
    ctl.start_recording()
    t = time.time() + 8
    while time.time() < t and not (states[-1].rec_local and states[-1].rec_camera):
        time.sleep(0.2)
    assert any("shutter/start" in h for h in HITS)
    assert states[-1].rec_local and states[-1].rec_camera is True
    assert p.rec_path and p.rec_path.startswith(str(tmp_path)) and p.rec_path.endswith(".ts")
    ctl.stop_recording()
    t = time.time() + 8
    while time.time() < t and states[-1].rec_local:
        time.sleep(0.2)
    assert any("shutter/stop" in h for h in HITS)
    assert not states[-1].rec_local and p.rec_path is None
    ctl.close()
    srv.shutdown()


def test_camera_refusing_record_is_reported(monkeypatch, tmp_path):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), RecH)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    RecH.ENCODING = 0                       # camera accepts the command but never starts encoding
    try:
        monkeypatch.setattr(C.wifi_win, "link_info", lambda iface=None: LinkInfo(connected=True))
        monkeypatch.setattr(C.StreamController, "recordings_dir", staticmethod(lambda: str(tmp_path)))
        p = FakePlayer()
        s = Settings(camera_ip="127.0.0.1", http_port=srv.server_address[1], manual_wifi=True, udp_port=18557)
        states: list[C.UiState] = []
        ctl = C.StreamController(lambda: s, lambda x: None, p, states.append)
        ctl.start()
        t = time.time() + 15
        while time.time() < t and not any(u.state == C.StreamState.LIVE for u in states):
            time.sleep(0.2)
        ctl.start_recording()
        t = time.time() + 8
        while time.time() < t and "not recording" not in states[-1].rec_note:
            time.sleep(0.2)
        assert states[-1].rec_camera is False and "not recording" in states[-1].rec_note
        ctl.close()
    finally:
        RecH.ENCODING = 1
        srv.shutdown()
