"""Live signal-quality plot: RSSI, ping, received video rate and loss, 4 samples a second.

The driver's RSSI is whole dB and slow, so the strips next to it (ping RTT and its loss, the video bitrate
actually received, corrupted packets and dropped frames) are what show a small change in the link.
"""
from __future__ import annotations

import csv
import math
import time
from typing import Callable, Optional, Sequence

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QComboBox, QFileDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from .controller import Sample

BG, GRID, TEXT = QColor("#15171a"), QColor("#2a2e33"), QColor("#c8ccd0")
C_RSSI, C_RTT, C_RATE, C_LINK, C_BAD, C_MARK = (QColor("#4fc3f7"), QColor("#81c784"), QColor("#ffb74d"),
                                               QColor("#9575cd"), QColor("#ef5350"), QColor("#fff176"))
AL = Qt.AlignmentFlag


def mean_sd(vals: Sequence[float]) -> str:
    if not vals:
        return "n/a"
    m = sum(vals) / len(vals)
    sd = math.sqrt(sum((v - m) ** 2 for v in vals) / len(vals))
    return f"{m:.1f} ± {sd:.1f}"


def smooth(vals: list[Optional[float]], n: int) -> list[Optional[float]]:
    """Trailing moving average over n samples, ignoring gaps."""
    out: list[Optional[float]] = []
    for i in range(len(vals)):
        w = [v for v in vals[max(0, i - n + 1): i + 1] if v is not None]
        out.append(sum(w) / len(w) if w else None)
    return out


class PlotCanvas(QWidget):
    def __init__(self, history, marks: Callable[[], list]) -> None:
        super().__init__()
        self._history, self._marks = history, marks
        self.window_s = 60
        self.setMinimumSize(640, 460)

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), BG)
        now = time.time()
        t0 = now - self.window_s
        data: list[Sample] = [s for s in list(self._history) if s.t >= t0]
        L, R, T, B = 64, 10, 8, 20
        W, H = self.width() - L - R, self.height() - T - B
        f = p.font(); f.setPointSize(8); p.setFont(f)
        if not data:
            p.setPen(TEXT)
            p.drawText(self.rect(), AL.AlignCenter, "No data yet. Press Connect.")
            return
        recent = [s for s in data if s.t >= now - 10]
        d_drop = [max(0, b.dropped - a.dropped) for a, b in zip(data, data[1:])]
        d_err = [max(0, b.errors - a.errors) for a, b in zip(data, data[1:])]
        rssi = [float(s.rssi) if s.rssi is not None else None for s in data]
        rtt = [s.rtt_ms for s in data]
        n_lost = sum(1 for s in recent if s.rtt_ms is None)
        strips = [
            ("RSSI dBm", mean_sd([s.rssi for s in recent if s.rssi is not None]),
             dict(raw=rssi, avg=smooth(rssi, 8), color=C_RSSI, span=10, zero=False, step=True)),
            ("Ping ms", f"{mean_sd([s.rtt_ms for s in recent if s.rtt_ms is not None])}   no reply {n_lost}/{len(recent)}",
             dict(raw=rtt, avg=smooth(rtt, 8), color=C_RTT, span=5, zero=True, lost=True)),
            ("Video Mbps", mean_sd([s.stream_mbps for s in recent]),
             dict(raw=[s.stream_mbps for s in data], avg=None, color=C_RATE, span=2, zero=True)),
            ("Loss", f"last 10 s: {sum(d_drop[-40:])} dropped frames, {sum(d_err[-40:])} bad packets", None),
        ]
        h = H / len(strips)
        for i, (name, summary, spec) in enumerate(strips):
            rect = QRectF(L, T + i * h + 2, W, h - 6)
            p.setPen(GRID)
            p.drawRect(rect)
            p.setPen(TEXT)
            p.drawText(QRectF(2, rect.top(), L - 6, 14), AL.AlignRight, name)
            p.drawText(QRectF(L + 4, rect.top() + 1, W - 8, 14), AL.AlignLeft, summary)
            if spec is not None:
                self._draw_line(p, rect, data, t0, spec)
            else:
                self._draw_loss(p, rect, data, d_drop, d_err, t0)
        p.setPen(TEXT)
        for k in range(0, self.window_s + 1, max(5, self.window_s // 6)):
            x = L + W * (1 - k / self.window_s)
            p.drawText(QRectF(x - 20, self.height() - B + 2, 40, 14), AL.AlignCenter, f"-{k}s" if k else "now")
        for mt, label in list(self._marks()):
            if mt >= t0:
                x = L + W * (mt - t0) / self.window_s
                p.setPen(QPen(C_MARK, 1, Qt.PenStyle.DashLine))
                p.drawLine(QPointF(x, T), QPointF(x, T + H))
                p.setPen(C_MARK)
                p.drawText(QPointF(x + 3, T + H - 4), label)

    def _draw_line(self, p: QPainter, rect: QRectF, data: list[Sample], t0: float, sp: dict) -> None:
        vals = [v for s in (sp["raw"], sp["avg"] or []) for v in s if v is not None]
        if not vals:
            return
        lo, hi = (0.0 if sp["zero"] else min(vals)), max(vals)
        if hi - lo < sp["span"]:
            mid = (hi + lo) / 2
            lo, hi = (0.0, sp["span"]) if sp["zero"] else (mid - sp["span"] / 2, mid + sp["span"] / 2)
        pad = (hi - lo) * 0.08
        lo, hi = (lo if sp["zero"] else lo - pad), hi + pad
        p.setPen(TEXT)
        p.drawText(QRectF(rect.left() - 62, rect.top() + 14, 58, 12), AL.AlignRight, f"{hi:.1f}")
        p.drawText(QRectF(rect.left() - 62, rect.bottom() - 12, 58, 12), AL.AlignRight, f"{lo:.1f}")

        def X(t: float) -> float:
            return rect.left() + rect.width() * (t - t0) / self.window_s

        def Y(v: float) -> float:
            return rect.bottom() - rect.height() * (v - lo) / (hi - lo)

        def draw(vs, color, width, alpha=255, step=False) -> None:
            c = QColor(color)
            c.setAlpha(alpha)
            p.setPen(QPen(c, width))
            pts: list[QPointF] = []
            for s, v in zip(data, vs):
                if v is None:
                    if len(pts) > 1:
                        p.drawPolyline(QPolygonF(pts))
                    pts = []
                    continue
                if step and pts:
                    pts.append(QPointF(X(s.t), pts[-1].y()))
                pts.append(QPointF(X(s.t), Y(v)))
            if len(pts) > 1:
                p.drawPolyline(QPolygonF(pts))

        draw(sp["raw"], sp["color"], 1.0, 120 if sp["avg"] else 255, step=sp.get("step", False))
        if sp["avg"]:
            draw(sp["avg"], sp["color"], 2.2)
        if sp.get("lost"):
            p.setPen(QPen(C_BAD, 2))
            for s in data:
                if s.rtt_ms is None:
                    p.drawLine(QPointF(X(s.t), rect.top()), QPointF(X(s.t), rect.top() + 7))

    def _draw_loss(self, p: QPainter, rect: QRectF, data, d_drop, d_err, t0: float) -> None:
        mx = max([1] + d_drop + d_err)
        for s, dd, de in zip(data[1:], d_drop, d_err):
            x = rect.left() + rect.width() * (s.t - t0) / self.window_s
            if de:
                p.setPen(QPen(C_LINK, 2))
                p.drawLine(QPointF(x, rect.bottom()), QPointF(x, rect.bottom() - rect.height() * min(1, de / mx) * 0.85))
            if dd:
                p.setPen(QPen(C_BAD, 3))
                p.drawLine(QPointF(x, rect.bottom()), QPointF(x, rect.bottom() - rect.height() * min(1, dd / mx) * 0.85))
        p.setPen(TEXT)
        p.drawText(QRectF(rect.left() + 4, rect.bottom() - 14, 300, 12), AL.AlignLeft, "red: dropped frames   purple: bad packets")


class PlotWindow(QWidget):
    def __init__(self, controller, parent=None) -> None:
        super().__init__(parent, Qt.WindowType.Window)
        self.setWindowTitle("Signal quality")
        self.controller = controller
        self.canvas = PlotCanvas(controller.history, lambda: controller.marks)
        self.span = QComboBox()
        self.span.addItems(["30 s", "60 s", "2 min", "5 min"])
        self.span.setCurrentIndex(1)
        self.span.currentIndexChanged.connect(lambda i: self._set_span((30, 60, 120, 300)[i]))
        b_mark = QPushButton("Mark event (M)")
        b_mark.clicked.connect(self.add_mark)
        b_csv = QPushButton("Save CSV")
        b_csv.clicked.connect(self.save_csv)
        top = QHBoxLayout()
        for w in (QLabel("Window"), self.span, b_mark, b_csv):
            top.addWidget(w)
        top.addStretch(1)
        hint = QLabel("RSSI is whole dB from the driver. Ping, video Mbps and loss react to smaller link changes. "
                      "Mark an event (e.g. 'patch on') to compare before and after.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: gray")
        lay = QVBoxLayout(self)
        lay.addLayout(top)
        lay.addWidget(self.canvas, 1)
        lay.addWidget(hint)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.canvas.update)
        self.timer.start(250)

    def _set_span(self, s: int) -> None:
        self.canvas.window_s = s
        self.canvas.update()

    def add_mark(self) -> None:
        self.controller.mark(f"mark {len(self.controller.marks) + 1}")

    def save_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save samples", time.strftime("link_%Y%m%d_%H%M%S.csv"), "CSV (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["time", "rssi_dbm", "ping_ms", "fps", "dropped_total", "link_rx_mbps", "video_mbps", "bad_packets_total"])
            for s in list(self.controller.history):
                ts = time.strftime("%H:%M:%S", time.localtime(s.t)) + f".{int(s.t * 1000) % 1000:03d}"
                w.writerow([ts, s.rssi, "" if s.rtt_ms is None else f"{s.rtt_ms:.2f}", s.fps, s.dropped,
                            "" if s.rx_mbps is None else s.rx_mbps, f"{s.stream_mbps:.2f}", s.errors])
            for mt, label in self.controller.marks:
                w.writerow([time.strftime("%H:%M:%S", time.localtime(mt)), "MARK", label])
