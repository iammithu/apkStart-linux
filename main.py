#!/usr/bin/env python3
"""ApkStart Linux command line entry point."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from apkstart_linux import __version__
from apkstart_linux.config import shared_dir
from apkstart_linux.desktop import DesktopIntegration
from apkstart_linux.runtime import AndroidRuntime
from apkstart_linux.service import ApkStartService


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="apkstart-linux",
        description="Install and launch Android APKs on Linux using Android Emulator + ADB.",
    )
    p.add_argument("--version", action="version", version=f"ApkStart Linux {__version__}")
    commands = p.add_mutually_exclusive_group()
    commands.add_argument("--install", metavar="APK", help="install a single APK file")
    commands.add_argument("--open-apk", metavar="APK", help="open the GUI and install an APK (desktop association)")
    commands.add_argument("--launch", metavar="PACKAGE", help="launch an installed Android package")
    commands.add_argument("--uninstall", metavar="PACKAGE", help="uninstall an Android package")
    commands.add_argument("--doctor", action="store_true", help="show Android SDK / emulator diagnostics")
    commands.add_argument("--start", action="store_true", help="start Android Emulator and wait for boot")
    commands.add_argument("--stop", action="store_true", help="stop the managed Android Emulator")
    commands.add_argument("--register-apk", action="store_true", help="register .apk files with the desktop")
    commands.add_argument("--unregister-apk", action="store_true", help="remove the .apk file association")
    commands.add_argument("--push-shared", action="store_true", help="send ~/ApkStartShared to Android")
    commands.add_argument("--pull-shared", action="store_true", help="copy Android shared files to ~/ApkStartShared")
    return p


def print_status(runtime: AndroidRuntime) -> None:
    data = runtime.status()
    width = max(len(str(k)) for k in data)
    for key, value in data.items():
        print(f"{key.replace('_', ' ').title():<{width + 5}} {value}")
    print(f"\nShared folder: {shared_dir()}")
    if not data["avd_ready"]:
        setup_script = Path(__file__).resolve().parent / "setup-android-sdk.sh"
        print(f"\nNext step: {setup_script if setup_script.is_file() else './setup-android-sdk.sh'}")
    if data["kvm"] != "available":
        print("\nWarning: KVM is not ready. Emulator performance may be poor or startup may fail.")


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    service = ApkStartService()
    try:
        if args.open_apk:
            from apkstart_linux.ui import run_gui
            return run_gui(args.open_apk)
        elif args.install:
            record = service.install_apk(Path(args.install).expanduser())
            print(f"Installed: {record['label']} ({record['package']})")
            print(f"Desktop launcher: {record['shortcut']}")
        elif args.launch:
            serial = service.launch(args.launch)
            print(f"Launched {args.launch} on {serial}")
        elif args.uninstall:
            service.uninstall(args.uninstall)
            print(f"Uninstalled: {args.uninstall}")
        elif args.doctor:
            print_status(service.runtime)
        elif args.start:
            serial = service.runtime.ensure_device(lambda message: print(message, flush=True))
            print(f"Android is ready on {serial}")
        elif args.stop:
            service.runtime.stop()
            print("Android stopped")
        elif args.register_apk:
            service.desktop.register_apk_association()
            print("Registered application/vnd.android.package-archive")
        elif args.unregister_apk:
            service.desktop.unregister_apk_association()
            print("Removed ApkStart APK association")
        elif args.push_shared:
            print(f"Sent files from {service.runtime.push_shared()}")
        elif args.pull_shared:
            print(f"Copied files into {service.runtime.pull_shared()}")
        else:
            from apkstart_linux.ui import run_gui
            return run_gui()
    except (RuntimeError, ValueError, OSError) as exc:
        print(f"ApkStart Linux: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
