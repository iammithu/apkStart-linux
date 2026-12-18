"""Android SDK discovery for Linux hosts."""
from __future__ import annotations

import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path


def _version_key(path: Path) -> tuple[int, ...]:
    parts = re.findall(r"\d+", path.name)
    return tuple(int(p) for p in parts) if parts else (0,)


def _first_file(candidates: list[Path], name: str) -> Path | None:
    for base in candidates:
        candidate = base / name
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate
    return None


@dataclass(frozen=True)
class SDKTools:
    root: Path | None
    adb: Path | None
    emulator: Path | None
    aapt: Path | None
    sdkmanager: Path | None
    avdmanager: Path | None

    @classmethod
    def discover(cls) -> "SDKTools":
        home = Path.home()
        roots: list[Path] = []
        for env_name in ("ANDROID_SDK_ROOT", "ANDROID_HOME"):
            value = os.environ.get(env_name)
            if value:
                roots.append(Path(value).expanduser())
        roots.extend([
            home / "Android" / "Sdk",
            home / "Android" / "sdk",
            home / "android-sdk",
            Path("/opt/android-sdk"),
            Path("/usr/lib/android-sdk"),
            Path("/usr/lib/android-sdk-linux"),
        ])
        unique_roots: list[Path] = []
        seen: set[str] = set()
        for root in roots:
            key = str(root)
            if key not in seen:
                seen.add(key)
                unique_roots.append(root)

        adb_candidates = [root / "platform-tools" / "adb" for root in unique_roots]
        emulator_candidates = [root / "emulator" / "emulator" for root in unique_roots]
        adb = next((p for p in adb_candidates if p.is_file() and os.access(p, os.X_OK)), None)
        emulator = next((p for p in emulator_candidates if p.is_file() and os.access(p, os.X_OK)), None)
        if adb is None and shutil.which("adb"):
            adb = Path(shutil.which("adb") or "adb")
        if emulator is None and shutil.which("emulator"):
            emulator = Path(shutil.which("emulator") or "emulator")

        build_tools: list[Path] = []
        for root in unique_roots:
            directory = root / "build-tools"
            if directory.is_dir():
                build_tools.extend(p for p in directory.iterdir() if p.is_dir())
        build_tools.sort(key=_version_key, reverse=True)
        aapt = _first_file(build_tools, "aapt")
        if aapt is None and shutil.which("aapt"):
            aapt = Path(shutil.which("aapt") or "aapt")

        sdkmanager = None
        avdmanager = None
        for root in unique_roots:
            sdk_roots = [root / "cmdline-tools" / "latest" / "bin", root / "tools" / "bin"]
            sdk_roots.extend(sorted((root / "cmdline-tools").glob("*/bin"),
                                    key=lambda p: _version_key(p.parent), reverse=True)
                              if (root / "cmdline-tools").is_dir() else [])
            for binary_dir in sdk_roots:
                if sdkmanager is None and (binary_dir / "sdkmanager").is_file():
                    sdkmanager = binary_dir / "sdkmanager"
                if avdmanager is None and (binary_dir / "avdmanager").is_file():
                    avdmanager = binary_dir / "avdmanager"
        if sdkmanager is None and shutil.which("sdkmanager"):
            sdkmanager = Path(shutil.which("sdkmanager") or "sdkmanager")
        if avdmanager is None and shutil.which("avdmanager"):
            avdmanager = Path(shutil.which("avdmanager") or "avdmanager")

        root = next((r for r in unique_roots if r.exists()), None)
        if root is None:
            # Infer SDK root from a discovered adb/emulator path when possible.
            if adb and adb.parent.name == "platform-tools":
                root = adb.parent.parent
            elif emulator and emulator.parent.name == "emulator":
                root = emulator.parent.parent
        return cls(root, adb, emulator, aapt, sdkmanager, avdmanager)

    @property
    def avd_home(self) -> Path:
        return Path(os.environ.get("ANDROID_AVD_HOME", Path.home() / ".android" / "avd")).expanduser()

    def avd_names(self) -> list[str]:
        if self.emulator is None:
            return []
        import subprocess
        try:
            completed = subprocess.run(
                [str(self.emulator), "-list-avds"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            return [line.strip() for line in completed.stdout.splitlines() if line.strip()]
        except (OSError, subprocess.SubprocessError):
            return []
