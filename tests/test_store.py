import json
import tempfile
import unittest
from pathlib import Path

from apkstart_linux.config import AppStore


class StoreTests(unittest.TestCase):
    def test_atomic_save_load_and_delete(self):
        with tempfile.TemporaryDirectory() as temp:
            store = AppStore()
            store.path = Path(temp) / "apps.json"
            store.upsert("org.example.app", {"label": "Example"})
            self.assertEqual(store.get("org.example.app"), {"label": "Example"})
            raw = json.loads(store.path.read_text(encoding="utf-8"))
            self.assertEqual(raw["schema"], 1)
            store.delete("org.example.app")
            self.assertIsNone(store.get("org.example.app"))

    def test_corrupt_json_recovers_as_empty(self):
        with tempfile.TemporaryDirectory() as temp:
            store = AppStore()
            store.path = Path(temp) / "apps.json"
            store.path.write_text("{not json", encoding="utf-8")
            self.assertEqual(store.load(), {})


if __name__ == "__main__":
    unittest.main()
