
import sys
import math

from PySide6.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QRadialGradient


class JarvisHologram(QWidget):

    closing = Signal()

    STATES = {
        "IDLE": ("SYSTEM STANDBY", QColor(0, 180, 255)),
        "LISTENING": ("LISTENING TO YOU", QColor(0, 255, 140)),
        "THINKING": ("PROCESSING REQUEST", QColor(255, 180, 0)),
        "SPEAKING": ("JARVIS SPEAKING", QColor(180, 80, 255))
    }

    def __init__(self):
        super().__init__()

        self.state = "IDLE"
        self.angle = 0
        self.pulse = 0

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )

        self.resize(500, 500)

        self.title = QLabel("J.A.R.V.I.S")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.status = QLabel()
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout = QVBoxLayout(self)
        layout.addStretch()
        layout.addWidget(self.title)
        layout.addWidget(self.status)
        layout.addStretch()

        self.update_labels()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)
        self.timer.start(30)

    def update_labels(self):

        color = self.STATES[self.state][1].name()

        self.title.setStyleSheet(f"""
            color: {color};
            font-size: 25px;
            font-weight: bold;
            letter-spacing: 6px;
            background: transparent;
        """)

        self.status.setText(self.STATES[self.state][0])

        self.status.setStyleSheet(f"""
            color: {color};
            font-size: 11px;
            letter-spacing: 3px;
            background: transparent;
        """)

    def set_state(self, new_state):

        new_state = new_state.upper()

        if new_state not in self.STATES:
            return

        self.state = new_state
        self.update_labels()
        self.update()

    def animate(self):

        speed = {
            "IDLE": 0.7,
            "LISTENING": 2,
            "THINKING": 3,
            "SPEAKING": 2.5
        }

        self.angle = (self.angle + speed[self.state]) % 360
        self.pulse += 0.12

        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        color = self.STATES[self.state][1]

        painter.translate(
            self.width() / 2,
            self.height() / 2
        )

        # Background glow

        glow = QRadialGradient(0, 0, 190)

        center_color = QColor(color)
        center_color.setAlpha(35)

        glow.setColorAt(0, center_color)
        glow.setColorAt(1, QColor(0, 0, 0, 0))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow)

        painter.drawEllipse(-190, -190, 380, 380)

        # Rotating rings

        for radius, direction, width in [
            (170, 1, 2),
            (145, -1.5, 2),
            (115, 2, 3),
            (85, -2, 1)
        ]:

            painter.save()
            painter.rotate(self.angle * direction)

            pen = QPen(color)
            pen.setWidth(width)

            pen.setColor(
                QColor(
                    color.red(),
                    color.green(),
                    color.blue(),
                    190
                )
            )

            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)

            painter.drawEllipse(
                -radius,
                -radius,
                radius * 2,
                radius * 2
            )

            painter.restore()

        # Moving arcs

        painter.save()
        painter.rotate(-self.angle * 2)

        pen = QPen(color)
        pen.setWidth(4)

        painter.setPen(pen)

        painter.drawArc(
            -155, -155, 310, 310,
            0, 95 * 16
        )

        painter.drawArc(
            -155, -155, 310, 310,
            180 * 16, 65 * 16
        )

        painter.restore()

        # Central energy core

        pulse_size = 35 + math.sin(self.pulse) * 8

        painter.setPen(Qt.PenStyle.NoPen)

        core_color = QColor(color)
        core_color.setAlpha(55)

        painter.setBrush(core_color)

        painter.drawEllipse(
            int(-pulse_size),
            int(-pulse_size),
            int(pulse_size * 2),
            int(pulse_size * 2)
        )

        painter.setBrush(color)
        painter.drawEllipse(-8, -8, 16, 16)

        painter.end()

    def keyPressEvent(self, event):

        keys = {
            Qt.Key.Key_1: "IDLE",
            Qt.Key.Key_2: "LISTENING",
            Qt.Key.Key_3: "THINKING",
            Qt.Key.Key_4: "SPEAKING"
        }

        if event.key() in keys:

            self.set_state(keys[event.key()])

        elif event.key() == Qt.Key.Key_Escape:

            self.close()

        else:

            super().keyPressEvent(event)

    def closeEvent(self, event):

        self.timer.stop()
        self.closing.emit()

        super().closeEvent(event)


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = JarvisHologram()

    screen = app.primaryScreen().availableGeometry()

    window.move(
        screen.center().x() - window.width() // 2,
        screen.center().y() - window.height() // 2
    )

    window.show()

    sys.exit(app.exec())
