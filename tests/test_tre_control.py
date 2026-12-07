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
