"""Tests for the Index class."""

import unittest

from index import Index


class TestIndex(unittest.TestCase):
    def test_set_get_and_overwrite(self):
        index = Index()
        self.assertIsNone(index.get("name"))
        index.set("name", "alice")
        index.set("name", "bob")  # last write wins
        self.assertEqual(index.get("name"), "bob")
        self.assertTrue(index.delete("name"))
        self.assertIsNone(index.get("name"))

    def test_keys_sorted_and_range(self):
        index = Index()
        for key in ["d", "a", "c", "e", "b"]:
            index.set(key, "x")
        self.assertEqual(index.keys(), ["a", "b", "c", "d", "e"])
        self.assertEqual(index.keys_in_range("b", "d"), ["b", "c", "d"])
        self.assertEqual(index.keys_in_range("", "b"), ["a", "b"])
        self.assertEqual(index.keys_in_range("d", ""), ["d", "e"])


if __name__ == "__main__":
    unittest.main()
