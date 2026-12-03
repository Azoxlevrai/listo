"""Tests for the Listo data layer (todo_app.load_data / save_data)."""

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from todo_app import load_data, save_data


class DataLayerTests(unittest.TestCase):
    def setUp(self):
        self.fd, self.path = tempfile.mkstemp(suffix=".json")
        os.close(self.fd)

    def tearDown(self):
        for suffix in ("", ".tmp", ".corrupt"):
            path = self.path + suffix
            if os.path.exists(path):
                os.remove(path)

    def test_missing_file_returns_empty_dict(self):
        os.remove(self.path)
        self.assertEqual(load_data(self.path), {})

    def test_save_then_load_roundtrip(self):
        data = {
            "Groceries": [{"text": "Milk", "done": False},
                          {"text": "Eggs", "done": True}],
            "Work": [],
        }
        save_data(data, self.path)
        self.assertEqual(load_data(self.path), data)

    def test_corrupt_file_backed_up_and_ignored(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{not valid json")
        self.assertEqual(load_data(self.path), {})
        self.assertTrue(os.path.exists(self.path + ".corrupt"))

    def test_non_dict_json_returns_empty_dict(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump([1, 2, 3], f)
        self.assertEqual(load_data(self.path), {})

    def test_save_is_atomic(self):
        save_data({"A": []}, self.path)
        save_data({"B": []}, self.path)
        self.assertFalse(os.path.exists(self.path + ".tmp"))
        self.assertEqual(load_data(self.path), {"B": []})

    def test_unicode_task_text_roundtrips(self):
        data = {"Liste": [{"text": "café ☕ naïve", "done": False}]}
        save_data(data, self.path)
        self.assertEqual(load_data(self.path), data)


if __name__ == "__main__":
    unittest.main()
