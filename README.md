# ApkStart Linux

**An unofficial, community-made Linux implementation inspired by [ApkStart](https://github.com/RoutineMiku/apkstart) by RoutineMiku.**

ApkStart Linux is a lightweight desktop front end for installing, launching, and managing Android applications on a Linux computer. It uses Google's Android Emulator and Android Debug Bridge (ADB) rather than attempting to run Android APK files directly on the Linux host.

The goal is to make Android applications easier to manage from a Linux desktop: install an APK, launch the installed package, and optionally create a Linux application-menu entry for it.

> **Project status: early release (0.1.0).** This is an initial Linux implementation, not a complete or feature-equivalent port of the original Windows application. Please read [What is different from the original?](#what-is-different-from-the-original-apkstart) and [Known limitations](#known-limitations) before using it.

---

## Contents

- [Overview](#overview)
- [How it works](#how-it-works)
- [Features](#features)
- [What is different from the original ApkStart?](#what-is-different-from-the-original-apkstart)
- [Screenshots](#screenshots)
- [Requirements](#requirements)
- [Installation](#installation)
  - [Option A: Debian/Ubuntu package](#option-a-install-the-deb-package)
  - [Option B: Install from source](#option-b-install-from-source)
  - [Android SDK and emulator setup](#android-sdk-and-emulator-setup)
- [First launch](#first-launch)
- [Using the graphical interface](#using-the-graphical-interface)
- [Command-line usage](#command-line-usage)
- [APK file association](#apk-file-association)
- [Shared files](#shared-files)
- [Configuration and data locations](#configuration-and-data-locations)
- [Troubleshooting](#troubleshooting)
- [Uninstallation](#uninstallation)
- [Development and testing](#development-and-testing)
- [Building the Debian package](#building-the-debian-package)
- [Roadmap](#roadmap)
- [Credits and acknowledgements](#credits-and-acknowledgements)
- [Licensing](#licensing)
- [Disclaimer](#disclaimer)

---

## Overview

ApkStart Linux provides a Linux desktop interface around an Android Virtual Device (AVD). The Android Emulator runs the virtual Android device, while ADB communicates with it to install APKs, start applications, remove packages, and transfer files.

It is intended for users who want a simple desktop workflow for Android applications without manually typing ADB commands for every routine operation.

### What it is

- A Python/Tkinter desktop application.
- A management layer for an Android Emulator instance.
- An ADB-based APK installation and application-launching utility.
- A helper for creating Linux `.desktop` launchers for managed Android packages.
- A small Linux-specific implementation inspired by the workflow of the original ApkStart project.

### What it is not

- It is not an Android compatibility layer that runs APKs natively on Linux.
- It is not a replacement for the Android Emulator, Android Studio, Waydroid, or a physical Android device.
- It does not include Google's Android SDK, emulator binaries, or Android system images.
- It is not an official release, fork endorsed by, or product maintained by RoutineMiku.

---

## How it works

The application consists of a small desktop shell and the Android tools installed on the host.

1. **ApkStart Linux** provides the GUI and command-line entry point.
2. **Android SDK tools** provide `sdkmanager`, `avdmanager`, Build-Tools, and platform tools.
3. **Android Emulator** boots a configured Android Virtual Device.
4. **ADB** connects to the running virtual device and performs package and file operations.
5. **Linux desktop integration** creates `.desktop` launchers and, optionally, registers the Android APK MIME type.

Conceptually:

```text
Linux desktop
    |
    +-- ApkStart Linux (Python / Tkinter)
            |
            +-- Android SDK
            |      +-- sdkmanager / avdmanager
            |      +-- Build-Tools (aapt)
            |      +-- Platform-Tools (adb)
            |
            +-- Android Emulator
            |      |
            |      +-- Android Virtual Device
            |              +-- Installed Android apps
            |
            +-- Linux desktop integration
                   +-- Application-menu launchers
                   +-- Optional .apk file association
                   +-- Shared-folder transfers
```

The application uses the ADB package manager and Android activity manager to install and start apps. It reads basic APK metadata using Android Build-Tools (`aapt`) when available.

---

## Features

The 0.1.0 implementation includes:

- **APK installation:** install a single `.apk` file through the GUI or CLI.
- **APK metadata:** read package name, application label, and version information using `aapt`.
- **Application listing:** show applications managed by ApkStart Linux.
- **Launch and uninstall:** start or remove an installed Android package.
- **Desktop launchers:** create per-app `.desktop` entries in the user's application directory.
- **APK file association:** optionally register `application/vnd.android.package-archive` so opening an APK can invoke ApkStart Linux.
- **Emulator lifecycle:** start, reuse, inspect, and stop the configured AVD.
- **Runtime diagnostics:** inspect SDK tools, ADB, emulator availability, AVD state, and KVM access.
- **Shared-folder transfer:** manually push files from the Linux shared directory to Android and pull files back.
- **No third-party Python packages:** the GUI is built with Python's standard Tkinter library.

---

## What is different from the original ApkStart?

The original [RoutineMiku/apkstart](https://github.com/RoutineMiku/apkstart) project is primarily a Windows Android application runner. It integrates closely with Windows window management and desktop behavior.

This Linux implementation uses the native Linux Android Emulator and ADB workflow instead. It does **not** reproduce every feature or internal design of the original.

| Area | Original ApkStart | ApkStart Linux 0.1.0 |
|---|---|---|
| Main platform | Windows | Linux desktop |
| Application shell | Electron | Python + Tkinter |
| Android runtime | Original project's runtime strategy | User-installed Android SDK Emulator |
| APK installation | Integrated original workflow | ADB |
| App launching | Original app-window integration | Launches inside the shared emulator |
| App windows | Per-app Windows windows | Emulator's own window |
| Desktop shortcuts | Windows desktop / Start menu | Linux `.desktop` launchers |
| Shared files | Original project's sync workflow | Manual ADB push/pull |
| Runtime bundled | Depends on original distribution | Not bundled |
| APK formats | Original project's supported formats | Single APK only in this release |

### Important windowing difference

Android applications do **not** appear as separate, independently embedded Linux windows in this release. They run inside one Android Emulator window. Starting another application changes the foreground Android activity in that same emulator.

Optional `wmctrl` integration may adjust the emulator window title under X11. Wayland compositors may restrict this behavior. This is not equivalent to the original Windows window-parenting implementation.

---

## Screenshots

Screenshots will be added here as the project is tested on supported Linux desktops.

<!-- Suggested screenshot files:
     docs/images/main-window.png
     docs/images/runtime-tab.png
     docs/images/shared-files-tab.png
-->

---

## Requirements

### Supported target

The supplied Android runtime setup script currently targets **Linux x86_64 (amd64)**.

The application shell may run on other Linux architectures, but the included runtime provisioning script explicitly rejects architectures other than x86_64.

### Host requirements

- A reasonably modern 64-bit Linux desktop.
- Python 3.10 or newer.
- Tkinter for the graphical interface.
- Java 17 or newer.
- Google's Android SDK Command-Line Tools.
- Android SDK Platform-Tools (`adb`).
- Android Emulator.
- Android SDK Build-Tools (`aapt`).
- Hardware virtualization support; KVM is strongly recommended for usable x86_64 emulator performance.
- Internet access during initial Android SDK and system-image installation.

### Debian / Ubuntu prerequisites

```bash
sudo apt update
sudo apt install \
  python3 \
  python3-tk \
  openjdk-17-jdk \
  adb \
  xdg-utils \
  shared-mime-info \
  wmctrl \
  unzip
```

`wmctrl` is optional and mainly useful on X11. `xdg-utils` and `shared-mime-info` help with Linux desktop integration.

Other distributions can use their package manager to install equivalent packages.

---

## Installation

There are two ways to install the ApkStart Linux shell.

### Option A: Install the DEB package

Use this method on Debian, Ubuntu, Linux Mint, Pop!_OS, and compatible amd64 distributions.

1. Download the `.deb` file from the project's [GitHub Releases](../../releases) page.
2. Install it:

   ```bash
   sudo apt install ./apkstart-linux_0.1.0_amd64.deb
   ```

3. Install and configure the Android SDK as described in [Android SDK and emulator setup](#android-sdk-and-emulator-setup).
4. Start the application:

   ```bash
   apkstart-linux
   ```

The Debian package installs the ApkStart Linux shell and its desktop integration. It does **not** install or bundle the Android Emulator, SDK system image, or Google Play image.

### Option B: Install from source

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/apkstart-linux.git
cd apkstart-linux
```

Make the scripts executable and install the application for the current user:

```bash
chmod +x main.py install.sh setup-android-sdk.sh uninstall.sh build-deb.sh
./install.sh
```

The per-user installer places the application under `~/.local/lib/apkstart-linux` and creates a launcher under `~/.local/bin`.

If `~/.local/bin` is not already on your `PATH`, add this to your shell profile (for example, `~/.bashrc`):

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Reload the profile:

```bash
source ~/.bashrc
```

Then complete the Android SDK setup below.

To run directly from the source tree without installing:

```bash
python3 main.py
```

---

## Android SDK and emulator setup

ApkStart Linux needs a working Android SDK installation. The setup script installs the SDK components expected by this release and creates a managed Android Virtual Device.

### 1. Install Google's Android Command-Line Tools

Download the Linux **Command line tools only** package from the official Android developer site:

- <https://developer.android.com/tools>

Extract it so the SDK has this layout:

```text
~/Android/Sdk/
└── cmdline-tools/
    └── latest/
        ├── bin/
        │   ├── sdkmanager
        │   └── avdmanager
        └── ...
```

For example, if the downloaded archive is in `~/Downloads`:

```bash
mkdir -p "$HOME/Android/Sdk/cmdline-tools/latest"
mkdir -p /tmp/android-command-line-tools

unzip ~/Downloads/commandlinetools-linux-*_latest.zip \
  -d /tmp/android-command-line-tools

cp -a /tmp/android-command-line-tools/cmdline-tools/. \
  "$HOME/Android/Sdk/cmdline-tools/latest/"
```

If the extracted archive has a different directory layout, adjust the copy command so `sdkmanager` is located at:

```text
$ANDROID_SDK_ROOT/cmdline-tools/latest/bin/sdkmanager
```

### 2. Configure the SDK environment

Add these lines to `~/.bashrc`:

```bash
export ANDROID_SDK_ROOT="$HOME/Android/Sdk"
export ANDROID_HOME="$ANDROID_SDK_ROOT"
export PATH="$ANDROID_SDK_ROOT/cmdline-tools/latest/bin:$ANDROID_SDK_ROOT/platform-tools:$ANDROID_SDK_ROOT/emulator:$PATH"
```

Reload the shell:

```bash
source ~/.bashrc
```

Verify the command-line tools:

```bash
sdkmanager --version
```

If you installed the SDK somewhere else, set `ANDROID_SDK_ROOT` to that location instead.

### 3. Run the ApkStart runtime setup script

From the source directory:

```bash
./setup-android-sdk.sh
```

If you installed the DEB package:

```bash
/usr/lib/apkstart-linux/setup-android-sdk.sh
```

The script requests the Android SDK licenses and installs these components by default:

- Android SDK Platform-Tools.
- Android Emulator.
- Android platform API 35.
- Android Build-Tools 35.0.0.
- Google Play x86_64 system image for API 35.

It then creates an AVD named `apkstart-linux` using a Pixel 2 device profile, unless overridden by environment variables.

The Android system image is a large download. The exact download size depends on Google's package revisions and the components already installed.

### 4. Check KVM access

Check whether the Linux KVM device exists:

```bash
ls -l /dev/kvm
```

If `/dev/kvm` exists but your user does not have access, a common Debian/Ubuntu fix is:

```bash
sudo usermod -aG kvm "$USER"
```

Log out and log back in for the group change to take effect.

Do not run ApkStart Linux as root to work around KVM permissions. Configure normal user access instead.

### 5. Verify the runtime

Run:

```bash
apkstart-linux --doctor
```

The diagnostic command reports the availability of the Android SDK tools and runtime. Resolve any missing component before trying to install an APK.

---

## First launch

Once the SDK components and AVD are installed:

```bash
apkstart-linux
```

The application opens its desktop interface. Start the Android runtime from the application, or start it from a terminal:

```bash
apkstart-linux --start
```

The first emulator boot can take longer than later launches. Wait for Android to finish booting before installing or launching applications.

You can inspect connected Android devices with:

```bash
adb devices
```

A running emulator should appear in the list.

---

## Using the graphical interface

The GUI groups the common tasks into application management, runtime management, and shared-file transfer.

### Install an APK

1. Start ApkStart Linux.
2. Start the Android runtime if it is not already running.
3. Choose the **Install APK** action.
4. Select a local `.apk` file.
5. Wait for ADB to finish installation.
6. The application should appear in the managed application list.

The APK must be a regular, installable single APK. See [Known limitations](#known-limitations) for unsupported package formats.

### Launch an installed application

Select the application in the list and use the launch action. The application starts inside the Android Emulator.

You can also use its generated Linux application-menu launcher if one has been created.

### Uninstall an application

Select the managed application and choose the uninstall action. This removes the Android package from the virtual device and updates the managed launcher state.

### Android runtime tab

Use the runtime area to inspect SDK/AVD status and start or stop the emulator. If the runtime cannot start, run `apkstart-linux --doctor` and review the reported missing tools or configuration.

### Shared files tab

Use the shared-files area to send files to Android or retrieve files from Android. This is a manual transfer workflow, not a background synchronization service.

---

## Command-line usage

After installation, use `apkstart-linux`. When running from the source directory, use `./main.py`.

### Diagnostics

```bash
apkstart-linux --doctor
```

Prints diagnostics about the SDK, ADB, emulator, AVD, and KVM environment.

### Start the emulator

```bash
apkstart-linux --start
```

Starts the configured AVD or reuses an already-running managed emulator.

### Install an APK

```bash
apkstart-linux --install /path/to/application.apk
```

Installs the specified APK on the running Android device.

### Launch an Android package

```bash
apkstart-linux --launch com.example.application
```

Replace the example package name with the actual Android application ID.

### Uninstall an Android package

```bash
apkstart-linux --uninstall com.example.application
```

### Register APK file association

```bash
apkstart-linux --register-apk
```

Registers the Android APK MIME type with the current user's desktop environment, where supported.

### Transfer shared files

Push local shared-folder contents to Android:

```bash
apkstart-linux --push-shared
```

Pull shared-folder contents from Android:

```bash
apkstart-linux --pull-shared
```

### Stop the emulator

```bash
apkstart-linux --stop
```

### Command summary

| Command | Purpose |
|---|---|
| `apkstart-linux` | Open the GUI |
| `apkstart-linux --doctor` | Diagnose the local Android environment |
| `apkstart-linux --start` | Start the configured emulator |
| `apkstart-linux --install FILE.apk` | Install an APK |
| `apkstart-linux --launch PACKAGE` | Launch an installed package |
| `apkstart-linux --uninstall PACKAGE` | Uninstall a package |
| `apkstart-linux --register-apk` | Register `.apk` file association |
| `apkstart-linux --push-shared` | Send shared files to Android |
| `apkstart-linux --pull-shared` | Retrieve shared files from Android |
| `apkstart-linux --stop` | Stop the managed emulator |

---

## APK file association

The optional APK association lets your desktop environment open `.apk` files with ApkStart Linux.

Run:

```bash
apkstart-linux --register-apk
```

The exact behavior depends on the desktop environment and its MIME/application handling. You may need to choose ApkStart Linux as the default application for APK files in your file manager.

This association does not make APKs executable on the Linux host. It simply invokes ApkStart Linux to install them into the Android virtual device.

---

## Shared files

ApkStart Linux uses a host-side directory:

```text
~/ApkStartShared
```

The Android-side directory is:

```text
/sdcard/ApkStartShared
```

Create the host directory if necessary:

```bash
mkdir -p "$HOME/ApkStartShared"
```

To send files from Linux to Android:

```bash
apkstart-linux --push-shared
```

To retrieve files from Android to Linux:

```bash
apkstart-linux --pull-shared
```

Transfers are initiated manually. This release does not monitor the folders or continuously synchronize changes in both directions.

---

## Configuration and data locations

The SDK and AVD can be customized with environment variables.

| Variable | Default | Purpose |
|---|---|---|
| `ANDROID_SDK_ROOT` | `~/Android/Sdk` | Android SDK directory |
| `ANDROID_HOME` | Falls back to SDK root | Legacy SDK environment variable |
| `APKSTART_AVD` | `apkstart-linux` | Managed Android Virtual Device name |
| `ANDROID_AVD_HOME` | `~/.android/avd` | AVD storage directory |
| `APKSTART_ANDROID_API` | `35` | Android API level used by setup script |
| `APKSTART_BUILD_TOOLS` | `35.0.0` | Android Build-Tools version used by setup script |

Example:

```bash
export ANDROID_SDK_ROOT="$HOME/Android/Sdk"
export APKSTART_AVD="apkstart-linux"
```

The runtime log is written to:

```text
~/.local/share/apkstart-linux/logs/emulator.log
```

The per-user source installer places application files in:

```text
~/.local/lib/apkstart-linux
```

and creates a command under:

```text
~/.local/bin/apkstart-linux
```

---

## Troubleshooting

### `sdkmanager` was not found

Install Google's Android Command-Line Tools and verify that this file exists:

```text
$ANDROID_SDK_ROOT/cmdline-tools/latest/bin/sdkmanager
```

Then verify:

```bash
command -v sdkmanager
sdkmanager --version
```

Make sure `ANDROID_SDK_ROOT` points to the SDK root, not to the `cmdline-tools` subdirectory.

### `adb` was not found

Install Android SDK Platform-Tools and ensure this directory is on `PATH`:

```text
$ANDROID_SDK_ROOT/platform-tools
```

Verify:

```bash
adb version
```

### The emulator is slow or refuses to start

Check virtualization support and KVM permissions:

```bash
ls -l /dev/kvm
groups
```

Make sure hardware virtualization is enabled in the machine firmware and that your user can access `/dev/kvm`.

### The emulator is not listed by ADB

Start the emulator and inspect:

```bash
adb devices
```

If it is listed as `offline`, wait for boot to complete. You can also restart the ADB server:

```bash
adb kill-server
adb start-server
adb devices
```

### An APK cannot be installed

Check that:

- The file is a valid, complete APK.
- The Android runtime has fully booted.
- The device has enough free storage.
- The APK supports the Android version and CPU architecture in the virtual device.
- The application is not distributed as a split APK set requiring a different installation workflow.

For more information, inspect the ADB error output and the application's runtime log.

### An application installs but immediately closes

Some Android applications depend on hardware, device integrity, Google services, ARM-only native libraries, DRM, anti-cheat systems, or other environment properties that may not be available in an emulator. ApkStart Linux cannot guarantee that every Android application will work.

### Desktop launcher does not appear

Confirm that `~/.local/share/applications` is available and that your desktop environment refreshes application entries. Log out and back in if necessary.

### Wayland window title behavior

Wayland compositors restrict applications from manipulating other windows. Optional `wmctrl` behavior is primarily intended for X11 and may not work under Wayland. The emulator itself should still run as a normal application window if the host graphics and emulator configuration are supported.

---

## Known limitations

Version 0.1.0 is an early implementation. Known limitations include:

- **One emulator window:** all managed Android apps run inside the same Android Emulator instance.
- **No embedded per-app windows:** the Windows version's native window parenting behavior is not implemented.
- **Manual file transfer:** shared files are transferred on demand; there is no continuous two-way sync.
- **Single APK only:** `.apks`, `.xapk`, split APK sets, and OBB expansion bundles are not handled as a unified installation workflow.
- **No bundled Android runtime:** users install SDK components and system images separately.
- **x86_64 runtime provisioning:** the supplied setup script currently targets x86_64 Linux only.
- **App compatibility varies:** applications may reject emulators or require hardware, ARM translation, DRM, Play Integrity, or other unavailable services.
- **No guaranteed Wayland window control:** window-title manipulation is optional and may be unavailable on Wayland.
- **No feature parity claim:** advanced features from the original project are outside the scope of this first Linux release.

---

## Uninstallation

### Remove a per-user source installation

If installed using `install.sh`, run the project's uninstaller from the source directory:

```bash
./uninstall.sh
```

The uninstaller removes the per-user ApkStart Linux shell and its desktop entry. It intentionally preserves the Android virtual device and its application data.

### Remove the Debian package

```bash
sudo apt remove apkstart-linux
```

To remove package configuration files as well, use:

```bash
sudo apt purge apkstart-linux
```

Removing ApkStart Linux does not automatically remove the separately installed Android SDK or AVD.

### Remove the Android virtual device (optional)

Only do this if you also want to delete the virtual device and its installed apps/data:

```bash
avdmanager delete avd --name apkstart-linux
```

You can remove the SDK directory too, but be careful: other Android development tools may use it.

---

## Development and testing

Clone the repository and enter the project directory:

```bash
git clone https://github.com/YOUR_USERNAME/apkstart-linux.git
cd apkstart-linux
```

Run the unit tests:

```bash
python3 -m unittest discover -s tests -v
```

Run Python bytecode compilation checks:

```bash
python3 -m compileall -q main.py apkstart_linux tests
```

Run the runtime diagnostic:

```bash
./main.py --doctor
```

The unit tests cover local application logic and helper behavior. They do not replace an end-to-end test with a real Android Emulator. A successful `--doctor` check is also not proof that every APK will install or run correctly.

### Contributing

Bug reports, documentation improvements, and pull requests are welcome.

When reporting a problem, include:

- Linux distribution and version.
- CPU architecture.
- Desktop session (X11 or Wayland).
- Python and Java versions.
- Android Emulator and Platform-Tools versions.
- Output of `apkstart-linux --doctor`.
- Relevant error messages (remove personal paths or sensitive information if needed).

Please avoid reporting emulator incompatibilities as ApkStart Linux defects unless the problem can be reproduced as an issue in this application itself.

---

## Building the Debian package

From the repository root:

```bash
chmod +x build-deb.sh
./build-deb.sh
```

The package is written to:

```text
dist/apkstart-linux_0.1.0_amd64.deb
```

The architecture suffix is determined by the packaging script/build environment.

The DEB contains the ApkStart Linux application shell and Linux integration files. It does not contain Google's Android Emulator, SDK, system image, or Play Store components.

---

## Roadmap

Potential areas for future development include:

- Better first-run SDK discovery and setup guidance.
- Improved emulator lifecycle feedback and boot-state detection.
- More robust APK metadata and icon handling.
- Better desktop-environment integration across X11 and Wayland.
- Split APK / APK set installation support.
- Automated integration tests against a real emulator.
- Improved shared-folder workflows.
- Additional distribution packages (for example, AppImage or RPM).

These are ideas, not promises or features currently included in 0.1.0.

---

## Credits and acknowledgements

### Original project

This project is inspired by **[ApkStart](https://github.com/RoutineMiku/apkstart)**, created and maintained by **[RoutineMiku](https://github.com/RoutineMiku)**.

The original project established the workflow and product idea that inspired this Linux implementation: make Android applications easier to install, launch, and access from a desktop environment.

- Original repository: <https://github.com/RoutineMiku/apkstart>
- Original author: RoutineMiku
- Original project license: MIT

**All credit for the original ApkStart project, its original source code, design, and Windows implementation belongs to RoutineMiku and the original contributors.** This repository is a separate Linux implementation and should not be mistaken for the official upstream project.

### Platform tooling

This project relies on tools and components provided by their respective maintainers:

- Android SDK and Android Emulator: <https://developer.android.com/>
- Android Debug Bridge (ADB): <https://developer.android.com/tools/adb>
- Python: <https://www.python.org/>
- Tkinter: <https://docs.python.org/3/library/tkinter.html>

Android SDK packages, system images, Google Play components, and other third-party components are governed by their own licenses and terms. They are not relicensed by this project.

---

## Licensing

ApkStart Linux's own code is distributed under the MIT License. See [`LICENSE`](LICENSE).

The original ApkStart project is also published under the MIT License. Its original license notice is preserved separately in [`UPSTREAM-LICENSE`](UPSTREAM-LICENSE) for attribution and license clarity.

The two projects are separate. The presence of the upstream license does not imply that RoutineMiku authored, reviewed, endorsed, or maintains this Linux implementation.

Third-party Android SDK components remain subject to Google's and their respective licensors' terms.

---

## Disclaimer

ApkStart Linux is provided "as is", without warranty of any kind. Android application compatibility depends on the application, Android image, host hardware, emulator configuration, and third-party services. Back up important virtual-device data before making changes.

**ApkStart Linux is an unofficial community project. It is not affiliated with, sponsored by, or endorsed by RoutineMiku or Google.**
