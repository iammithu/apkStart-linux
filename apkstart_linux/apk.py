"""Read APK metadata using Android SDK build-tools (aapt)."""
from __future__ import annotations

import re
import subprocess
import zipfile
from dataclasses import dataclass
from pathlib import Path


PACKAGE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+$")


@dataclass(frozen=True)
class APKInfo:
    path: Path
    package: str
    label: str
    version_name: str
    version_code: str
    icon_member: str | None


def valid_package_name(value: str) -> bool:
    return bool(PACKAGE_RE.fullmatch(value or ""))


def _badging_value(output: str, pattern: str) -> str:
    match = re.search(pattern, output, flags=re.MULTILINE)
    if not match:
        return ""
    value = match.group(1)
    return value.replace(r"\'", "'").replace(r"\n", " ").replace(r"\\", "\\")


def parse_badging_output(output: str, apk_path: Path) -> APKInfo:
    package = _badging_value(output, r"^package: name='([^']+)'" )
    if not valid_package_name(package):
        raise ValueError("aapt did not return a valid Android package name")

    label = _badging_value(output, r"^application-label(?:-[^:]+)?:'((?:\\.|[^'])*)'") or package
    version_name = _badging_value(output, r"^package:.*?\bversionName='([^']*)'")
    version_code = _badging_value(output, r"^package:.*?\bversionCode='([^']*)'")

    icon_matches = re.findall(
        r"^application-icon-(\d+):\s*'((?:\\.|[^'])*)'",
        output,
        flags=re.MULTILINE,
    )
    icon_member = None
    if icon_matches:
        # Prefer the largest raster/resource variant reported by aapt.
        icon_member = max(icon_matches, key=lambda item: int(item[0]))[1]
        icon_member = icon_member.replace(r"\'", "'")
    return APKInfo(apk_path, package, label, version_name, version_code, icon_member)


def inspect_apk(apk_path: str | Path, aapt: Path | None) -> APKInfo:
    path = Path(apk_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"APK does not exist: {path}")
    if path.suffix.lower() != ".apk":
        raise ValueError("Only single-file .apk packages are supported in this Linux build")
    if aapt is None:
        raise RuntimeError(
            "Android SDK Build-Tools (aapt) was not found. Run ./setup-android-sdk.sh "
            "or install aapt and add it to PATH."
        )
    try:
        result = subprocess.run(
            [str(aapt), "dump", "badging", str(path)],
            capture_output=True,
            text=True,
            timeout=45,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"Could not inspect APK with aapt: {exc}") from exc
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()[-1600:]
        raise RuntimeError(f"aapt could not read this APK. {detail}")
    return parse_badging_output(result.stdout, path)


def extract_icon(info: APKInfo, output_dir: Path) -> Path | None:
    """Extract aapt's largest PNG icon when it is a file-backed raster resource."""
    if not info.icon_member:
        return None
    member = info.icon_member.replace("\\", "/")
    if member.startswith("/") or ".." in Path(member).parts:
        return None
    suffix = Path(member).suffix.lower()
    if suffix != ".png":
        return None  # Adaptive/vector XML needs Android resource rendering.
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / f"{info.package}.png"
    try:
        with zipfile.ZipFile(info.path) as archive:
            data = archive.read(member)
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return None
        destination.write_bytes(data)
        return destination
    except (OSError, KeyError, zipfile.BadZipFile):
        return None
