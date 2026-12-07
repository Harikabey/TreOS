#!/usr/bin/python3
"""Apply TreOS desktop preferences and optionally open the Tre AI web app."""

import argparse
import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit


SYSTEM_CONFIG = Path("/etc/treos/tre-control.json")
ALLOWED_KEYS = {
    "url",
    "port",
    "browser_behavior",
    "wallpaper",
    "theme",
    "color_scheme",
    "icon_theme",
    "terminal_command",
    "file_operation",
    "autostart",
    "update_timer",
}


class ControlError(Exception):
    """A configuration or desktop integration error."""


def reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ControlError(f'Duplicate JSON key: "{key}"')
        result[key] = value
    return result


def reject_non_json_constant(value):
    raise ControlError(f"Invalid JSON value: {value}")


def load_config(path):
    try:
        with path.open(encoding="utf-8") as config_file:
            config = json.load(
                config_file,
                object_pairs_hook=reject_duplicate_keys,
                parse_constant=reject_non_json_constant,
            )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ControlError(f"Could not read configuration {path}: {error}") from error

    if not isinstance(config, dict):
        raise ControlError("Configuration must be a JSON object.")
    unknown_keys = set(config) - ALLOWED_KEYS
    if unknown_keys:
        raise ControlError(f"Unsupported setting(s): {', '.join(sorted(unknown_keys))}")

    port = config.get("port", 5173)
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ControlError('"port" must be an integer from 1 to 65535.')

    url = config.get("url", f"http://localhost:{port}")
    if not isinstance(url, str):
        raise ControlError('"url" must be a string.')
    try:
        parsed_url = urlsplit(url)
    except ValueError as error:
        raise ControlError(f'"url" is invalid: {error}') from error
    if (
        parsed_url.scheme not in ("http", "https")
        or not parsed_url.hostname
        or parsed_url.username
        or parsed_url.password
    ):
        raise ControlError('"url" must be an HTTP(S) URL without user information.')
    try:
        url_port = parsed_url.port
    except ValueError as error:
        raise ControlError(f'"url" has an invalid port: {error}') from error
    effective_url_port = url_port or (443 if parsed_url.scheme == "https" else 80)
    if effective_url_port != port:
        raise ControlError('"url" port must match "port".')

    behavior = config.get("browser_behavior", "kiosk")
    if behavior not in ("kiosk", "normal"):
        raise ControlError('"browser_behavior" must be "kiosk" or "normal".')
    if "autostart" in config and not isinstance(config["autostart"], bool):
        raise ControlError('"autostart" must be a boolean.')
    if config.get("update_timer", "daily") != "daily":
        raise ControlError('"update_timer" currently supports only "daily".')

    for key in ("wallpaper", "theme", "color_scheme", "icon_theme", "terminal_command"):
        if key in config and (not isinstance(config[key], str) or not config[key].strip()):
            raise ControlError(f'"{key}" must be a non-empty string.')

    if "file_operation" in config:
        operation = config["file_operation"]
        if not isinstance(operation, dict):
            raise ControlError('"file_operation" must be a JSON object.')
        action = operation.get("action")
        expected_keys = {"action", "source"} if action == "delete" else {
            "action",
            "source",
            "destination",
        }
        if action not in ("copy", "move", "delete") or set(operation) != expected_keys:
            raise ControlError(
                '"file_operation" must specify action, source, and (except for '
                "delete) destination."
            )
        path_keys = expected_keys - {"action"}
        if any(
            not isinstance(operation[key], str) or not operation[key]
            for key in path_keys
        ):
            raise ControlError('"file_operation" paths must be non-empty strings.')

    config["url"] = url
    config["port"] = port
    config["browser_behavior"] = behavior
    config["autostart"] = config.get("autostart", True)
    return config


def run_checked(command):
    try:
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError as error:
        raise ControlError(
            f"Command failed with exit code {error.returncode}: {command[0]}"
        ) from error
    except FileNotFoundError as error:
        raise ControlError(f"Required command not found: {command[0]}") from error


def ask_confirmation(message):
    try:
        result = subprocess.run(
            ["kdialog", "--title", "TreOS Confirmation", "--yesno", message],
            check=False,
        )
    except FileNotFoundError as error:
        raise ControlError("kdialog is required to confirm this operation.") from error
    return result.returncode == 0


def apply_file_operation(operation):
    home = Path.home().resolve()

    def safe_path(value):
        path = Path(value).expanduser()
        if path.is_symlink():
            raise ControlError("File operations do not follow symbolic links.")
        resolved = path.resolve()
        if resolved == home or home not in resolved.parents:
            raise ControlError(
                "File operations are restricted to files under your home directory."
            )
        return resolved

    source = safe_path(operation["source"])
    if not source.is_file():
        raise ControlError("The file operation source must be an existing regular file.")

    action = operation["action"]
    if action == "delete":
        message = f"Delete this file permanently?\n{source}"
        destination = None
    else:
        destination = safe_path(operation["destination"])
        if destination.exists() or not destination.parent.is_dir():
            raise ControlError(
                "The destination must not exist and its parent directory must exist."
            )
        message = f"{action.title()} this file?\n{source}\n\nTo:\n{destination}"

    if not ask_confirmation(message):
        return

    try:
        if action == "copy":
            shutil.copy2(source, destination)
        elif action == "move":
            shutil.move(str(source), str(destination))
        else:
            source.unlink()
    except OSError as error:
        raise ControlError(f"File operation failed: {error}") from error


def apply_settings(config):
    wallpaper = config.get("wallpaper")
    if wallpaper:
        image = Path(wallpaper).expanduser()
        if not image.is_file():
            raise ControlError(f"Wallpaper image does not exist: {image}")
        run_checked(["plasma-apply-wallpaperimage", str(image)])

    theme = config.get("theme")
    if theme:
        global_theme = (
            "org.kde.breeze.desktop"
            if theme in ("BreezeLight", "BreezeDark")
            else theme
        )
        run_checked(["lookandfeeltool", "--apply", global_theme])

    color_scheme = config.get("color_scheme")
    if not color_scheme and theme in ("BreezeLight", "BreezeDark"):
        color_scheme = theme
    if color_scheme:
        run_checked(["plasma-apply-colorscheme", color_scheme])

    icon_theme = config.get("icon_theme")
    if icon_theme:
        run_checked(
            [
                "kwriteconfig6",
                "--file",
                "kdeglobals",
                "--group",
                "Icons",
                "--key",
                "Theme",
                icon_theme,
            ]
        )

    command = config.get("terminal_command")
    if command and ask_confirmation(f"Run this command in Konsole?\n\n{command}"):
        try:
            subprocess.Popen(
                ["konsole", "--hold", "-e", "/bin/bash", "-lc", command],
                start_new_session=True,
            )
        except OSError as error:
            raise ControlError(f"Could not start Konsole: {error}") from error

    operation = config.get("file_operation")
    if operation:
        apply_file_operation(operation)


def wait_for_app(url):
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2):
                return
        except (urllib.error.URLError, TimeoutError):
            time.sleep(2)
    raise ControlError(f"Tre AI did not become available at {url} within 120 seconds.")


def launch_browser(config):
    browser_id = ""
    try:
        result = subprocess.run(
            ["xdg-settings", "get", "default-web-browser"],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            browser_id = result.stdout.strip().lower()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    browser = None
    if "firefox" in browser_id or not browser_id:
        browser = shutil.which("firefox")
    elif "chromium" in browser_id:
        browser = shutil.which("chromium")
    elif "chrome" in browser_id:
        browser = shutil.which("google-chrome") or shutil.which("google-chrome-stable")

    if browser and config["browser_behavior"] == "kiosk":
        command = [browser, "--kiosk", config["url"]]
    else:
        opener = shutil.which("xdg-open")
        if not opener:
            raise ControlError("Could not find a supported default browser or xdg-open.")
        command = [opener, config["url"]]
        if config["browser_behavior"] == "kiosk":
            print(
                "The configured default browser does not support a TreOS kiosk launch; "
                "opening it normally.",
                file=sys.stderr,
            )
    try:
        subprocess.Popen(command, start_new_session=True)
    except OSError as error:
        raise ControlError(f"Could not open Tre AI in the browser: {error}") from error


def main():
    parser = argparse.ArgumentParser(description="Apply TreOS JSON desktop settings.")
    parser.add_argument("--config", type=Path, help="Path to a TreOS JSON settings file")
    parser.add_argument(
        "--autostart",
        action="store_true",
        help="Also wait for Tre AI and open it in the browser",
    )
    args = parser.parse_args()

    user_config = Path.home() / ".config/treos/control.json"
    config_path = args.config or (user_config if user_config.is_file() else SYSTEM_CONFIG)
    config = load_config(config_path)
    apply_settings(config)

    if args.autostart and config["autostart"]:
        wait_for_app(config["url"])
        launch_browser(config)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ControlError as error:
        print(f"TreOS: {error}", file=sys.stderr)
        raise SystemExit(1) from error
