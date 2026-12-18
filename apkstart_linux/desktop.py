"""XDG desktop shortcuts and APK MIME association."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from .apk import valid_package_name
from .config import data_dir


def _desktop_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\r", " ").replace("\n", " ")


def _exec_arg(value: str) -> str:
    """Quote one argument according to the Desktop Entry Exec grammar (not shell syntax)."""
    escaped = (value.replace("\\", "\\\\").replace('"', '\\"')
               .replace("`", "\\`").replace("$", "\\$").replace("%", "%%"))
    return f'"{escaped}"'


class DesktopIntegration:
    def __init__(self) -> None:
        self.applications = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "applications"
        self.applications.mkdir(parents=True, exist_ok=True)
        self.association_file = self.applications / "apkstart-linux-apk.desktop"
        data_home = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        self.mime_package_file = data_home / "mime" / "packages" / "apkstart-linux.xml"
        self.previous_file = data_dir() / "previous-apk-handler.txt"
        self.entrypoint = Path(__file__).resolve().parent.parent / "main.py"

    def _base_command(self) -> str:
        python = sys.executable or shutil.which("python3") or "python3"
        return f"{_exec_arg(python)} {_exec_arg(str(self.entrypoint))}"

    def _ensure_icon(self) -> None:
        source = self.entrypoint.parent / "assets" / "apkstart-linux.svg"
        if not source.is_file():
            return
        icon_root = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        destination = icon_root / "icons" / "hicolor" / "scalable" / "apps" / "apkstart-linux.svg"
        if not destination.exists():
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

    def write_app_launcher(self, package: str, label: str, icon: Path | None = None) -> Path:
        if not valid_package_name(package):
            raise ValueError("Invalid Android package name")
        path = self.applications / f"apkstart-linux-{package}.desktop"
        self._ensure_icon()
        icon_value = str(icon) if icon and icon.is_file() else "apkstart-linux"
        content = "\n".join([
            "[Desktop Entry]",
            "Version=1.0",
            "Type=Application",
            f"Name={_desktop_escape(label)}",
            f"Comment=Run { _desktop_escape(label) } in the ApkStart Android runtime",
            f"Exec={self._base_command()} --launch {package}",
            f"Icon={icon_value}",
            "Terminal=false",
            "StartupNotify=false",
            "Categories=Utility;",
            "",
        ])
        path.write_text(content, encoding="utf-8")
        path.chmod(0o644)
        self._refresh_database()
        return path

    def remove_app_launcher(self, package: str) -> None:
        if not valid_package_name(package):
            raise ValueError("Invalid Android package name")
        path = self.applications / f"apkstart-linux-{package}.desktop"
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        self._refresh_database()

    def register_apk_association(self) -> None:
        # Preserve the user's current handler so uninstall can restore it if ours is still active.
        xdg_mime = shutil.which("xdg-mime")
        if xdg_mime and not self.previous_file.exists():
            result = subprocess.run([xdg_mime, "query", "default", "application/vnd.android.package-archive"],
                                    capture_output=True, text=True, timeout=8, check=False)
            self.previous_file.write_text(result.stdout.strip(), encoding="utf-8")
        content = "\n".join([
            "[Desktop Entry]",
            "Version=1.0",
            "Type=Application",
            "Name=ApkStart Linux APK Installer",
            "Comment=Install Android APK files with ApkStart Linux",
            f"Exec={self._base_command()} --open-apk %f",
            "Icon=apkstart-linux",
            "Terminal=false",
            "NoDisplay=true",
            "MimeType=application/vnd.android.package-archive;",
            "",
        ])
        self._ensure_icon()
        self.association_file.write_text(content, encoding="utf-8")
        self.mime_package_file.parent.mkdir(parents=True, exist_ok=True)
        self.mime_package_file.write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">\n'
            '  <mime-type type="application/vnd.android.package-archive">\n'
            '    <comment>Android package</comment>\n'
            '    <glob pattern="*.apk"/>\n'
            '  </mime-type>\n'
            '</mime-info>\n',
            encoding="utf-8",
        )
        self._refresh_mime_database()
        if xdg_mime:
            subprocess.run([xdg_mime, "default", self.association_file.name,
                            "application/vnd.android.package-archive"],
                           capture_output=True, timeout=8, check=False)
        self._refresh_database()

    def unregister_apk_association(self) -> None:
        xdg_mime = shutil.which("xdg-mime")
        if xdg_mime:
            result = subprocess.run([xdg_mime, "query", "default", "application/vnd.android.package-archive"],
                                    capture_output=True, text=True, timeout=8, check=False)
            if result.stdout.strip() == self.association_file.name:
                previous = ""
                try:
                    previous = self.previous_file.read_text(encoding="utf-8").strip()
                except OSError:
                    pass
                if previous:
                    subprocess.run([xdg_mime, "default", previous,
                                    "application/vnd.android.package-archive"],
                                   capture_output=True, timeout=8, check=False)
        try:
            self.association_file.unlink()
        except FileNotFoundError:
            pass
        try:
            self.mime_package_file.unlink()
        except FileNotFoundError:
            pass
        self._refresh_mime_database()
        try:
            self.previous_file.unlink()
        except FileNotFoundError:
            pass
        self._refresh_database()

    def _refresh_database(self) -> None:
        update = shutil.which("update-desktop-database")
        if update:
            subprocess.run([update, str(self.applications)], capture_output=True, timeout=8, check=False)

    def _refresh_mime_database(self) -> None:
        update = shutil.which("update-mime-database")
        if update:
            mime_root = self.mime_package_file.parent.parent
            subprocess.run([update, str(mime_root)], capture_output=True, timeout=8, check=False)
