"""Lightweight translucent PyQt5 HUD, hosted on Qt's main thread."""

from __future__ import annotations

import logging
import threading
from datetime import datetime

logger = logging.getLogger(__name__)


class JarvisHUD:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._state = "STARTING"
        self._stats = "SYSTEM STATUS"
        self._stop = threading.Event()

    def run(self) -> bool:
        """Run Qt's event loop on the main thread, as required by Qt on Windows."""
        try:
            from PyQt5.QtCore import Qt, QTimer
            from PyQt5.QtGui import QColor, QFont, QPainter, QPen
            from PyQt5.QtWidgets import QApplication, QWidget
        except ImportError as exc:
            logger.error("HUD disabled: PyQt5 could not load: %s", exc)
            return False

        hud = self

        class Panel(QWidget):
            phase = 0

            def __init__(self) -> None:
                super().__init__()
                self.setWindowFlags(
                    Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                )
                self.setAttribute(Qt.WA_TranslucentBackground)
                self.setAttribute(Qt.WA_TransparentForMouseEvents)
                self.setFixedSize(430, 190)
                screen = QApplication.primaryScreen()
                if screen is not None:
                    area = screen.availableGeometry()
                    self.move(area.right() - self.width() - 24, area.bottom() - self.height() - 24)
                self.animation = QTimer(self)
                self.animation.timeout.connect(self.update)
                self.animation.start(50)
                self.stats_timer = QTimer(self)
                self.stats_timer.timeout.connect(self.refresh_stats)
                self.stats_timer.start(2500)
                self.refresh_stats()
                self.show()

            def refresh_stats(self) -> None:
                try:
                    from actions import ActionManager

                    with hud._lock:
                        hud._stats = ActionManager.system_stats()
                except Exception:
                    logger.debug("HUD system stats are unavailable.", exc_info=True)
                if hud._stop.is_set():
                    QApplication.quit()

            def paintEvent(self, _event: object) -> None:
                painter = QPainter(self)
                painter.setRenderHint(QPainter.Antialiasing)
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(3, 12, 24, 178))
                painter.drawRoundedRect(self.rect(), 18, 18)

                with hud._lock:
                    state = hud._state
                    stats = hud._stats
                speaking = state == "SPEAKING"
                self.phase = (self.phase + (8 if speaking else 3)) % 360
                glow = QColor(42, 220, 255, 100 if speaking else 55)
                center_x, center_y = 100, 95
                painter.setBrush(Qt.NoBrush)
                painter.setPen(QPen(QColor(20, 165, 230, 35), 16))
                painter.drawEllipse(center_x - 53, center_y - 53, 106, 106)
                painter.setPen(QPen(glow, 3))
                painter.drawArc(center_x - 53, center_y - 53, 106, 106, self.phase * 16, 275 * 16)
                painter.setPen(QPen(QColor(145, 245, 255, 210), 2))
                painter.drawEllipse(center_x - 36, center_y - 36, 72, 72)
                painter.setBrush(QColor(34, 196, 255, 28))
                painter.setPen(Qt.NoPen)
                painter.drawEllipse(center_x - 22, center_y - 22, 44, 44)

                painter.setPen(QColor(116, 224, 255))
                painter.setFont(QFont("Segoe UI", 9, QFont.DemiBold))
                painter.drawText(174, 45, "J.A.R.V.I.S.  /  ONLINE")
                painter.setPen(QColor(235, 250, 255))
                painter.setFont(QFont("Segoe UI", 20, QFont.Light))
                painter.drawText(174, 82, datetime.now().strftime("%I:%M:%S %p"))
                painter.setPen(QColor(74, 205, 244))
                painter.setFont(QFont("Segoe UI", 10, QFont.DemiBold))
                painter.drawText(174, 111, state)
                painter.setPen(QColor(172, 210, 224))
                painter.setFont(QFont("Segoe UI", 8))
                painter.drawText(174, 143, stats[:58])
                painter.end()

        app = QApplication.instance() or QApplication([])
        app.setQuitOnLastWindowClosed(False)
        panel = Panel()
        app.exec_()
        panel.close()
        return True

    def set_state(self, state: str) -> None:
        with self._lock:
            self._state = state.upper()

    def close(self) -> None:
        self._stop.set()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    if not JarvisHUD().run():
        raise SystemExit(1)
