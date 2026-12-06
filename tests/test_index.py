"""Tests for the Index class."""

import unittest

from index import Index


class TestIndex(unittest.TestCase):
    def setUp(self):
        self.index = Index()

    def test_get_missing_key_returns_none(self):
        self.assertIsNone(self.index.get("nope"))

    def test_set_and_get(self):
        self.index.set("name", "alice")
        self.assertEqual(self.index.get("name"), "alice")

    def test_last_write_wins(self):
        self.index.set("name", "alice")
        self.index.set("name", "bob")
        self.assertEqual(self.index.get("name"), "bob")
        self.assertEqual(len(self.index), 1)

    def test_keys_stay_sorted(self):
        for key in ["d", "a", "c", "e", "b"]:
            self.index.set(key, key.upper())
        self.assertEqual(self.index.keys(), ["a", "b", "c", "d", "e"])

    def test_delete(self):
        self.index.set("a", "1")
        self.assertTrue(self.index.delete("a"))
        self.assertFalse(self.index.delete("a"))
        self.assertFalse(self.index.contains("a"))

    def test_contains(self):
        self.index.set("a", "1")
        self.assertTrue(self.index.contains("a"))
        self.assertFalse(self.index.contains("b"))

    def test_keys_in_range(self):
        for key in ["a", "b", "c", "d", "e"]:
            self.index.set(key, "x")
        self.assertEqual(self.index.keys_in_range("b", "d"), ["b", "c", "d"])

    def test_keys_in_range_open_ends(self):
        for key in ["a", "b", "c", "d", "e"]:
            self.index.set(key, "x")
        self.assertEqual(self.index.keys_in_range("", "c"), ["a", "b", "c"])
        self.assertEqual(self.index.keys_in_range("d", ""), ["d", "e"])
        self.assertEqual(self.index.keys_in_range("", ""), ["a", "b", "c", "d", "e"])

    def test_items(self):
        self.index.set("b", "2")
        self.index.set("a", "1")
        self.assertEqual(self.index.items(), [("a", "1"), ("b", "2")])

    def test_clear(self):
        self.index.set("a", "1")
        self.index.clear()
        self.assertEqual(len(self.index), 0)


if __name__ == "__main__":
    unittest.main()
