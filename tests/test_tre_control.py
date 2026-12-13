import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


CONTROL_PATH = (
    Path(__file__).parents[1]
    / "archiso/airootfs/usr/local/bin/tre-control.py"
)
SPEC = importlib.util.spec_from_file_location("tre_control", CONTROL_PATH)
tre_control = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tre_control)


class TreControlConfigTests(unittest.TestCase):
    def test_loads_tre_ai_default_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "control.json"
            config_path.write_text(
                '{"url":"http://localhost:5173","port":5173,"autostart":true}',
                encoding="utf-8",
            )

            config = tre_control.load_config(config_path)

        self.assertEqual(config["port"], 5173)
        self.assertEqual(config["browser_behavior"], "kiosk")
        self.assertTrue(config["autostart"])

    def test_rejects_mismatched_application_port(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "control.json"
            config_path.write_text(
                '{"url":"http://localhost:5173","port":8080}',
                encoding="utf-8",
            )

            with self.assertRaises(tre_control.ControlError):
                tre_control.load_config(config_path)

    def test_rejects_nonstandard_application_port(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "control.json"
            config_path.write_text(
                '{"url":"http://localhost:8080","port":8080}',
                encoding="utf-8",
            )

            with self.assertRaisesRegex(tre_control.ControlError, "fixed at 5173"):
                tre_control.load_config(config_path)

    def test_launches_tre_ai_desktop_app_when_available(self):
        config = {"url": "http://localhost:5173"}

        with (
            patch.object(
                tre_control.shutil,
                "which",
                side_effect=lambda command: "/usr/local/bin/tre-ai" if command == "tre-ai" else None,
            ),
            patch.object(tre_control.subprocess, "Popen") as popen,
        ):
            tre_control.launch_tre_ai(config)

        popen.assert_called_once_with(
            ["/usr/local/bin/tre-ai"],
            start_new_session=True,
        )

    def test_falls_back_to_firefox_without_tre_ai_app(self):
        config = {
            "browser_behavior": "normal",
            "url": "http://localhost:5173",
        }

        with (
            patch.object(
                tre_control.shutil,
                "which",
                side_effect=lambda command: "/usr/bin/firefox" if command == "firefox" else None,
            ),
            patch.object(tre_control.subprocess, "Popen") as popen,
        ):
            tre_control.launch_tre_ai(config)

        popen.assert_called_once_with(
            ["/usr/bin/firefox", "--new-window", "http://localhost:5173"],
            start_new_session=True,
        )

    def test_rejects_file_operation_outside_home(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "home"
            home.mkdir()
            source = root / "outside.txt"
            source.write_text("protected", encoding="utf-8")

            with patch.object(Path, "home", return_value=home):
                with self.assertRaises(tre_control.ControlError):
                    tre_control.apply_file_operation(
                        {"action": "delete", "source": str(source)}
                    )


if __name__ == "__main__":
    unittest.main()
