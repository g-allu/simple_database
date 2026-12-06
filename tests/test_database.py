"""Tests for the Database class."""

import os
import tempfile
import unittest

from database import Database


class DatabaseTestCase(unittest.TestCase):
    """Gives every test a fresh database in a temporary folder."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "data.db")
        self.db = Database(self.path)

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def run_cmd(self, line):
        return self.db.execute(line)

    def restart(self):
        """Close the database and open it again from data.db."""
        self.db.close()
        self.db = Database(self.path)


class TestBasicCommands(DatabaseTestCase):
    def test_set_and_get(self):
        self.assertEqual(self.run_cmd("SET name alice"), ["OK"])
        self.assertEqual(self.run_cmd("GET name"), ["alice"])

    def test_get_missing_key(self):
        self.assertEqual(self.run_cmd("GET nothing"), ["nil"])

    def test_overwrite(self):
        self.run_cmd("SET name alice")
        self.run_cmd("SET name bob")
        self.assertEqual(self.run_cmd("GET name"), ["bob"])

    def test_commands_are_case_insensitive(self):
        self.assertEqual(self.run_cmd("set a 1"), ["OK"])
        self.assertEqual(self.run_cmd("get a"), ["1"])

    def test_quoted_value_with_spaces(self):
        self.run_cmd('SET greeting "hello world"')
        self.assertEqual(self.run_cmd("GET greeting"), ["hello world"])

    def test_del_and_exists(self):
        self.run_cmd("SET a 1")
        self.assertEqual(self.run_cmd("EXISTS a"), ["1"])
        self.assertEqual(self.run_cmd("DEL a"), ["1"])
        self.assertEqual(self.run_cmd("EXISTS a"), ["0"])
        self.assertEqual(self.run_cmd("GET a"), ["nil"])
        self.assertEqual(self.run_cmd("DEL a"), ["0"])

    def test_mset_and_mget(self):
        self.assertEqual(self.run_cmd("MSET a 1 b 2 c 3"), ["OK"])
        self.assertEqual(self.run_cmd("MGET b a z"), ["2", "1", "nil"])

    def test_wrong_number_of_arguments(self):
        self.assertTrue(self.run_cmd("SET onlykey")[0].startswith("ERR"))
        self.assertTrue(self.run_cmd("MSET a 1 b")[0].startswith("ERR"))

    def test_unknown_command(self):
        self.assertTrue(self.run_cmd("FOO bar")[0].startswith("ERR"))


class TestPersistence(DatabaseTestCase):
    def test_data_file_created_after_set(self):
        self.run_cmd("SET a 1")
        self.assertTrue(os.path.exists(self.path))

    def test_values_survive_restart(self):
        self.run_cmd("SET a 1")
        self.run_cmd("SET a 2")
        self.run_cmd("MSET b 3 c 4")
        self.run_cmd('SET d "has spaces"')
        self.restart()
        self.assertEqual(self.run_cmd("MGET a b c d"), ["2", "3", "4", "has spaces"])

    def test_delete_survives_restart(self):
        self.run_cmd("SET a 1")
        self.run_cmd("DEL a")
        self.restart()
        self.assertEqual(self.run_cmd("GET a"), ["nil"])

    def test_reads_are_not_logged(self):
        self.run_cmd("SET a 1")
        self.run_cmd("GET a")
        self.run_cmd("EXISTS a")
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(f.read(), "SET a 1\n")


if __name__ == "__main__":
    unittest.main()
