import unittest
from pathlib import Path

from apkstart_linux.apk import parse_badging_output, valid_package_name


class APKMetadataTests(unittest.TestCase):
    def test_package_name_validation(self):
        self.assertTrue(valid_package_name("org.example.reader"))
        self.assertTrue(valid_package_name("com.example_app.client2"))
        self.assertFalse(valid_package_name("../bad"))
        self.assertFalse(valid_package_name("com..broken"))
        self.assertFalse(valid_package_name("123.example.app"))

    def test_parse_aapt_badging(self):
        output = """package: name='org.example.reader' versionCode='42' versionName='2.5.1' platformBuildVersionName='15'
application-label:'Reader Plus'
application-icon-160:'res/mipmap-mdpi-v4/ic_launcher.png'
application-icon-320:'res/mipmap-xhdpi-v4/ic_launcher.png'
"""
        info = parse_badging_output(output, Path("reader.apk"))
        self.assertEqual(info.package, "org.example.reader")
        self.assertEqual(info.label, "Reader Plus")
        self.assertEqual(info.version_name, "2.5.1")
        self.assertEqual(info.version_code, "42")
        self.assertEqual(info.icon_member, "res/mipmap-xhdpi-v4/ic_launcher.png")

    def test_invalid_package_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_badging_output("package: name='not a package' versionCode='1'\n", Path("bad.apk"))


if __name__ == "__main__":
    unittest.main()
