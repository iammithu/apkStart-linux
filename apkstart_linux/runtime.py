"""Android Emulator + ADB runtime control for Linux."""
from __future__ import annotations

import fcntl
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Callable

from .config import data_dir, shared_dir
from .sdk import SDKTools

AVD_NAME = os.environ.get("APKSTART_AVD", "apkstart-linux")
BOOT_TIMEOUT = int(os.environ.get("APKSTART_BOOT_TIMEOUT", "360"))


class RuntimeErrorDetail(RuntimeError):
    pass


class AndroidRuntime:
    def __init__(self, tools: SDKTools | None = None) -> None:
        self.tools = tools or SDKTools.discover()
        self.log_dir = data_dir() / "logs"
        self.log_dir.mkdir(parents=True, exist_ok=True)

    def _require(self, executable: Path | None, name: str) -> Path:
        if executable is None:
            raise RuntimeErrorDetail(
                f"{name} was not found. Install Android SDK Platform-Tools / Emulator / Build-Tools, "
                "or run ./setup-android-sdk.sh after installing Android command-line tools."
            )
        return executable

    def _run(
        self,
        args: list[str],
        *,
        timeout: int = 30,
        serial: str | None = None,
        check: bool = True,
    ) -> subprocess.CompletedProcess[str]:
        adb = self._require(self.tools.adb, "adb")
        command = [str(adb)]
        if serial:
            command.extend(["-s", serial])
        command.extend(args)
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeErrorDetail(f"Command timed out: {' '.join(command[:4])}") from exc
        except OSError as exc:
            raise RuntimeErrorDetail(f"Could not run adb: {exc}") from exc
        if check and result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()[-1800:]
            raise RuntimeErrorDetail(detail or f"adb exited with code {result.returncode}")
        return result

    def _online_emulators(self) -> list[str]:
        if self.tools.adb is None:
            return []
        try:
            result = self._run(["devices"], timeout=10, check=False)
        except RuntimeErrorDetail:
            return []
        online: list[str] = []
        for line in result.stdout.splitlines()[1:]:
            fields = line.split()
            if len(fields) >= 2 and fields[0].startswith("emulator-") and fields[1] == "device":
                online.append(fields[0])
        return online

    def _avd_exists(self) -> bool:
        return AVD_NAME in self.tools.avd_names()

    def _managed_serial(self) -> str | None:
        """Return only the emulator running our configured AVD, never a physical device or another AVD."""
        for serial in self._online_emulators():
            try:
                result = self._run(["emu", "avd", "name"], timeout=8, serial=serial, check=False)
                avd = next((line.strip() for line in result.stdout.splitlines()
                            if line.strip() and line.strip() != "OK"), "")
                if avd == AVD_NAME:
                    return serial
            except RuntimeErrorDetail:
                continue
        return None

    def _start_emulator(self) -> None:
        emulator = self._require(self.tools.emulator, "Android Emulator")
        if not self._avd_exists():
            raise RuntimeErrorDetail(
                f"The AVD '{AVD_NAME}' does not exist. Run ./setup-android-sdk.sh to install the "
                "Android runtime and create it, or set APKSTART_AVD to an existing AVD name."
            )
        kvm_note = ""
        if Path("/dev/kvm").exists() and not os.access("/dev/kvm", os.R_OK | os.W_OK):
            kvm_note = " (current user cannot access /dev/kvm; add the user to the kvm group and log in again)"
        elif not Path("/dev/kvm").exists() and os.uname().machine in ("x86_64", "i386", "i686"):
            kvm_note = " (no /dev/kvm detected; boot may be extremely slow or fail)"

        log_file = self.log_dir / "emulator.log"
        try:
            handle = log_file.open("a", encoding="utf-8")
            command = [
                str(emulator), "-avd", AVD_NAME,
                "-no-boot-anim", "-gpu", "auto",
            ]
            subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=handle,
                stderr=subprocess.STDOUT,
                start_new_session=True,
                close_fds=True,
            )
            handle.close()
        except OSError as exc:
            raise RuntimeErrorDetail(f"Could not start Android Emulator: {exc}{kvm_note}") from exc

    def ensure_device(self, progress: Callable[[str], None] | None = None) -> str:
        """Start the managed AVD if needed, then wait for Android's boot-complete flag."""
        adb = self._require(self.tools.adb, "adb")
        try:
            subprocess.run([str(adb), "start-server"], capture_output=True, text=True, timeout=15, check=False)
        except (OSError, subprocess.SubprocessError) as exc:
            raise RuntimeErrorDetail(f"Could not start the ADB server: {exc}") from exc

        lock_path = data_dir() / "runtime.lock"
        with lock_path.open("a+") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            serial = self._managed_serial()
            if not serial:
                if progress:
                    progress("Starting the Android Emulator…")
                self._start_emulator()
            deadline = time.monotonic() + BOOT_TIMEOUT
            last_note = "waiting for the managed AVD"
            while time.monotonic() < deadline:
                serial = self._managed_serial()
                if serial:
                    try:
                        boot = self._run(["shell", "getprop", "sys.boot_completed"],
                                         timeout=8, serial=serial, check=False).stdout.strip()
                    except RuntimeErrorDetail:
                        boot = ""
                    if boot == "1":
                        if progress:
                            progress("Android is ready")
                        return serial
                    last_note = "Android is booting"
                if progress:
                    progress(last_note)
                time.sleep(2)
            log_path = self.log_dir / "emulator.log"
            excerpt = ""
            try:
                excerpt = "\n".join(log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-25:])
            except OSError:
                pass
            raise RuntimeErrorDetail(
                f"Android did not finish booting within {BOOT_TIMEOUT} seconds. {last_note}.\n"
                f"Emulator log: {log_path}\n{excerpt}"
            )

    def install(self, apk_path: Path, progress: Callable[[str], None] | None = None) -> str:
        serial = self.ensure_device(progress)
        if progress:
            progress("Installing APK…")
        result = self._run(["install", "-r", "-g", str(apk_path)], timeout=240, serial=serial, check=False)
        output = (result.stdout + "\n" + result.stderr).strip()
        if result.returncode != 0 or "Success" not in output:
            raise RuntimeErrorDetail(output[-2200:] or "ADB install failed")
        return serial

    def launch(self, package: str, label: str = "Android app") -> str:
        serial = self.ensure_device()
        result = self._run(
            ["shell", "monkey", "-p", package, "-c", "android.intent.category.LAUNCHER", "1"],
            timeout=45,
            serial=serial,
            check=False,
        )
        output = result.stdout + result.stderr
        if result.returncode != 0 or "No activities found" in output or "monkey aborted" in output.lower():
            raise RuntimeErrorDetail(output.strip()[-1800:] or f"Could not launch {package}")
        self.rename_emulator_window(label)
        return serial

    def uninstall(self, package: str) -> None:
        serial = self.ensure_device()
        result = self._run(["uninstall", package], timeout=90, serial=serial, check=False)
        output = (result.stdout + result.stderr).strip()
        if result.returncode != 0 or "Success" not in output:
            raise RuntimeErrorDetail(output[-1600:] or f"Could not uninstall {package}")

    def push_shared(self, progress: Callable[[str], None] | None = None) -> str:
        serial = self.ensure_device(progress)
        host = shared_dir()
        self._run(["shell", "mkdir", "-p", "/sdcard/ApkStartShared"], serial=serial)
        result = self._run(["push", str(host) + "/.", "/sdcard/ApkStartShared/"], timeout=240,
                           serial=serial, check=False)
        if result.returncode != 0:
            raise RuntimeErrorDetail((result.stderr or result.stdout).strip()[-1600:])
        return host.as_posix()

    def pull_shared(self, progress: Callable[[str], None] | None = None) -> str:
        serial = self.ensure_device(progress)
        host = shared_dir()
        self._run(["shell", "mkdir", "-p", "/sdcard/ApkStartShared"], serial=serial)
        result = self._run(["pull", "/sdcard/ApkStartShared/.", str(host)], timeout=240,
                           serial=serial, check=False)
        if result.returncode != 0:
            raise RuntimeErrorDetail((result.stderr or result.stdout).strip()[-1600:])
        return host.as_posix()

    def stop(self) -> None:
        serial = self._managed_serial()
        if not serial:
            return
        self._run(["emu", "kill"], timeout=20, serial=serial, check=False)

    def rename_emulator_window(self, label: str) -> bool:
        """Rename the Qt emulator window on X11; optional and harmless on Wayland."""
        wmctrl = shutil.which("wmctrl")
        if not wmctrl or os.environ.get("WAYLAND_DISPLAY") and not os.environ.get("DISPLAY"):
            return False
        try:
            listing = subprocess.run([wmctrl, "-lx"], capture_output=True, text=True, timeout=5, check=False)
            for line in listing.stdout.splitlines():
                fields = line.split(None, 4)
                if len(fields) < 5:
                    continue
                window_id, _desktop, _pid, wm_class, title = fields
                if "emulator" in (wm_class + " " + title).lower():
                    clean = label.replace("\n", " ").strip()[:100]
                    subprocess.run([wmctrl, "-ir", window_id, "-N", f"{clean} — ApkStart"],
                                   capture_output=True, timeout=5, check=False)
                    return True
        except (OSError, subprocess.SubprocessError):
            return False
        return False

    def status(self) -> dict[str, object]:
        names = self.tools.avd_names()
        managed_serial = self._managed_serial()
        kvm_path = Path("/dev/kvm")
        return {
            "sdk_root": str(self.tools.root) if self.tools.root else "Not found",
            "adb": str(self.tools.adb) if self.tools.adb else "Not found",
            "emulator": str(self.tools.emulator) if self.tools.emulator else "Not found",
            "aapt": str(self.tools.aapt) if self.tools.aapt else "Not found",
            "avd": AVD_NAME,
            "avd_ready": AVD_NAME in names,
            "avd_names": names,
            "device": managed_serial or "Stopped",
            "kvm": "available" if kvm_path.exists() and os.access(kvm_path, os.R_OK | os.W_OK)
                  else ("permission denied" if kvm_path.exists() else "not detected"),
            "session": os.environ.get("XDG_SESSION_TYPE", "unknown"),
        }
