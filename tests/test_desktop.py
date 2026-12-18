import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from apkstart_linux.desktop import DesktopIntegration


class DesktopTests(unittest.TestCase):
    def test_launcher_escapes_label_and_records_exec(self):
        with tempfile.TemporaryDirectory() as temp:
            d = DesktopIntegration()
            d.applications = Path(temp)
            d.entrypoint = Path(temp) / "My Apps" / "main.py"
            with patch("apkstart_linux.desktop.sys.executable", "/usr/bin/python3"):
                path = d.write_app_launcher("org.example.app", "Books & Notes", None)
            content = path.read_text(encoding="utf-8")
            self.assertIn("Name=Books & Notes", content)
            self.assertIn(f'"{d.entrypoint}" --launch org.example.app', content)
            self.assertIn("Icon=apkstart-linux", content)

    def test_apk_association_registers_mime_glob_and_can_be_removed(self):
        with tempfile.TemporaryDirectory() as temp:
            d = DesktopIntegration()
            root = Path(temp)
            d.applications = root / "applications"
            d.applications.mkdir()
            d.association_file = d.applications / "apkstart-linux-apk.desktop"
            d.mime_package_file = root / "mime" / "packages" / "apkstart-linux.xml"
            d.entrypoint = root / "main.py"
            with patch("apkstart_linux.desktop.shutil.which", return_value=None):
                d.register_apk_association()
                self.assertTrue(d.association_file.exists())
                self.assertIn("--open-apk %f", d.association_file.read_text(encoding="utf-8"))
                self.assertIn('glob pattern="*.apk"', d.mime_package_file.read_text(encoding="utf-8"))
                d.unregister_apk_association()
            self.assertFalse(d.association_file.exists())
            self.assertFalse(d.mime_package_file.exists())


if __name__ == "__main__":
    unittest.main()
