import subprocess
import unittest
from pathlib import Path
from types import SimpleNamespace

from apkstart_linux.runtime import AndroidRuntime, AVD_NAME


class RuntimeSelectionTests(unittest.TestCase):
    def test_runtime_ignores_other_emulators(self):
        tools = SimpleNamespace(adb=Path("/fake/adb"), emulator=Path("/fake/emulator"),
                                aapt=None, sdkmanager=None, avdmanager=None,
                                avd_names=lambda: [AVD_NAME, "personal-avd"])
        runtime = AndroidRuntime(tools=tools)
        runtime._online_emulators = lambda: ["emulator-5554", "emulator-5556"]

        def fake_run(args, *, timeout=30, serial=None, check=True):
            avd = "personal-avd" if serial == "emulator-5554" else AVD_NAME
            return subprocess.CompletedProcess(args, 0, stdout=f"{avd}\nOK\n", stderr="")

        runtime._run = fake_run
        self.assertEqual(runtime._managed_serial(), "emulator-5556")

    def test_no_emulator_means_no_managed_serial(self):
        tools = SimpleNamespace(adb=Path("/fake/adb"), emulator=Path("/fake/emulator"),
                                aapt=None, sdkmanager=None, avdmanager=None,
                                avd_names=lambda: [AVD_NAME])
        runtime = AndroidRuntime(tools=tools)
        runtime._online_emulators = lambda: []
        self.assertIsNone(runtime._managed_serial())


if __name__ == "__main__":
    unittest.main()
