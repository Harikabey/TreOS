#!/usr/bin/python3

import shutil
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PyQt5.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


APPS = (
    ("Tre Not Defteri", "not-defteri", "not-defteri.py", "tre-not-defteri"),
    ("Tre Takvim", "takvim", "takvim.py", "tre-takvim"),
    (
        "Tre Hesap Makinesi",
        "hesap-makinesi",
        "hesap-makinesi.py",
        "tre-hesap-makinesi",
    ),
    (
        "Tre Dosya Yöneticisi",
        "dosya-yoneticisi",
        "dosya-yoneticisi.py",
        "tre-dosya-yoneticisi",
    ),
    ("Tre Terminal", "terminal", "terminal.py", "tre-terminal"),
    (
        "Tre Tarayıcı",
        "tre-tarayici",
        "tre-tarayici.py",
        "tre-tarayici",
        "policies.json",
    ),
)
DOWNLOAD_ROOT = "https://raw.githubusercontent.com/Harikabey/Tre-sure/main/apps"
MAX_DOWNLOAD_SIZE = 20 * 1024 * 1024


def download_app(folder, filename, destination):
    url = f"{DOWNLOAD_ROOT}/{folder}/{filename}"
    request = urllib.request.Request(url, headers={"User-Agent": "Tre-sure"})
    with urllib.request.urlopen(request, timeout=30) as response:
        final_url = urllib.parse.urlparse(response.geturl())
        if (
            final_url.scheme != "https"
            or final_url.hostname != "raw.githubusercontent.com"
        ):
            raise ValueError("İndirme beklenmeyen bir sunucuya yönlendirildi.")
        payload = response.read(MAX_DOWNLOAD_SIZE + 1)

    if not payload:
        raise ValueError("İndirilen dosya boş.")
    if len(payload) > MAX_DOWNLOAD_SIZE:
        raise ValueError("İndirilen dosya izin verilen boyutu aşıyor.")
    destination.write_bytes(payload)


class TreSureWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Tre-sure")
        self.setMinimumSize(520, 390)
        self.resize(580, 430)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(22, 18, 22, 20)
        layout.setSpacing(12)

        title = QLabel("Tre-sure")
        title.setStyleSheet("font-size: 20px; font-weight: bold;")
        subtitle = QLabel("TreOS uygulama mağazası")
        subtitle.setStyleSheet("color: #555;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setFrameShadow(QFrame.Sunken)
        layout.addWidget(separator)

        for app in APPS:
            app_name, folder, filename, executable, *sidecars = app
            row = QFrame()
            row.setFrameShape(QFrame.StyledPanel)
            row.setStyleSheet(
                "QFrame { background: #f0f0f0; border: 1px solid #c8c8c8; }"
            )
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(12, 8, 10, 8)

            name_label = QLabel(app_name)
            name_label.setStyleSheet(
                "QLabel { background: transparent; border: none; }"
            )
            install_button = QPushButton("Yükle")
            install_button.clicked.connect(
                lambda checked=False,
                values=(app_name, folder, filename, executable, sidecars),
                button=install_button: self.install_app(*values, button)
            )
            row_layout.addWidget(name_label)
            row_layout.addStretch()
            row_layout.addWidget(install_button)
            layout.addWidget(row)

        layout.addStretch()
        self.setCentralWidget(central)

    def install_app(self, app_name, folder, filename, executable, sidecars, button):
        button.setEnabled(False)
        QApplication.processEvents()
        try:
            pkexec = shutil.which("pkexec")
            if not pkexec:
                raise FileNotFoundError(
                    "Yönetici yetkilendirme aracı (pkexec) bulunamadı."
                )

            with tempfile.TemporaryDirectory(prefix="tre-sure-") as directory:
                downloaded_file = Path(directory) / filename
                download_app(folder, filename, downloaded_file)
                if filename == "tre-tarayici.py" and (
                    b"QApplication.setAttribute(Qt.AA_UseSoftwareOpenGL, True)"
                    not in downloaded_file.read_bytes()
                ):
                    raise ValueError(
                        "Tre Tarayıcı yazılım OpenGL uyumluluk ayarı içermiyor."
                    )
                downloaded_sidecars = []
                for sidecar in sidecars:
                    sidecar_file = Path(directory) / sidecar
                    download_app(folder, sidecar, sidecar_file)
                    downloaded_sidecars.append(sidecar_file)

                installed_file = Path("/usr/local/bin") / f"{executable}.py"
                subprocess.run(
                    [
                        pkexec,
                        "/usr/bin/install",
                        "-m",
                        "755",
                        str(downloaded_file),
                        str(installed_file),
                    ],
                    check=True,
                    timeout=60,
                )
                for sidecar_file in downloaded_sidecars:
                    subprocess.run(
                        [
                            pkexec,
                            "/usr/bin/install",
                            "-m",
                            "644",
                            str(sidecar_file),
                            str(installed_file.parent / sidecar_file.name),
                        ],
                        check=True,
                        timeout=60,
                    )

            desktop_dir = Path.home() / "Desktop"
            desktop_dir.mkdir(parents=True, exist_ok=True)
            shortcut = desktop_dir / f"{executable}.desktop"
            shortcut.write_text(
                "[Desktop Entry]\n"
                "Type=Application\n"
                f"Name={app_name}\n"
                f"Exec=/usr/bin/python3 /usr/local/bin/{executable}.py\n"
                "Icon=applications-other\n"
                "Terminal=false\n"
                "Categories=Utility;\n",
                encoding="utf-8",
            )
            shortcut.chmod(0o755)
            QMessageBox.information(self, "Yükleme tamamlandı", f"{app_name} yüklendi.")
        except (
            OSError,
            urllib.error.URLError,
            ValueError,
            subprocess.CalledProcessError,
            subprocess.TimeoutExpired,
        ) as error:
            QMessageBox.critical(
                self, "Yükleme başarısız", f"{app_name} yüklenemedi:\n{error}"
            )
        finally:
            button.setEnabled(True)


def main():
    application = QApplication([])
    window = TreSureWindow()
    window.show()
    return application.exec_()


if __name__ == "__main__":
    raise SystemExit(main())
