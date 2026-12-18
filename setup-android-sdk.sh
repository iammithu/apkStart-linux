#!/usr/bin/env bash
# Install the Android SDK bits and create ApkStart's managed AVD.
set -euo pipefail

SDK_ROOT="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-$HOME/Android/Sdk}}"
AVD_NAME="${APKSTART_AVD:-apkstart-linux}"
AVD_HOME="${ANDROID_AVD_HOME:-$HOME/.android/avd}"
API_LEVEL="${APKSTART_ANDROID_API:-35}"
BUILD_TOOLS="${APKSTART_BUILD_TOOLS:-35.0.0}"

find_sdkmanager() {
  if command -v sdkmanager >/dev/null 2>&1; then
    command -v sdkmanager
    return
  fi
  for candidate in \
    "$SDK_ROOT/cmdline-tools/latest/bin/sdkmanager" \
    "$SDK_ROOT/tools/bin/sdkmanager" \
    "/usr/lib/android-sdk/cmdline-tools/latest/bin/sdkmanager"; do
    if [[ -x "$candidate" ]]; then
      printf '%s\n' "$candidate"
      return
    fi
  done
  return 1
}

SDKMANAGER="$(find_sdkmanager || true)"
if [[ -z "$SDKMANAGER" ]]; then
  cat >&2 <<EOF
Android command-line tools were not found.

Install a JDK and Google's Android command-line tools first, then set
ANDROID_SDK_ROOT (or ANDROID_HOME) and rerun this script.

Official instructions:
  https://developer.android.com/tools

On Debian/Ubuntu, a typical Java prerequisite is:
  sudo apt install openjdk-17-jdk
EOF
  exit 2
fi

if ! command -v java >/dev/null 2>&1; then
  echo "Java was not found. Install a JDK (for example: sudo apt install openjdk-17-jdk)." >&2
  exit 2
fi

ARCH="$(uname -m)"
case "$ARCH" in
  x86_64|amd64)
    IMAGE="system-images;android-${API_LEVEL};google_apis_playstore;x86_64"
    DEVICE="pixel_2"
    ;;
  *)
    echo "Unsupported host architecture: $ARCH (this build targets Linux x86_64)." >&2
    exit 2
    ;;
esac

mkdir -p "$SDK_ROOT"
export ANDROID_SDK_ROOT="$SDK_ROOT"
export ANDROID_HOME="$SDK_ROOT"

printf 'Accepting Android SDK licenses…\n'
# sdkmanager exits after consuming the input; do not treat yes(1)'s SIGPIPE as a setup failure.
yes | "$SDKMANAGER" --sdk_root="$SDK_ROOT" --licenses >/dev/null || true

printf 'Installing Android SDK components…\n'
"$SDKMANAGER" --sdk_root="$SDK_ROOT" \
  "platform-tools" \
  "emulator" \
  "platforms;android-${API_LEVEL}" \
  "build-tools;${BUILD_TOOLS}" \
  "$IMAGE"

if ! "$SDK_ROOT/cmdline-tools/latest/bin/avdmanager" list avd 2>/dev/null | grep -Fq "Name: $AVD_NAME"; then
  AVDMANAGER="$SDK_ROOT/cmdline-tools/latest/bin/avdmanager"
  if [[ ! -x "$AVDMANAGER" ]]; then
    AVDMANAGER="$(dirname "$SDKMANAGER")/avdmanager"
  fi
  if [[ ! -x "$AVDMANAGER" ]]; then
    echo "avdmanager was not found next to sdkmanager." >&2
    exit 2
  fi
  printf 'no\n' | "$AVDMANAGER" create avd \
    --name "$AVD_NAME" --package "$IMAGE" --device "$DEVICE" --force
fi

AVD_CONFIG="$AVD_HOME/${AVD_NAME}.avd/config.ini"
if [[ -f "$AVD_CONFIG" ]]; then
  # Keep an existing AVD's custom settings; only append missing defaults.
  grep -q '^hw.ramSize=' "$AVD_CONFIG" || printf '\nhw.ramSize=4096\n' >> "$AVD_CONFIG"
  grep -q '^hw.cpu.ncore=' "$AVD_CONFIG" || printf 'hw.cpu.ncore=4\n' >> "$AVD_CONFIG"
  grep -q '^hw.gpu.enabled=' "$AVD_CONFIG" || printf 'hw.gpu.enabled=yes\n' >> "$AVD_CONFIG"
  grep -q '^hw.gpu.mode=' "$AVD_CONFIG" || printf 'hw.gpu.mode=auto\n' >> "$AVD_CONFIG"
  grep -q '^disk.dataPartition.size=' "$AVD_CONFIG" || printf 'disk.dataPartition.size=8G\n' >> "$AVD_CONFIG"
fi

cat <<EOF

Android runtime installed.
  SDK root: $SDK_ROOT
  AVD:      $AVD_NAME
  Image:    $IMAGE

Next:
  1. Ensure /dev/kvm is accessible to your user (required for practical x86_64 performance).
  2. Open ApkStart Linux and click “Start Android”, or run:
       ./main.py --start

If /dev/kvm exists but is not accessible, on Debian/Ubuntu run:
  sudo usermod -aG kvm "$USER"
Then log out and back in.
EOF
