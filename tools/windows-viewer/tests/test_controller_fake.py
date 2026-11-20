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
