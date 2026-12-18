#!/usr/bin/env bash
set -euo pipefail
BIN="$HOME/.local/bin/apkstart-linux"
APP="$HOME/.local/lib/apkstart-linux"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICONS="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/scalable/apps"
if [[ -x "$BIN" ]]; then
  "$BIN" --unregister-apk >/dev/null 2>&1 || true
fi
rm -f "$BIN" "$APPS/apkstart-linux.desktop" "$APPS"/apkstart-linux-*.desktop "$ICONS/apkstart-linux.svg"
rm -rf "$APP"
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPS" >/dev/null 2>&1 || true
fi
echo "ApkStart Linux application files removed. Android AVD and user data were kept."
echo "To also remove the runtime, delete ~/.android/avd/apkstart-linux.avd and its matching .ini file."
