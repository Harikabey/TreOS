#!/usr/bin/python3
"""A small home-directory file manager with confirmed Tre AI organization."""

import json
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

from PyQt5.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


HOME = Path.home().resolve()
AGENT_URL = "http://127.0.0.1:8767"
TOKEN_PATH = HOME / ".local/share/tre-ai/agent.token"


def safe_path(path):
    candidate = Path(path)
    if candidate.is_symlink():
        raise ValueError("Sembolik bağlantılarla işlem yapılamaz.")
    resolved = candidate.resolve()
    if resolved == HOME or HOME not in resolved.parents:
        raise ValueError("Dosya işlemleri ev dizininizle sınırlandırılmıştır.")
    return resolved


class TreFileManager(QMainWindow):
    def __init__(self):
        super().__init__()
        self.current_dir = HOME
        self.setWindowTitle("Tre Dosya Yöneticisi")
        self.resize(820, 560)
        self.setStyleSheet(
            "QMainWindow, QWidget { background: #eeeeee; color: #242424; }"
            "QPushButton { background: #dedede; border: 1px solid #aaa; padding: 6px 12px; }"
            "QTableWidget { background: #fafafa; gridline-color: #d0d0d0; }"
        )

        central = QWidget()
        layout = QVBoxLayout(central)
        toolbar = QHBoxLayout()
        self.location = QLabel()
        parent_button = QPushButton("Üst klasör")
        parent_button.clicked.connect(self.open_parent)
        toolbar.addWidget(parent_button)
        toolbar.addWidget(self.location, 1)
        layout.addLayout(toolbar)

        self.files = QTableWidget(0, 2)
        self.files.setHorizontalHeaderLabels(["Ad", "Tür"])
        self.files.setSelectionBehavior(QTableWidget.SelectRows)
        self.files.setEditTriggers(QTableWidget.NoEditTriggers)
        self.files.cellDoubleClicked.connect(self.open_entry)
        self.files.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.files)

        actions = QHBoxLayout()
        for label, callback in (
            ("Kopyala", self.copy_selected),
            ("Taşı", self.move_selected),
            ("Sil", self.delete_selected),
            ("İndirilenler'i Tre AI ile düzenle", self.organize_downloads),
        ):
            button = QPushButton(label)
            button.clicked.connect(callback)
            actions.addWidget(button)
        layout.addLayout(actions)
        self.setCentralWidget(central)
        self.refresh()

    def refresh(self):
        self.location.setText(str(self.current_dir))
        self.files.setRowCount(0)
        for entry in sorted(self.current_dir.iterdir(), key=lambda item: (not item.is_dir(), item.name.casefold())):
            if entry.is_symlink():
                continue
            row = self.files.rowCount()
            self.files.insertRow(row)
            self.files.setItem(row, 0, QTableWidgetItem(entry.name))
            self.files.setItem(row, 1, QTableWidgetItem("Klasör" if entry.is_dir() else "Dosya"))

    def selected_path(self):
        row = self.files.currentRow()
        if row < 0:
            raise ValueError("Önce bir dosya veya klasör seçin.")
        name = self.files.item(row, 0).text()
        return safe_path(self.current_dir / name)

    def open_entry(self, row, _column):
        try:
            name = self.files.item(row, 0).text()
            path = safe_path(self.current_dir / name)
            if path.is_dir():
                self.current_dir = path
                self.refresh()
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Klasör açılamadı", str(error))

    def open_parent(self):
        parent = self.current_dir.parent
        if parent == HOME or HOME in parent.parents:
            self.current_dir = parent
            self.refresh()

    def run_file_action(self, action):
        try:
            source = self.selected_path()
            if action == "delete":
                prompt = f"Bu öğe kalıcı olarak silinsin mi?\n\n{source}"
                destination = None
            else:
                prompt = f"{source.name} öğesi kopyalansın mı?" if action == "copy" else f"{source.name} taşınsın mı?"
                target_dir = QFileDialog.getExistingDirectory(
                    self, "Hedef klasör seçin", str(self.current_dir)
                )
                if not target_dir:
                    return
                destination = safe_path(Path(target_dir) / source.name)
                if destination.exists():
                    raise ValueError("Hedefte aynı adlı dosya veya klasör zaten var.")
            if QMessageBox.question(self, "İşlemi onayla", prompt) != QMessageBox.Yes:
                return

            if action == "delete":
                if source.is_dir():
                    shutil.rmtree(source)
                else:
                    source.unlink()
            elif action == "copy":
                if source.is_dir():
                    if any(path.is_symlink() for path in source.rglob("*")):
                        raise ValueError("Sembolik bağlantı içeren klasörler kopyalanamaz.")
                    shutil.copytree(source, destination, symlinks=False)
                else:
                    shutil.copy2(source, destination)
            else:
                shutil.move(str(source), str(destination))
            self.refresh()
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, "Dosya işlemi başarısız", str(error))

    def copy_selected(self):
        self.run_file_action("copy")

    def move_selected(self):
        self.run_file_action("move")

    def delete_selected(self):
        self.run_file_action("delete")

    def organize_downloads(self):
        downloads = HOME / "Downloads"
        if not downloads.is_dir():
            QMessageBox.warning(self, "Tre AI", "İndirilenler klasörü bulunamadı.")
            return
        if QMessageBox.question(
            self,
            "Tre AI ile düzenle",
            "İndirilenler içindeki dosyalar türlerine göre alt klasörlere taşınacak. Devam edilsin mi?",
        ) != QMessageBox.Yes:
            return
        try:
            token = TOKEN_PATH.read_text(encoding="ascii").strip()
            request = urllib.request.Request(
                f"{AGENT_URL}/v1/organize-downloads",
                data=json.dumps({"confirmed": True}).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                    "Host": "127.0.0.1:8767",
                },
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                result = json.load(response)
            subprocess.Popen(["/usr/local/bin/tre-ai"], start_new_session=True)
            QMessageBox.information(
                self,
                "Tre AI",
                f"Tre AI dosyaları kategorilere ayırdı: {len(result.get('moved', []))} dosya taşındı.",
            )
            self.current_dir = downloads
            self.refresh()
        except (OSError, urllib.error.URLError, json.JSONDecodeError, KeyError) as error:
            QMessageBox.critical(self, "Tre AI çalıştırılamadı", str(error))


def main():
    application = QApplication(sys.argv)
    application.setStyle("Fusion")
    window = TreFileManager()
    window.show()
    return application.exec_()


if __name__ == "__main__":
    raise SystemExit(main())
