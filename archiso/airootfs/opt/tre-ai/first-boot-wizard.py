#!/usr/bin/python3
"""Collect first-login profile details as local Tre AI user memories."""

import json
import os
import sys
import tempfile
from pathlib import Path

from PyQt5.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
)


MEMORIES_PATH = Path.home() / ".local/share/tre-ai/user_memories.json"
COMPLETION_PATH = MEMORIES_PATH.with_name("first-boot-complete")


class FirstBootWizard(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TreOS İlk Kurulum")
        self.setMinimumWidth(420)
        layout = QFormLayout(self)
        self.name = QLineEdit()
        self.interests = QLineEdit()
        self.interests.setPlaceholderText("Örn. müzik, yazılım, doğa")
        layout.addRow("Adınız:", self.name)
        layout.addRow("İlgi alanlarınız:", self.interests)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def save(self):
        name = self.name.text().strip()
        interests = [interest.strip() for interest in self.interests.text().split(",") if interest.strip()]
        if not name or len(name) > 100:
            QMessageBox.warning(self, "Eksik bilgi", "Adınızı girin (en fazla 100 karakter).")
            return
        if len(interests) > 20 or any(len(interest) > 100 for interest in interests):
            QMessageBox.warning(
                self,
                "Geçersiz ilgi alanı",
                "En fazla 20 ilgi alanı girin; her biri en fazla 100 karakter olabilir.",
            )
            return
        memories = [
            {
                "memory_type": "fact",
                "category": "Kullanıcı profili",
                "content": f"Kullanıcının adı {name}.",
                "importance": 8,
            },
            *(
                {
                    "memory_type": "interest",
                    "category": "İlgi alanı",
                    "content": interest,
                    "importance": 6,
                }
                for interest in interests
            ),
        ]
        MEMORIES_PATH.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        descriptor, temporary_path = tempfile.mkstemp(
            prefix=".user-memories-", dir=MEMORIES_PATH.parent
        )
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as memory_file:
                json.dump({"user_memories": memories}, memory_file, ensure_ascii=False)
                memory_file.write("\n")
            os.chmod(temporary_path, 0o600)
            os.replace(temporary_path, MEMORIES_PATH)
            COMPLETION_PATH.touch(mode=0o600, exist_ok=True)
        except OSError:
            Path(temporary_path).unlink(missing_ok=True)
            raise
        self.accept()


def main():
    if COMPLETION_PATH.exists():
        return 0
    application = QApplication(sys.argv)
    wizard = FirstBootWizard()
    return 0 if wizard.exec_() == QDialog.Accepted else 0


if __name__ == "__main__":
    raise SystemExit(main())
