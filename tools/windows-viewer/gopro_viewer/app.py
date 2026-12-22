"""Qt window: video, a stats bar, buttons, settings and log export.

Clean view (key F, or the button) hides everything except the video so the window is easy to share in
a video call (Share > Window). F11 toggles full screen, Esc leaves either.
"""
from __future__ import annotations

import os
import sys
import time
from typing import Optional

from PyQt6.QtCore import QObject, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QImage, QKeySequence, QPainter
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


class VideoView(QWidget):
    """Paints the camera frames itself, so flipping is just a mirrored paint (like rotating a photo)."""
    frame_arrived = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self.setStyleSheet("background: black")
        self.setMinimumSize(320, 180)
        self.flip_h = False
        self.flip_v = False
        self._image: Optional[QImage] = None
        self._latest = None
        self.frame_arrived.connect(self._take_frame)

    def push(self, w: int, h: int, data: bytes) -> None:   # called from a VLC thread
        self._latest = (w, h, data)
        self.frame_arrived.emit()

    def _take_frame(self) -> None:
        f = self._latest
        if f is None:
            return
        w, h, data = f
        img = QImage(data, w, h, w * 4, QImage.Format.Format_RGB32)
        img._keep = data      # QImage does not own the bytes
        self._image = img
        self.update()

    def set_flip(self, h: bool, v: bool) -> None:
        self.flip_h, self.flip_v = h, v
        self.update()

    def clear(self) -> None:
        self._image = None
        self._latest = None
        self.update()

    def save(self, path: str) -> bool:
        if self._image is None:
            return False
        return self._image.transformed(self._flip_transform()).save(path)

    def _flip_transform(self):
        from PyQt6.QtGui import QTransform
        return QTransform().scale(-1 if self.flip_h else 1, -1 if self.flip_v else 1)

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        p.fillRect(self.rect(), Qt.GlobalColor.black)
        img = self._image
        if img is not None:
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            s = min(self.width() / img.width(), self.height() / img.height())
            w, h = img.width() * s, img.height() * s
            p.translate(self.width() / 2, self.height() / 2)
            p.scale(-1 if self.flip_h else 1, -1 if self.flip_v else 1)
            p.drawImage(QRectF(-w / 2, -h / 2, w, h), img)
        p.end()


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

        self.video = VideoView()
        self.video.set_flip(settings.flip_h, settings.flip_v)
        player.on_frame = self.video.push

        self.btn_connect = QPushButton("Connect")
        self.btn_reconnect = QPushButton("Reconnect")
        self.btn_snap = QPushButton("Snapshot")
        self.btn_rec = QPushButton("Record (R)")
        self.btn_rec.setEnabled(False)
        self.btn_clean = QPushButton("Clean view (F)")
        self.btn_settings = QPushButton("Settings")
        self.btn_log = QPushButton("Export log")
        self.btn_plot = QPushButton("Signal plot")
        self.btn_fh = QPushButton("Flip horizontal"); self.btn_fh.setCheckable(True); self.btn_fh.setChecked(settings.flip_h)
        self.btn_fv = QPushButton("Flip vertical"); self.btn_fv.setCheckable(True); self.btn_fv.setChecked(settings.flip_v)
        self.bar = QWidget()
        bl = QHBoxLayout(self.bar); bl.setContentsMargins(6, 4, 6, 4)
        for b in (self.btn_connect, self.btn_reconnect, self.btn_snap, self.btn_rec, self.btn_fh, self.btn_fv, self.btn_clean, self.btn_settings, self.btn_log, self.btn_plot):
            bl.addWidget(b)
        bl.addStretch(1)

        self.status = QLabel("Not connected")
        self.stats = QLabel("")
        self.battery = QLabel("")
        self.rec = QLabel("")
        self.foot = QWidget()
        fl = QHBoxLayout(self.foot); fl.setContentsMargins(8, 3, 8, 3)
        fl.addWidget(self.status, 1); fl.addWidget(self.rec); fl.addWidget(self.stats); fl.addWidget(self.battery)

        central = QWidget()
        lay = QVBoxLayout(central); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(0)
        lay.addWidget(self.bar); lay.addWidget(self.video, 1); lay.addWidget(self.foot)
        self.setCentralWidget(central)

        self.btn_connect.clicked.connect(self._toggle_connect)
        self.btn_reconnect.clicked.connect(lambda: self.controller.reconnect())
        self.btn_snap.clicked.connect(self._snapshot)
        self.btn_rec.clicked.connect(self._toggle_record)
        self.btn_clean.clicked.connect(self.toggle_clean)
        self.btn_fh.toggled.connect(self._flip_changed)
        self.btn_fv.toggled.connect(self._flip_changed)
        self.btn_settings.clicked.connect(self._open_settings)
        self.btn_log.clicked.connect(self._export_log)
        self.btn_plot.clicked.connect(self._show_plot)
        for key, fn in (("F", self.toggle_clean), ("F11", self._toggle_fullscreen), ("Esc", self._escape), ("M", self._mark), ("R", self._toggle_record)):
            act = QAction(self); act.setShortcut(QKeySequence(key)); act.triggered.connect(fn); self.addAction(act)

        self.bridge = Bridge()
        self.bridge.ui.connect(self._on_ui)
        self.controller = StreamController(lambda: self.settings, self._save_settings, player, self.bridge.ui.emit)
        self._running = False
        self._ui_last = UiState()
        self._plot: Optional[PlotWindow] = None
        self._apply_stats_visibility()

    # ------------------------------------------------------------------ actions
    def _save_settings(self, s: Settings) -> None:
        self.settings = s
        s.save()

    def _toggle_record(self) -> None:
        u = self._ui_last
        if u.rec_local:
            self.controller.stop_recording()
        elif u.state == StreamState.LIVE:
            self.controller.start_recording()
        else:
            self.status.setText("Recording starts once the picture is live")

    def _ask_stop_camera_recording(self) -> None:
        """If the camera is still recording to its SD card when the app lets go, ask whether to stop it."""
        if self._ui_last.rec_camera:
            r = QMessageBox.question(self, "GoPro Viewer", "The camera is still recording to its SD card. Stop that recording too?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes)
            if r == QMessageBox.StandardButton.Yes and not self.controller.stop_camera_recording_blocking():
                QMessageBox.warning(self, "GoPro Viewer", "The camera did not answer. Stop the recording on the camera itself.")

    def _toggle_connect(self) -> None:
        if self._running:
            self._ask_stop_camera_recording()
            self.controller.stop()
        else:
            self.controller.start()
        self._running = not self._running
        self.btn_connect.setText("Disconnect" if self._running else "Connect")

    def _snapshot(self) -> None:
        d = os.path.join(os.path.expanduser("~"), "Pictures", "GoProViewer")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, time.strftime("snap_%Y%m%d_%H%M%S.png"))
        ok = self.video.save(p)
        log("USER", f"Snapshot {'saved to ' + p if ok else 'failed'}")
        self.status.setText(f"Snapshot saved: {p}" if ok else "Snapshot failed (no video yet?)")

    def _flip_changed(self) -> None:
        h, v = self.btn_fh.isChecked(), self.btn_fv.isChecked()
        self.settings.flip_h, self.settings.flip_v = h, v
        self.settings.save()
        self.video.set_flip(h, v)   # view only: nothing changes in the stream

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
        self._ui_last = u
        self._show_record(u)
        text = PLAIN_STATE[u.state] + (f": {u.detail}" if u.detail else "")
        self.status.setText(text)
        if u.state == StreamState.LIVE or u.fps or u.link.connected:
            l = u.link
            self.stats.setText(f"{l.describe()}   |   {u.fps} fps   |   {u.dropped} dropped")
        else:
            self.stats.setText("")
        if u.battery_pct is not None:
            low = u.battery_pct <= 20
            self.battery.setText(f"   Battery {u.battery_pct}%" + (" (low)" if low else ""))
            self.battery.setStyleSheet("color: red; font-weight: bold" if low else "")
        elif u.battery_bars is not None:
            self.battery.setText(f"   Battery {u.battery_bars}/3 bars" if u.battery_bars <= 3 else "   Charging")
        else:
            self.battery.setText("")

    def _show_record(self, u: UiState) -> None:
        recording = u.rec_local or bool(u.rec_camera)
        self.btn_rec.setEnabled(u.rec_local or u.state == StreamState.LIVE)
        self.btn_rec.setText("Stop recording (R)" if u.rec_local else "Record (R)")
        self.btn_rec.setStyleSheet("background: #c62828; color: white; font-weight: bold" if recording else "")
        if recording:
            secs = int(time.time() - u.rec_since) if u.rec_since else 0
            parts = [f"REC {secs // 60:02d}:{secs % 60:02d}"]
            parts.append("PC file on" if u.rec_local else "PC file off")
            parts.append("camera SD on" if u.rec_camera else ("camera SD UNKNOWN" if u.rec_camera is None else "camera SD OFF"))
            self.rec.setText("   ".join(parts))
            self.rec.setStyleSheet("color: #c62828; font-weight: bold")
        else:
            self.rec.setText(u.rec_note)
            self.rec.setStyleSheet("color: gray")
        if u.rec_note and recording:
            self.status.setToolTip(u.rec_note)
            self.rec.setText(self.rec.text() + f"   ({u.rec_note})")

    def closeEvent(self, e) -> None:  # noqa: N802
        self._ask_stop_camera_recording()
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
