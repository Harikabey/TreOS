import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


AGENT_PATH = (
    Path(__file__).parents[1]
    / "archiso/airootfs/opt/tre-ai/tre-system-agent.py"
)
SPEC = importlib.util.spec_from_file_location("tre_system_agent", AGENT_PATH)
agent = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(agent)


class TreSystemAgentTests(unittest.TestCase):
    def test_runs_read_only_command_without_shell(self):
        with patch.object(agent.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = "treos\n"
            run.return_value.stderr = ""
            result = agent.run_command("whoami")

        self.assertTrue(result["success"])
        run.assert_called_once()
        self.assertEqual(run.call_args.args[0], ["whoami"])
        self.assertNotIn("shell", run.call_args.kwargs)

    def test_rejects_shell_metacharacters(self):
        with self.assertRaisesRegex(agent.AgentError, "Kabuk işleçleri"):
            agent.run_command("ls /home; rm -rf /")

    def test_rejects_unapproved_commands(self):
        with self.assertRaisesRegex(agent.AgentError, "izin verilen"):
            agent.run_command("rm important.txt")

    def test_file_changes_require_confirmation(self):
        with self.assertRaisesRegex(agent.AgentError, "onayı gereklidir"):
            agent.file_operation({"action": "delete", "source": "/tmp/file"})

    def test_file_operations_are_home_scoped(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "home"
            home.mkdir()
            outside_file = root / "outside.txt"
            outside_file.write_text("protected", encoding="utf-8")
            with (
                patch.object(agent, "HOME", home),
                self.assertRaisesRegex(agent.AgentError, "ev dizininizde"),
            ):
                agent.file_operation({
                    "action": "delete",
                    "source": str(outside_file),
                    "confirmed": True,
                })

    def test_package_install_rejects_command_injection(self):
        with self.assertRaisesRegex(agent.AgentError, "geçerli paket adı"):
            agent.install_packages({
                "packages": ["vlc; rm -rf /"],
                "confirmed": True,
            })

    def test_package_install_returns_only_validated_names(self):
        self.assertEqual(
            agent.install_packages({"packages": ["vlc"], "confirmed": True}),
            {"success": True, "packages": ["vlc"]},
        )

    def test_organizes_downloads_into_type_folders(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            downloads = home / "Downloads"
            downloads.mkdir()
            (downloads / "movie.mp4").write_bytes(b"video")
            with patch.object(agent, "HOME", home):
                result = agent.organize_downloads({"confirmed": True})

            self.assertEqual(result["moved"], [{"name": "movie.mp4", "category": "Videos"}])
            self.assertTrue((downloads / "Videos/movie.mp4").is_file())

    def test_organize_downloads_rejects_symlinked_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "home"
            outside = root / "outside"
            home.mkdir()
            outside.mkdir()
            (home / "Downloads").symlink_to(outside, target_is_directory=True)
            with (
                patch.object(agent, "HOME", home),
                self.assertRaisesRegex(agent.AgentError, "Sembolik bağlantılar"),
            ):
                agent.organize_downloads({"confirmed": True})


if __name__ == "__main__":
    unittest.main()
