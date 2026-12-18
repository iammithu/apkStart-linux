#!/usr/bin/env bash
# Per-user install. Does not need root and does not install Android SDK binaries.
set -euo pipefail
SOURCE_DIR="$(cd "$(dirname "$0")" && pwd)"
APP_DIR="$HOME/.local/lib/apkstart-linux"
BIN_DIR="$HOME/.local/bin"
DATA_APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/scalable/apps"

mkdir -p "$APP_DIR" "$BIN_DIR" "$DATA_APPS" "$ICON_DIR"
rm -rf "$APP_DIR/apkstart_linux" "$APP_DIR/assets"
cp -a "$SOURCE_DIR/apkstart_linux" "$APP_DIR/"
cp -a "$SOURCE_DIR/assets" "$APP_DIR/"
install -m 755 "$SOURCE_DIR/main.py" "$APP_DIR/main.py"
install -m 755 "$SOURCE_DIR/setup-android-sdk.sh" "$APP_DIR/setup-android-sdk.sh"
cat > "$BIN_DIR/apkstart-linux" <<EOF
#!/usr/bin/env bash
exec /usr/bin/env python3 "$APP_DIR/main.py" "\$@"
EOF
chmod 755 "$BIN_DIR/apkstart-linux"
install -m 644 "$SOURCE_DIR/assets/apkstart-linux.svg" "$ICON_DIR/apkstart-linux.svg"
cat > "$DATA_APPS/apkstart-linux.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=ApkStart Linux
Comment=Install and launch Android apps on Linux
Exec=$BIN_DIR/apkstart-linux
Icon=apkstart-linux
Terminal=false
Categories=Utility;System;
StartupNotify=true
EOF
chmod 644 "$DATA_APPS/apkstart-linux.desktop"
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$DATA_APPS" >/dev/null 2>&1 || true
fi

cat <<EOF
ApkStart Linux installed for this user.

Run:
  $BIN_DIR/apkstart-linux

If $BIN_DIR is not on PATH, add this to your shell profile:
  export PATH="$BIN_DIR:\$PATH"

Then install Android SDK components:
  cd "$SOURCE_DIR" && ./setup-android-sdk.sh
EOF
