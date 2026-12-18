"""Application workflow joining APK parsing, ADB, metadata and XDG shortcuts."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from .apk import extract_icon, inspect_apk, valid_package_name
from .config import AppStore, data_dir
from .desktop import DesktopIntegration
from .runtime import AndroidRuntime


class ApkStartService:
    def __init__(self) -> None:
        self.store = AppStore()
        self.runtime = AndroidRuntime()
        self.desktop = DesktopIntegration()
        # Recreate launchers after a per-user reinstall; app metadata and the AVD live separately.
        for package, record in self.store.load().items():
            try:
                icon_path = Path(str(record.get("icon_path", ""))) if record.get("icon_path") else None
                self.desktop.write_app_launcher(package, str(record.get("label") or package), icon_path)
            except (OSError, ValueError):
                # A desktop integration failure must not prevent app management.
                continue

    def install_apk(self, path: str | Path, progress: Callable[[str], None] | None = None) -> dict[str, object]:
        info = inspect_apk(path, self.runtime.tools.aapt)
        if progress:
            progress(f"Found {info.label} ({info.package})")
        self.runtime.install(info.path, progress)
        icon = extract_icon(info, data_dir() / "icons")
        record: dict[str, object] = {
            "package": info.package,
            "label": info.label,
            "version_name": info.version_name,
            "version_code": info.version_code,
            "apk_path": str(info.path),
            "icon_path": str(icon) if icon else "",
            "installed_at": datetime.now(timezone.utc).isoformat(),
        }
        self.store.upsert(info.package, record)
        shortcut = self.desktop.write_app_launcher(info.package, info.label, icon)
        record["shortcut"] = str(shortcut)
        return record

    def launch(self, package: str) -> str:
        if not valid_package_name(package):
            raise ValueError("Invalid Android package name")
        record = self.store.get(package)
        if not record:
            raise ValueError(f"{package} is not registered in ApkStart. Install its APK first.")
        label = str(record.get("label") or package)
        return self.runtime.launch(package, label)

    def uninstall(self, package: str) -> None:
        if not valid_package_name(package):
            raise ValueError("Invalid Android package name")
        self.runtime.uninstall(package)
        record = self.store.get(package) or {}
        self.desktop.remove_app_launcher(package)
        icon = record.get("icon_path")
        if icon:
            try:
                Path(str(icon)).unlink()
            except OSError:
                pass
        self.store.delete(package)

    def installed_apps(self) -> list[dict[str, object]]:
        apps = [record for package, record in self.store.load().items()
                if valid_package_name(package) and record.get("package", package) == package]
        return sorted(apps, key=lambda item: str(item.get("label", "")).casefold())
