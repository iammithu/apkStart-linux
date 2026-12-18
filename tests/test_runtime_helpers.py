import unittest

from apkstart_linux.sdk import _version_key
from pathlib import Path


class SDKHelpersTests(unittest.TestCase):
    def test_build_tools_versions_sort_numerically(self):
        versions = [Path("35.0.0"), Path("9.0.0"), Path("34.0.1")]
        self.assertEqual([p.name for p in sorted(versions, key=_version_key)], ["9.0.0", "34.0.1", "35.0.0"])


if __name__ == "__main__":
    unittest.main()
