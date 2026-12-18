"""Persistent state and paths for ApkStart Linux."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

APP_ID = "apkstart-linux"
VERSION = "0.1.0"


def data_dir() -> Path:
    base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    path = base / APP_ID
    path.mkdir(parents=True, exist_ok=True)
    return path


def config_dir() -> Path:
    base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    path = base / APP_ID
    path.mkdir(parents=True, exist_ok=True)
    return path


def shared_dir() -> Path:
    path = Path.home() / "ApkStartShared"
    path.mkdir(parents=True, exist_ok=True)
    return path


class AppStore:
    """Tiny atomic JSON store; the Android runtime remains the source of truth."""

    def __init__(self) -> None:
        self.path = data_dir() / "apps.json"

    def load(self) -> dict[str, dict[str, Any]]:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            apps = raw.get("apps", {}) if isinstance(raw, dict) else {}
            if not isinstance(apps, dict):
                return {}
            return {
                str(package): value
                for package, value in apps.items()
                if isinstance(package, str) and isinstance(value, dict)
            }
        except (OSError, json.JSONDecodeError, TypeError):
            return {}

    def save(self, apps: dict[str, dict[str, Any]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps({"schema": 1, "apps": apps}, ensure_ascii=False, indent=2)
        fd, temporary = tempfile.mkstemp(prefix="apps-", suffix=".json", dir=self.path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        finally:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass

    def get(self, package: str) -> dict[str, Any] | None:
        return self.load().get(package)

    def upsert(self, package: str, metadata: dict[str, Any]) -> None:
        apps = self.load()
        apps[package] = metadata
        self.save(apps)

    def delete(self, package: str) -> None:
        apps = self.load()
        apps.pop(package, None)
        self.save(apps)
