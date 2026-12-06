import hashlib
import json
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import tre_launcher


class LoadPayloadTests(unittest.TestCase):
    def create_archive(self, directory, manifest, extra_files=None):
        archive_path = Path(directory) / "app.tre"
        with zipfile.ZipFile(archive_path, "w") as archive:
            archive.writestr("manifest.json", json.dumps(manifest))
            archive.writestr("app.apk", b"payload")
            for name, contents in extra_files or []:
                archive.writestr(name, contents)
        return archive_path

    def test_verifies_payload_sha256(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = self.create_archive(
                directory,
                {
                    "type": "apk",
                    "file": "app.apk",
                    "sha256": hashlib.sha256(b"payload").hexdigest(),
                    "package": "org.example.app",
                },
            )
            app_type, payload_path, package_name = tre_launcher.load_payload(
                str(archive_path), directory
            )
            self.assertEqual(app_type, "apk")
            self.assertEqual(package_name, "org.example.app")
            self.assertEqual(Path(payload_path).read_bytes(), b"payload")

    def test_rejects_mismatched_sha256(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = self.create_archive(
                directory,
                {
                    "type": "apk",
                    "file": "app.apk",
                    "sha256": "0" * 64,
                    "package": "org.example.app",
                },
            )
            with self.assertRaises(tre_launcher.TreError):
                tre_launcher.load_payload(str(archive_path), directory)

    def test_rejects_manifest_over_size_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = Path(directory) / "large.tre"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr(
                    "manifest.json", b"x" * (tre_launcher.MAX_MANIFEST_SIZE + 1)
                )
            with self.assertRaises(tre_launcher.TreError):
                tre_launcher.load_payload(str(archive_path), directory)

    def test_rejects_file_over_size_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = self.create_archive(
                directory, {"type": "apk", "file": "app.apk"}
            )
            original_infolist = zipfile.ZipFile.infolist

            def oversized_infolist(archive):
                files = original_infolist(archive)
                files[-1].file_size = tre_launcher.MAX_FILE_SIZE + 1
                return files

            with patch.object(zipfile.ZipFile, "infolist", oversized_infolist):
                with self.assertRaises(tre_launcher.TreError):
                    tre_launcher.load_payload(str(archive_path), directory)

    def test_rejects_total_size_over_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = self.create_archive(
                directory,
                {"type": "apk", "file": "app.apk"},
                [("extra.bin", b"extra")],
            )
            original_infolist = zipfile.ZipFile.infolist

            def oversized_infolist(archive):
                files = original_infolist(archive)
                files[1].file_size = tre_launcher.MAX_FILE_SIZE
                files[2].file_size = tre_launcher.MAX_FILE_SIZE
                return files

            with patch.object(zipfile.ZipFile, "infolist", oversized_infolist):
                with self.assertRaises(tre_launcher.TreError):
                    tre_launcher.load_payload(str(archive_path), directory)

    def test_requires_apk_package_name(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = self.create_archive(
                directory, {"type": "apk", "file": "app.apk"}
            )
            with self.assertRaises(tre_launcher.TreError):
                tre_launcher.load_payload(str(archive_path), directory)

    def test_rejects_invalid_package_name(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = self.create_archive(
                directory,
                {"type": "apk", "file": "app.apk", "package": "bad/package"},
            )
            with self.assertRaises(tre_launcher.TreError):
                tre_launcher.load_payload(str(archive_path), directory)

    def test_rejects_duplicate_manifest_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = Path(directory) / "duplicate.tre"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr(
                    "manifest.json",
                    '{"type":"apk","type":"exe","file":"app.apk","package":"org.example.app"}',
                )
                archive.writestr("app.apk", b"payload")
            with self.assertRaises(tre_launcher.TreError):
                tre_launcher.load_payload(str(archive_path), directory)

    def test_rejects_zip_slip_payload_path(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = Path(directory) / "escape.tre"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr(
                    "manifest.json",
                    json.dumps(
                        {
                            "type": "exe",
                            "file": "../escape.exe",
                        }
                    ),
                )
                archive.writestr("../escape.exe", b"payload")
            with self.assertRaises(tre_launcher.TreError):
                tre_launcher.load_payload(str(archive_path), directory)


class RunTreTests(unittest.TestCase):
    def test_installs_apk_before_launching_it(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = Path(directory) / "app.tre"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr(
                    "manifest.json",
                    json.dumps(
                        {
                            "type": "apk",
                            "file": "app.apk",
                            "package": "org.example.app",
                        }
                    ),
                )
                archive.writestr("app.apk", b"payload")

            with patch(
                "tre_launcher.subprocess.run",
                side_effect=[
                    subprocess.CompletedProcess([], 0),
                    subprocess.CompletedProcess([], 0),
                ],
            ) as run:
                self.assertEqual(tre_launcher.run_tre(str(archive_path)), 0)

            install_command = run.call_args_list[0].args[0]
            launch_command = run.call_args_list[1].args[0]
            self.assertEqual(install_command[:3], ["waydroid", "app", "install"])
            self.assertEqual(launch_command[:3], ["waydroid", "app", "launch"])
            self.assertEqual(launch_command[3], "org.example.app")


if __name__ == "__main__":
    unittest.main()
