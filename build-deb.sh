#!/usr/bin/env bash
# Build a small Debian package for the Linux shell (Android Emulator is installed separately).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
VERSION="$(PYTHONPATH="$ROOT" python3 -c 'from apkstart_linux import __version__; print(__version__)')"
ARCH="$(dpkg --print-architecture 2>/dev/null || echo amd64)"
OUT="$ROOT/dist"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
PKG="$STAGE/apkstart-linux"
mkdir -p "$PKG/DEBIAN" "$PKG/usr/lib/apkstart-linux" "$PKG/usr/bin" \
  "$PKG/usr/share/applications" "$PKG/usr/share/icons/hicolor/scalable/apps" \
  "$PKG/usr/share/doc/apkstart-linux"
cp -a "$ROOT/apkstart_linux" "$PKG/usr/lib/apkstart-linux/"
cp -a "$ROOT/assets" "$PKG/usr/lib/apkstart-linux/"
install -m 644 "$ROOT/main.py" "$PKG/usr/lib/apkstart-linux/main.py"
install -m 755 "$ROOT/setup-android-sdk.sh" "$PKG/usr/lib/apkstart-linux/setup-android-sdk.sh"
find "$PKG" -type d -name __pycache__ -prune -exec rm -rf {} +
cat > "$PKG/usr/bin/apkstart-linux" <<'EOF'
#!/usr/bin/env bash
exec /usr/bin/env python3 /usr/lib/apkstart-linux/main.py "$@"
EOF
chmod 755 "$PKG/usr/bin/apkstart-linux"
install -m 644 "$ROOT/packaging/apkstart-linux.desktop" "$PKG/usr/share/applications/apkstart-linux.desktop"
install -m 644 "$ROOT/README.md" "$PKG/usr/share/doc/apkstart-linux/README.md"
install -m 644 "$ROOT/LICENSE" "$PKG/usr/share/doc/apkstart-linux/copyright"
install -m 644 "$ROOT/UPSTREAM-LICENSE" "$PKG/usr/share/doc/apkstart-linux/UPSTREAM-LICENSE"
install -m 644 "$ROOT/NOTICE.md" "$PKG/usr/share/doc/apkstart-linux/NOTICE.md"
install -m 644 "$ROOT/assets/apkstart-linux.svg" "$PKG/usr/share/icons/hicolor/scalable/apps/apkstart-linux.svg"
cat > "$PKG/DEBIAN/control" <<EOF
Package: apkstart-linux
Version: $VERSION
Section: utils
Priority: optional
Architecture: $ARCH
Maintainer: ApkStart Linux contributors
Depends: python3 (>= 3.10), python3-tk, adb, xdg-utils
Description: Install and launch Android APKs from the Linux desktop
 ApkStart Linux manages Android apps through Google's Android Emulator and ADB.
 The Android SDK, emulator system image and KVM support are installed separately.
EOF
mkdir -p "$OUT"
dpkg-deb --root-owner-group --build "$PKG" "$OUT/apkstart-linux_${VERSION}_${ARCH}.deb"
echo "Built: $OUT/apkstart-linux_${VERSION}_${ARCH}.deb"
