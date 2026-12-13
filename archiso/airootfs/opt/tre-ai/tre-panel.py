#!/usr/bin/python3
"""Compact Tre AI status panel for the desktop."""

import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

WEEKDAYS = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
MONTHS = (
    "Ocak",
    "Şubat",
    "Mart",
    "Nisan",
    "Mayıs",
    "Haziran",
    "Temmuz",
    "Ağustos",
    "Eylül",
    "Ekim",
    "Kasım",
    "Aralık",
)


class TrePanel(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Tre AI")
        self.setWindowFlags(Qt.Tool | Qt.WindowStaysOnTopHint)
        self.setFixedSize(250, 112)
        self.setStyleSheet(
            "QWidget { background: #eeeeee; color: #222; border: 1px solid #aaa; }"
            "QLabel { border: none; padding: 2px; }"
            "QPushButton { background: #ddd; border: 1px solid #aaa; padding: 5px; }"
        )
        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(
            QPixmap("/usr/share/icons/treos-logo.png").scaled(
                32, 32, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
        )
        title = QLabel("Tre AI")
        title.setStyleSheet("font-weight: bold; font-size: 15px;")
        header.addWidget(logo)
        header.addWidget(title)
        header.addStretch()
        layout.addLayout(header)
        self.status = QLabel("Tre AI durumu kontrol ediliyor...")
        self.summary = QLabel()
        launch = QPushButton("Tre AI'yi aç")
        launch.clicked.connect(self.open_ai)
        layout.addWidget(self.status)
        layout.addWidget(self.summary)
        layout.addWidget(launch)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(30_000)
        self.refresh()

    def refresh(self):
        today = datetime.now()
        self.summary.setText(
            f"Bugün: {WEEKDAYS[today.weekday()]}, {today.day} {MONTHS[today.month - 1]}"
        )
        try:
            with urllib.request.urlopen("http://127.0.0.1:8767/healthz", timeout=2) as response:
                if response.status != 200:
                    raise urllib.error.URLError("Ajan yanıt vermedi.")
            self.status.setText("Tre AI: Çalışıyor")
        except (OSError, urllib.error.URLError):
            self.status.setText("Tre AI: Başlatılıyor")

    def open_ai(self):
        try:
            subprocess.Popen(["/usr/local/bin/tre-ai"], start_new_session=True)
        except OSError as error:
            self.status.setText(f"Tre AI açılamadı: {error}")


def main():
    application = QApplication(sys.argv)
    panel = TrePanel()
    screen = application.primaryScreen().availableGeometry()
    panel.move(screen.right() - panel.width() - 12, screen.top() + 12)
    panel.show()
    return application.exec_()


if __name__ == "__main__":
    raise SystemExit(main())
