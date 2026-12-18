# ApkStart Linux

**An unofficial Linux implementation of the ApkStart workflow.** Install Android APKs, keep a launcher for each package in the Linux application menu, and run the app inside Android Emulator.

> This is a Linux-native implementation, not a repackaged Windows `.exe`. It uses Google's Android Emulator and ADB for Linux. The emulator is shown in its own native window. Unlike the Windows version, this build does not re-parent the emulator surface into a custom per-app window.

## What works in this build

- Install a single `.apk` file from the GUI or command line.
- Read package name, display label and version using Android SDK Build-Tools (`aapt`).
- Install with ADB and request runtime permissions (`adb install -g`).
- Create a per-app `.desktop` launcher in `~/.local/share/applications`.
- Launch and uninstall managed apps from the GUI, CLI or their desktop launchers.
- Optionally register `application/vnd.android.package-archive` so double-clicking `.apk` files installs them.
- Start/reuse a managed Android Virtual Device (AVD), inspect SDK/KVM status, and stop the emulator.
- Manually push and pull `~/ApkStartShared` to/from `/sdcard/ApkStartShared`.
- No third-party Python modules are required. The UI uses Python's Tkinter.

## Linux-specific differences and limitations

This port deliberately uses Linux-supported Android tooling instead of the Windows runtime/window hooks:

1. **Emulator window:** the Android Emulator owns the visible display window. On X11, optional `wmctrl` support renames it to the foreground app's label. Wayland window managers may not allow this. There is no Win32 `SetParent` equivalent in this build, so it does not create the Windows version's custom one-app wrapper window.
2. **One active Android display:** apps are installed in one persistent AVD. Launching another app changes the foreground activity in that same emulator; it does not create a second independent Android device/window.
3. **Shared files:** transfer is manual (Send / Copy buttons), not continuous bidirectional synchronization.
4. **APK formats:** this version accepts a single `.apk`. `.apks`, `.xapk`, split APK sets and OBB expansion bundles are not handled yet.
5. **ABI compatibility:** x86_64 hosts use an Android x86_64 Google Play image. Apps containing only ARM native libraries may still fail unless the chosen image provides a compatible translation layer. Banking/DRM/anti-cheat apps may reject emulators or fail their own integrity checks.
6. **Runtime distribution:** the Android SDK, emulator and system image are not bundled. Install them using the setup script below. This avoids shipping Google's multi-gigabyte binaries and keeps their licenses under the user's control.

The Linux implementation does not claim feature parity with the Windows edition for window composition, auto-rotation, game key mapping, background sync, snapshots, automatic crash recovery, or bundled runtime provisioning.

## Requirements

Recommended target: **64-bit Ubuntu, Debian, Fedora or another mainstream Linux desktop** with an X11 or Wayland session.

- Python 3.10 or newer
- Tkinter (`python3-tk` on Debian/Ubuntu)
- Java 17 or newer
- Android SDK Command-line Tools
- Android SDK Platform-Tools (`adb`)
- Android Emulator
- Android SDK Build-Tools (`aapt`)
- Hardware virtualization. On x86_64, `/dev/kvm` should be readable and writable by your user.
- `wmctrl` is optional (X11 window-title adjustment only); `xdg-utils` and `shared-mime-info` are recommended for desktop integration.

On Debian/Ubuntu, the typical host packages are:

```bash
sudo apt update
sudo apt install python3 python3-tk openjdk-17-jdk adb xdg-utils wmctrl
```

Install Google's Android command-line tools into `~/Android/Sdk` (or set `ANDROID_SDK_ROOT`). Google's current installation guide is at <https://developer.android.com/tools>.

## Install and configure

From the extracted project directory:

```bash
chmod +x install.sh setup-android-sdk.sh
./install.sh
./setup-android-sdk.sh
```

When installed from the Debian package, run the included setup script directly:

```bash
/usr/lib/apkstart-linux/setup-android-sdk.sh
```

`setup-android-sdk.sh` installs Platform-Tools, Android Emulator, platform API 35, Build-Tools 35.0.0, and an API 35 AVD named `apkstart-linux` (unless overridden). On Linux x86_64 it selects `google_apis_playstore;x86_64`. Other host architectures are not supported by this setup script.

If KVM exists but is not accessible:

```bash
sudo usermod -aG kvm "$USER"
```

Log out and back in after changing the group. Do not run the GUI as root.

Then launch:

```bash
apkstart-linux
```

Or run from the source tree without installing:

```bash
./main.py
```

## Use

**GUI:** choose *Install APK*, pick a `.apk`, then launch it from the list. Each successfully installed app gets a desktop-menu entry. The *Android runtime* tab shows SDK/AVD/KVM diagnostics. The *Shared files* tab sends or retrieves files.

**Command line:**

```bash
./main.py --doctor
./main.py --start
./main.py --install /path/to/app.apk
./main.py --launch com.example.app
./main.py --uninstall com.example.app
./main.py --register-apk
./main.py --push-shared
./main.py --pull-shared
./main.py --stop
```

After installation, use `apkstart-linux` in place of `./main.py`.

To change the SDK location or AVD name:

```bash
export ANDROID_SDK_ROOT="$HOME/Android/Sdk"
export APKSTART_AVD="apkstart-linux"
```

The runtime logs are written to `~/.local/share/apkstart-linux/logs/emulator.log`.

## Build a Debian package

```bash
./build-deb.sh
```

The result is written to `dist/apkstart-linux_0.1.0_amd64.deb` (architecture suffix depends on the build host). It packages the Linux shell only. The Android Emulator and system image are still installed separately using `setup-android-sdk.sh`.

## Remove

For a per-user installation:

```bash
./uninstall.sh
```

The script preserves the AVD and app data. To delete the Android virtual device as well, remove `~/.android/avd/apkstart-linux.avd` and `~/.android/avd/apkstart-linux.ini` after uninstalling.

## Tests

Run the built-in unit tests and static checks:

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q main.py apkstart_linux tests
./main.py --doctor
```

`--doctor` is expected to report missing SDK components on a machine that has not installed Android SDK. APK installation and emulator boot require a configured Android SDK and are not simulated by the unit tests.

## Project relationship and license

This is an independent, unofficial Linux implementation inspired by the published ApkStart project and its documented workflow. It is not affiliated with or endorsed by RoutineMiku. Upstream repository: <https://github.com/RoutineMiku/apkstart>.

The upstream repository declares the MIT License. This implementation is also distributed under the MIT License; see `LICENSE` and `UPSTREAM-LICENSE` for the respective notices. Android SDK components remain subject to Google's own licenses.
