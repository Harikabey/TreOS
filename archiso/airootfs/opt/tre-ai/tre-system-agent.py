#!/usr/bin/python3
"""Loopback-only TreOS system agent with an explicit, narrow operation API."""

import hmac
import json
import os
import re
import shlex
import secrets
import shutil
import socket
import stat
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


HOST = "127.0.0.1"
PORT = 8767
HOME = Path.home().resolve()
STATE_DIR = HOME / ".local/share/tre-ai"
TOKEN_PATH = STATE_DIR / "agent.token"
MAX_BODY_SIZE = 1024 * 1024
PACKAGE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9@._+-]{0,127}$")
READ_ONLY_COMMANDS = {"date", "df", "free", "ls", "pacman", "pwd", "uname", "whoami"}
FILE_CATEGORIES = {
    "Documents": {".doc", ".docx", ".odt", ".pdf", ".ppt", ".pptx", ".rtf", ".txt", ".xls", ".xlsx"},
    "Images": {".bmp", ".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"},
    "Audio": {".aac", ".flac", ".m4a", ".mp3", ".ogg", ".wav"},
    "Videos": {".avi", ".mkv", ".mov", ".mp4", ".webm"},
    "Archives": {".7z", ".bz2", ".gz", ".rar", ".tar", ".xz", ".zip"},
    "Applications": {".appimage", ".deb", ".pkg.tar.zst", ".rpm"},
}


class AgentError(Exception):
    pass


def ensure_token():
    if STATE_DIR.is_symlink():
        raise AgentError("Ajan veri dizini sembolik bağlantı olamaz.")
    if HOME not in STATE_DIR.resolve().parents:
        raise AgentError("Ajan veri dizini ev dizininizin dışında.")
    STATE_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(STATE_DIR, 0o700)
    try:
        descriptor = os.open(TOKEN_PATH, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        if TOKEN_PATH.is_symlink() or not stat.S_ISREG(TOKEN_PATH.stat().st_mode):
            raise AgentError("Ajan erişim anahtarı normal bir dosya olmalıdır.")
        if TOKEN_PATH.stat().st_uid != os.getuid():
            raise AgentError("Ajan erişim anahtarı bu kullanıcıya ait değil.")
        os.chmod(TOKEN_PATH, 0o600)
        token = TOKEN_PATH.read_text(encoding="ascii").strip()
        if len(token) < 32:
            raise AgentError("Ajan erişim anahtarı geçersiz.")
        return token
    with os.fdopen(descriptor, "w", encoding="ascii") as token_file:
        token = secrets.token_urlsafe(48)
        token_file.write(token)
    return token


def safe_path(value, must_exist=False):
    if not isinstance(value, str) or not value:
        raise AgentError("Dosya yolu boş olamaz.")
    candidate = Path(value).expanduser()
    if not candidate.is_absolute():
        candidate = HOME / candidate
    if candidate.is_symlink():
        raise AgentError("Sembolik bağlantılar üzerinden işlem yapılamaz.")
    path = candidate.resolve(strict=must_exist)
    if path == HOME or HOME not in path.parents:
        raise AgentError("Dosya işlemleri yalnızca ev dizininizde yapılabilir.")
    if must_exist and not path.exists():
        raise AgentError("Kaynak dosya bulunamadı.")
    return path


def run_command(command):
    if not isinstance(command, str) or len(command) > 2048:
        raise AgentError("Komut geçersiz veya çok uzun.")
    try:
        arguments = shlex.split(command)
    except ValueError as error:
        raise AgentError(f"Komut ayrıştırılamadı: {error}") from error
    if not arguments or arguments[0] not in READ_ONLY_COMMANDS:
        raise AgentError("Yalnızca izin verilen salt okunur sistem komutları çalıştırılabilir.")
    if any(character in command for character in (";", "|", "&", "`", "$", ">", "<", "\n")):
        raise AgentError("Kabuk işleçleri ve çoklu komutlar desteklenmez.")

    program = arguments[0]
    allowed = {
        "date": (1, 1),
        "df": (1, 2),
        "free": (1, 2),
        "ls": (1, 2),
        "pacman": (2, 3),
        "pwd": (1, 1),
        "uname": (1, 2),
        "whoami": (1, 1),
    }
    minimum, maximum = allowed[program]
    if program == "ls":
        maximum = 3
    if not minimum <= len(arguments) <= maximum:
        raise AgentError(f"{program} komutu bu biçimde kullanılamaz.")
    if program in {"date", "free", "pwd", "whoami"} and len(arguments) != 1:
        raise AgentError(f"{program} komutu bağımsız argüman kabul etmez.")
    if program == "pacman" and arguments[1] not in {"-Q", "-Ss"}:
        raise AgentError("pacman için yalnızca -Q ve -Ss salt okunur seçenekleri desteklenir.")
    if program == "pacman" and arguments[1] == "-Q" and len(arguments) != 2:
        raise AgentError("pacman -Q komutu ek argüman kabul etmez.")
    if program == "pacman" and arguments[1] == "-Ss" and len(arguments) != 3:
        raise AgentError("Paket aramak için pacman -Ss <ad> kullanın.")
    allowed_options = {
        "df": {"-h"},
        "free": {"-h"},
        "ls": {"-a", "-l", "-h", "-la", "-al", "-lh", "-lah", "-alh"},
        "uname": {"-a"},
        "pacman": {"-Q", "-Ss"},
    }
    for argument in arguments[1:]:
        if argument.startswith("-") and argument not in allowed_options.get(program, set()):
            raise AgentError("Bu komut seçeneğine izin verilmiyor.")
    if program == "ls":
        paths = [argument for argument in arguments[1:] if not argument.startswith("-")]
        if len(paths) > 1:
            raise AgentError("ls komutu tek bir ev dizini yolu kabul eder.")
        if paths:
            arguments[arguments.index(paths[0])] = str(safe_path(paths[0], must_exist=True))

    try:
        result = subprocess.run(
            arguments,
            cwd=HOME,
            check=False,
            capture_output=True,
            text=True,
            timeout=15,
            env={**os.environ, "PATH": "/usr/bin:/bin"},
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise AgentError(f"Komut çalıştırılamadı: {error}") from error
    return {
        "success": result.returncode == 0,
        "stdout": result.stdout[:65536],
        "stderr": result.stderr[:8192],
        "returncode": result.returncode,
    }


def file_operation(payload):
    if payload.get("confirmed") is not True:
        raise AgentError("Dosya değişikliği için kullanıcı onayı gereklidir.")
    action = payload.get("action")
    source = safe_path(payload.get("source"), must_exist=True)
    if source.is_symlink() or not (source.is_file() or source.is_dir()):
        raise AgentError("Yalnızca normal dosya ve dizinler desteklenir.")
    if action == "delete":
        if source.is_dir():
            shutil.rmtree(source)
        else:
            source.unlink()
        return {"success": True}
    if action not in {"copy", "move"}:
        raise AgentError("İşlem copy, move veya delete olmalıdır.")
    destination = safe_path(payload.get("destination"))
    if destination.exists() or not destination.parent.is_dir():
        raise AgentError("Hedef mevcut olmamalı ve üst dizini mevcut olmalıdır.")
    if source.is_dir() and source in destination.parents:
        raise AgentError("Bir dizin kendi altına kopyalanamaz veya taşınamaz.")
    if action == "copy":
        if source.is_dir():
            if any(path.is_symlink() for path in source.rglob("*")):
                raise AgentError("Sembolik bağlantı içeren dizinler kopyalanamaz.")
            shutil.copytree(source, destination, symlinks=False)
        else:
            shutil.copy2(source, destination)
    else:
        shutil.move(str(source), str(destination))
    return {"success": True}


def install_packages(payload):
    if payload.get("confirmed") is not True:
        raise AgentError("Paket kurulumu için kullanıcı onayı gereklidir.")
    packages = payload.get("packages")
    if (
        not isinstance(packages, list)
        or not 1 <= len(packages) <= 5
        or any(
            not isinstance(package, str)
            or not PACKAGE_NAME.fullmatch(package)
            or package.startswith("-")
            for package in packages
        )
    ):
        raise AgentError("En fazla beş geçerli paket adı belirtin.")
    return {"success": True, "packages": packages}


def organize_downloads(payload):
    if payload.get("confirmed") is not True:
        raise AgentError("İndirilenleri düzenlemek için kullanıcı onayı gereklidir.")
    downloads_candidate = HOME / "Downloads"
    if not downloads_candidate.exists():
        raise AgentError("İndirilenler klasörü bulunamadı.")
    downloads = safe_path(str(downloads_candidate), must_exist=True)
    if not downloads.is_dir():
        raise AgentError("İndirilenler klasörü bulunamadı.")
    moved = []
    for source in downloads.iterdir():
        if source.is_symlink() or not source.is_file():
            continue
        category = next(
            (name for name, extensions in FILE_CATEGORIES.items()
             if any(source.name.lower().endswith(extension) for extension in extensions)),
            "Other",
        )
        destination_dir = downloads / category
        if destination_dir.is_symlink():
            raise AgentError(f"{category} klasörü sembolik bağlantı olamaz.")
        if destination_dir.exists() and not destination_dir.is_dir():
            raise AgentError(f"{category} hedefi bir klasör değil.")
        destination_dir.mkdir(exist_ok=True)
        safe_path(str(destination_dir), must_exist=True)
        destination = destination_dir / source.name
        if destination.exists():
            continue
        shutil.move(str(source), str(destination))
        moved.append({"name": source.name, "category": category})
    return {"success": True, "moved": moved}


class AgentHandler(BaseHTTPRequestHandler):
    server_version = "TreSystemAgent/1"

    def log_message(self, format_string, *args):
        sys.stderr.write("Tre AI agent: " + format_string % args + "\n")

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def authorize(self):
        supplied = self.headers.get("Authorization", "")
        expected = f"Bearer {self.server.token}"
        if not hmac.compare_digest(supplied, expected):
            self.send_json(401, {"error": "Yetkisiz erişim."})
            return False
        if self.headers.get("Host", "") not in {"127.0.0.1:8767", "localhost:8767"}:
            self.send_json(403, {"error": "Geçersiz Host başlığı."})
            return False
        return True

    def read_payload(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as error:
            raise AgentError("İstek uzunluğu geçersiz.") from error
        if not 0 < length <= MAX_BODY_SIZE:
            raise AgentError("İstek gövdesi boş veya izin verilen boyutu aşıyor.")
        try:
            payload = json.loads(self.rfile.read(length))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise AgentError("İstek JSON biçiminde olmalıdır.") from error
        if not isinstance(payload, dict):
            raise AgentError("İstek bir JSON nesnesi olmalıdır.")
        return payload

    def do_GET(self):
        if self.path == "/healthz":
            self.send_json(200, {"status": "ok"})
            return
        if not self.authorize():
            return
        if self.path == "/v1/system":
            self.send_json(200, {
                "success": True,
                "hostname": socket.gethostname(),
                "home": str(HOME),
                "platform": sys.platform,
                "user": os.environ.get("USER", "treos"),
                "release": os.uname().release,
                "cpu_count": os.cpu_count(),
                "home_disk_free_bytes": shutil.disk_usage(HOME).free,
            })
        else:
            self.send_json(404, {"error": "Uç nokta bulunamadı."})

    def do_POST(self):
        if not self.authorize():
            return
        try:
            payload = self.read_payload()
            operations = {
                "/v1/command": lambda: run_command(payload.get("command")),
                "/v1/file-operation": lambda: file_operation(payload),
                "/v1/package-install": lambda: install_packages(payload),
                "/v1/organize-downloads": lambda: organize_downloads(payload),
            }
            operation = operations.get(self.path)
            if operation is None:
                self.send_json(404, {"error": "Uç nokta bulunamadı."})
                return
            self.send_json(200, operation())
        except AgentError as error:
            self.send_json(400, {"success": False, "error": str(error)})
        except ValueError as error:
            self.send_json(400, {"success": False, "error": str(error)})
        except OSError as error:
            self.send_json(500, {"success": False, "error": str(error)})


def main():
    try:
        token = ensure_token()
        server = ThreadingHTTPServer((HOST, PORT), AgentHandler)
        server.token = token
    except (AgentError, OSError) as error:
        print(f"Tre AI ajanı başlatılamadı: {error}", file=sys.stderr)
        return 1
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
