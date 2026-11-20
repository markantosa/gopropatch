"""Qt window: video, a stats bar, buttons, settings and log export.

Clean view (key F, or the button) hides everything except the video so the window is easy to share in
a video call (Share > Window). F11 toggles full screen, Esc leaves either.
"""
from __future__ import annotations

import os
import sys
import time
from typing import Optional

from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QKeySequence
from PyQt6.QtWidgets import (QApplication, QCheckBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout,
                             QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QSpinBox, QVBoxLayout, QWidget)

from . import __version__, log as logmod
from .controller import StreamController, StreamState, UiState
from .log import log
from .plot import PlotWindow
from .player import VlcMissing, VlcPlayer
from .settings import Settings

PLAIN_STATE = {
    StreamState.IDLE: "Not connected",
    StreamState.CHECKING_NETWORK: "Checking network",
    StreamState.CONNECTING_BLUETOOTH: "Connecting Bluetooth to the camera",
    StreamState.ENABLING_WIFI: "Turning on the camera's Wi-Fi",
    StreamState.JOINING_WIFI: "Joining the camera's Wi-Fi",
    StreamState.WAITING_FOR_CAMERA: "Waiting for the camera to answer",
    StreamState.STARTING_STREAM: "Starting video",
    StreamState.LIVE: "Live",
    StreamState.RECOVERING: "Reconnecting",
}


class Bridge(QObject):
    ui = pyqtSignal(object)


class SettingsDialog(QDialog):
    def __init__(self, s: Settings, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Settings")
        form = QFormLayout()
        self.ip = QLineEdit(s.camera_ip)
        self.http = QSpinBox(); self.http.setRange(1, 65535); self.http.setValue(s.http_port)
        self.udp = QSpinBox(); self.udp.setRange(1024, 65535); self.udp.setValue(s.udp_port)
        self.lat = QSpinBox(); self.lat.setRange(50, 3000); self.lat.setSuffix(" ms"); self.lat.setValue(s.latency_ms)
        self.extra = QLineEdit(s.extra_vlc); self.extra.setPlaceholderText("experimental, e.g. :no-audio :avcodec-fast")
        self.manual = QCheckBox("I join the camera's Wi-Fi myself (no Bluetooth)"); self.manual.setChecked(s.manual_wifi)
        self.stats = QCheckBox("Show the stats bar"); self.stats.setChecked(s.show_stats)
        self.ssid = QLineEdit(s.ssid); self.pw = QLineEdit(s.password)
        self.ssid.setPlaceholderText("filled in automatically over Bluetooth")
        form.addRow("Camera IP", self.ip)
        form.addRow("HTTP port", self.http)
        form.addRow("UDP video port (OBS: udp://@:port)", self.udp)
        form.addRow("Network buffer (lower = less delay)", self.lat)
        form.addRow("Extra VLC options", self.extra)
        form.addRow("Camera Wi-Fi name", self.ssid)
        form.addRow("Camera Wi-Fi password", self.pw)
        form.addRow(self.manual)
        form.addRow(self.stats)
        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        box.accepted.connect(self.accept); box.rejected.connect(self.reject)
        lay = QVBoxLayout(self); lay.addLayout(form)
        note = QLabel("The Wi-Fi password is stored in plain text in %APPDATA%\\GoProViewer\\settings.json.")
        note.setWordWrap(True); note.setStyleSheet("color: gray")
        lay.addWidget(note); lay.addWidget(box)

    def apply(self, s: Settings) -> Settings:
        s.camera_ip, s.http_port, s.udp_port, s.latency_ms = self.ip.text().strip() or "10.5.5.9", self.http.value(), self.udp.value(), self.lat.value()
        s.extra_vlc = self.extra.text().strip()
        s.manual_wifi, s.show_stats = self.manual.isChecked(), self.stats.isChecked()
        s.ssid, s.password = self.ssid.text().strip(), self.pw.text()
        return s


class MainWindow(QMainWindow):
    def __init__(self, player: VlcPlayer, settings: Settings) -> None:
        super().__init__()
        self.setWindowTitle(f"GoPro Viewer {__version__}")
        self.resize(1100, 700)
        self.settings = settings
        self.player = player
        self._clean = False

        self.video = QWidget()
        self.video.setAttribute(Qt.WidgetAttribute.WA_NativeWindow, True)
        self.video.setStyleSheet("background: black")
        self.video.setMinimumSize(320, 180)

        self.btn_connect = QPushButton("Connect")
        self.btn_reconnect = QPushButton("Reconnect")
        self.btn_snap = QPushButton("Snapshot")
        self.btn_clean = QPushButton("Clean view (F)")
        self.btn_settings = QPushButton("Settings")
        self.btn_log = QPushButton("Export log")
        self.btn_plot = QPushButton("Signal plot")
        self.bar = QWidget()
        bl = QHBoxLayout(self.bar); bl.setContentsMargins(6, 4, 6, 4)
        for b in (self.btn_connect, self.btn_reconnect, self.btn_snap, self.btn_clean, self.btn_settings, self.btn_log, self.btn_plot):
            bl.addWidget(b)
        bl.addStretch(1)

        self.status = QLabel("Not connected")
        self.stats = QLabel("")
        self.foot = QWidget()
        fl = QHBoxLayout(self.foot); fl.setContentsMargins(8, 3, 8, 3)
        fl.addWidget(self.status, 1); fl.addWidget(self.stats)

        central = QWidget()
        lay = QVBoxLayout(central); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(0)
        lay.addWidget(self.bar); lay.addWidget(self.video, 1); lay.addWidget(self.foot)
        self.setCentralWidget(central)

        self.btn_connect.clicked.connect(self._toggle_connect)
        self.btn_reconnect.clicked.connect(lambda: self.controller.reconnect())
        self.btn_snap.clicked.connect(self._snapshot)
        self.btn_clean.clicked.connect(self.toggle_clean)
        self.btn_settings.clicked.connect(self._open_settings)
        self.btn_log.clicked.connect(self._export_log)
        self.btn_plot.clicked.connect(self._show_plot)
        for key, fn in (("F", self.toggle_clean), ("F11", self._toggle_fullscreen), ("Esc", self._escape), ("M", self._mark)):
            act = QAction(self); act.setShortcut(QKeySequence(key)); act.triggered.connect(fn); self.addAction(act)

        self.bridge = Bridge()
        self.bridge.ui.connect(self._on_ui)
        self.controller = StreamController(lambda: self.settings, self._save_settings, player, self.bridge.ui.emit)
        self._running = False
        self._plot: Optional[PlotWindow] = None
        self._apply_stats_visibility()

    def show(self) -> None:  # noqa: D102
        super().show()
        self.player.attach(int(self.video.winId()))

    # ------------------------------------------------------------------ actions
    def _save_settings(self, s: Settings) -> None:
        self.settings = s
        s.save()

    def _toggle_connect(self) -> None:
        if self._running:
            self.controller.stop()
        else:
            self.controller.start()
        self._running = not self._running
        self.btn_connect.setText("Disconnect" if self._running else "Connect")

    def _snapshot(self) -> None:
        d = os.path.join(os.path.expanduser("~"), "Pictures", "GoProViewer")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, time.strftime("snap_%Y%m%d_%H%M%S.png"))
        ok = self.player.snapshot(p)
        log("USER", f"Snapshot {'saved to ' + p if ok else 'failed'}")
        self.status.setText(f"Snapshot saved: {p}" if ok else "Snapshot failed (no video yet?)")

    def _open_settings(self) -> None:
        dlg = SettingsDialog(self.settings, self)
        if dlg.exec():
            self._save_settings(dlg.apply(self.settings))
            self._apply_stats_visibility()
            if self._running:
                self.controller.reconnect()

    def _mark(self) -> None:
        self.controller.mark(f"mark {len(self.controller.marks) + 1}")

    def _show_plot(self) -> None:
        if self._plot is None:
            self._plot = PlotWindow(self.controller)
            self._plot.resize(900, 640)
        self._plot.show()
        self._plot.raise_()
        self._plot.activateWindow()

    def _export_log(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export log", time.strftime("gopro_viewer_%Y%m%d_%H%M%S.txt"), "Text (*.txt)")
        if path:
            logmod.export(path)

    def _apply_stats_visibility(self) -> None:
        self.stats.setVisible(self.settings.show_stats)

    def toggle_clean(self) -> None:
        self._clean = not self._clean
        self.bar.setVisible(not self._clean)
        self.foot.setVisible(not self._clean)

    def _toggle_fullscreen(self) -> None:
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def _escape(self) -> None:
        if self.isFullScreen():
            self.showNormal()
        if self._clean:
            self.toggle_clean()

    # ------------------------------------------------------------------ state from the controller thread
    def _on_ui(self, u: UiState) -> None:
        text = PLAIN_STATE[u.state] + (f": {u.detail}" if u.detail else "")
        self.status.setText(text)
        if u.state == StreamState.LIVE or u.fps or u.link.connected:
            l = u.link
            self.stats.setText(f"{l.describe()}   |   {u.fps} fps   |   {u.dropped} dropped")
        else:
            self.stats.setText("")

    def closeEvent(self, e) -> None:  # noqa: N802
        if self._plot is not None:
            self._plot.close()
        self.controller.close()
        self.player.release()
        super().closeEvent(e)


def main() -> int:
    app = QApplication(sys.argv)
    try:
        player = VlcPlayer()
    except VlcMissing as e:
        QMessageBox.critical(None, "GoPro Viewer", str(e))
        return 1
    win = MainWindow(player, Settings.load())
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
