#!/usr/bin/env python3
"""Install or run the payload described by a .tre ZIP archive."""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import PurePosixPath

MAX_MANIFEST_SIZE = 1 * 1024 * 1024
MAX_TOTAL_FILE_SIZE = 2 * 1024 * 1024 * 1024
MAX_FILE_SIZE = 1 * 1024 * 1024 * 1024


class TreError(Exception):
    """A user-correctable .tre archive or runtime error."""


def load_payload(archive_path: str, temp_dir: str) -> tuple[str, str]:
    if not archive_path.lower().endswith(".tre"):
        raise TreError("Dosya uzantısı .tre olmalı.")

    try:
        archive = zipfile.ZipFile(archive_path)
    except (OSError, zipfile.BadZipFile) as error:
        raise TreError(f".tre dosyası açılamadı: {error}") from error

    with archive:
        archive_files = archive.infolist()
        manifests = [item for item in archive_files if item.filename == "manifest.json"]
        if len(manifests) != 1:
            raise TreError("Arşiv kökünde tam olarak bir manifest.json bulunmalı.")
        if manifests[0].file_size > MAX_MANIFEST_SIZE:
            raise TreError("manifest.json boyutu 1 MB sınırını aşamaz.")

        total_size = 0
        for item in archive_files:
            if item.is_dir():
                continue
            if item.file_size > MAX_FILE_SIZE:
                raise TreError("Arşivdeki tek bir dosya 1 GB sınırını aşamaz.")
            total_size += item.file_size
            if total_size > MAX_TOTAL_FILE_SIZE:
                raise TreError("Arşivdeki toplam dosya boyutu 2 GB sınırını aşamaz.")

        try:
            with archive.open(manifests[0]) as source:
                manifest_data = source.read(MAX_MANIFEST_SIZE + 1)
            if len(manifest_data) > MAX_MANIFEST_SIZE:
                raise TreError("manifest.json boyutu 1 MB sınırını aşamaz.")
            manifest = json.loads(manifest_data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise TreError(f"manifest.json okunamadı: {error}") from error

        if not isinstance(manifest, dict):
            raise TreError("manifest.json bir JSON nesnesi olmalı.")

        expected_sha256 = manifest.get("sha256")
        if "sha256" in manifest:
            if not isinstance(expected_sha256, str) or len(expected_sha256) != 64:
                raise TreError('Manifest içindeki "sha256" değeri geçersiz.')
            if any(
                character not in "0123456789abcdefABCDEF"
                for character in expected_sha256
            ):
                raise TreError('Manifest içindeki "sha256" değeri geçersiz.')

        app_type = manifest.get("type")
        if app_type not in ("exe", "apk"):
            raise TreError('Manifest "type" değeri "exe" veya "apk" olmalı.')

        payload_name = manifest.get("file")
        if not isinstance(payload_name, str) or not payload_name:
            raise TreError('Manifest içinde boş olmayan bir "file" yolu bulunmalı.')
        if "\\" in payload_name or "\x00" in payload_name:
            raise TreError("Manifest dosya yolu geçersiz.")

        payload_path = PurePosixPath(payload_name)
        if payload_path.is_absolute() or any(
            part in ("", ".", "..") for part in payload_name.split("/")
        ):
            raise TreError("Manifest dosya yolu arşiv dışına çıkamaz.")

        payloads = [item for item in archive_files if item.filename == payload_name]
        if len(payloads) != 1 or payloads[0].is_dir():
            raise TreError(f'Arşivde "{payload_name}" dosyası tam olarak bir kez bulunmalı.')

        extracted_path = f"{temp_dir}/{payload_path.name}"
        payload_hash = hashlib.sha256()
        extracted_size = 0
        try:
            with archive.open(payloads[0]) as source, open(
                extracted_path, "wb"
            ) as destination:
                while chunk := source.read(1024 * 1024):
                    extracted_size += len(chunk)
                    if extracted_size > MAX_FILE_SIZE:
                        raise TreError("Çıkartılan dosya 1 GB sınırını aşamaz.")
                    destination.write(chunk)
                    payload_hash.update(chunk)
        except (OSError, zipfile.BadZipFile, RuntimeError) as error:
            raise TreError(f"Arşiv içeriği çıkartılamadı: {error}") from error

        if (
            expected_sha256 is not None
            and payload_hash.hexdigest().lower() != expected_sha256.lower()
        ):
            raise TreError('Çıkartılan dosyanın SHA-256 değeri manifest ile eşleşmiyor.')

    return app_type, extracted_path


def run_tre(archive_path: str) -> int:
    try:
        with tempfile.TemporaryDirectory(prefix="treos-") as temp_dir:
            app_type, payload_path = load_payload(archive_path, temp_dir)
            commands = (
                [("wine", ["wine", payload_path])]
                if app_type == "exe"
                else [
                    ("APK kurulumu", ["waydroid", "app", "install", payload_path]),
                    ("APK başlatma", ["waydroid", "app", "launch", payload_path]),
                ]
            )
            for stage, command in commands:
                result = subprocess.run(command, check=False)
                if result.returncode:
                    print(
                        f"{stage} başarısız oldu (çıkış kodu: {result.returncode}).",
                        file=sys.stderr,
                    )
                    return result.returncode
        return 0
    except TreError as error:
        print(f"TreOS: {error}", file=sys.stderr)
        return 1
    except FileNotFoundError as error:
        print(f"TreOS: Gerekli komut bulunamadi: {error.filename}", file=sys.stderr)
        return 1
    except (OSError, zipfile.BadZipFile, json.JSONDecodeError) as error:
        print(f"TreOS: Islem tamamlanamadi: {error}", file=sys.stderr)
        return 1


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Bir .tre paketini Wine veya Waydroid ile çalıştırır."
    )
    parser.add_argument("archive", help="manifest.json içeren .tre dosyası")
    args = parser.parse_args()
    return run_tre(args.archive)


if __name__ == "__main__":
    raise SystemExit(main())
