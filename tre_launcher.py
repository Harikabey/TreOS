#!/usr/bin/env python3
"""Install or run the payload described by a .tre ZIP archive."""

import argparse
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import PurePosixPath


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
        manifests = [
            item for item in archive.infolist() if item.filename == "manifest.json"
        ]
        if len(manifests) != 1:
            raise TreError("Arşiv kökünde tam olarak bir manifest.json bulunmalı.")

        try:
            manifest = json.loads(archive.read(manifests[0]).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise TreError(f"manifest.json okunamadı: {error}") from error

        if not isinstance(manifest, dict):
            raise TreError("manifest.json bir JSON nesnesi olmalı.")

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

        payloads = [item for item in archive.infolist() if item.filename == payload_name]
        if len(payloads) != 1 or payloads[0].is_dir():
            raise TreError(f'Arşivde "{payload_name}" dosyası tam olarak bir kez bulunmalı.')

        extracted_path = f"{temp_dir}/{payload_path.name}"
        try:
            with archive.open(payloads[0]) as source, open(
                extracted_path, "wb"
            ) as destination:
                while chunk := source.read(1024 * 1024):
                    destination.write(chunk)
        except (OSError, zipfile.BadZipFile, RuntimeError) as error:
            raise TreError(f"Arşiv içeriği çıkartılamadı: {error}") from error

    return app_type, extracted_path


def run_tre(archive_path: str) -> int:
    try:
        with tempfile.TemporaryDirectory(prefix="treos-") as temp_dir:
            app_type, payload_path = load_payload(archive_path, temp_dir)
            command = (
                ["wine", payload_path]
                if app_type == "exe"
                else ["waydroid", "app", "install", payload_path]
            )
            result = subprocess.run(command, check=False)
            if result.returncode:
                print(
                    f"Uygulama baslatilamadi (cikis kodu: {result.returncode}).",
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
