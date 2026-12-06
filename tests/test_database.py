"""Tests for the Database class."""

import os
import tempfile
import time
import unittest

from database import Database


class TestDatabase(unittest.TestCase):
    def setUp(self):
        # every test gets a fresh database in a temporary folder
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

    def test_set_get_del_exists(self):
        self.assertEqual(self.run_cmd("GET a"), ["nil"])
        self.assertEqual(self.run_cmd("SET a 1"), ["OK"])
        self.run_cmd("SET a 2")
        self.assertEqual(self.run_cmd("GET a"), ["2"])
        self.assertEqual(self.run_cmd("EXISTS a"), ["1"])
        self.assertEqual(self.run_cmd("DEL a"), ["1"])
        self.assertEqual(self.run_cmd("EXISTS a"), ["0"])
        self.assertEqual(self.run_cmd("GET a"), ["nil"])

    def test_mset_mget(self):
        self.assertEqual(self.run_cmd("MSET a 1 b 2"), ["OK"])
        self.assertEqual(self.run_cmd("MGET b a z"), ["2", "1", "nil"])

    def test_expire_and_ttl(self):
        self.assertEqual(self.run_cmd("TTL a"), ["-2"])
        self.run_cmd("SET a 1")
        self.assertEqual(self.run_cmd("TTL a"), ["-1"])
        self.assertEqual(self.run_cmd("EXPIRE a 1"), ["1"])
        self.assertEqual(self.run_cmd("GET a"), ["1"])
        time.sleep(1.1)
        self.assertEqual(self.run_cmd("GET a"), ["nil"])
        self.assertEqual(self.run_cmd("TTL a"), ["-2"])

    def test_range(self):
        self.run_cmd("MSET a 1 b 2 c 3 d 4 e 5")
        self.assertEqual(self.run_cmd("RANGE b d"), ["b", "c", "d", "END"])
        self.assertEqual(self.run_cmd('RANGE "" c'), ["a", "b", "c", "END"])
        self.assertEqual(self.run_cmd('RANGE d ""'), ["d", "e", "END"])

    def test_incr_decr(self):
        self.assertEqual(self.run_cmd("INCR count"), ["1"])
        self.assertEqual(self.run_cmd("INCR count"), ["2"])
        self.assertEqual(self.run_cmd("DECR count"), ["1"])
        self.run_cmd("SET name alice")
        self.assertTrue(self.run_cmd("INCR name")[0].startswith("ERR"))

    def test_flushdb(self):
        self.run_cmd("MSET a 1 b 2")
        self.assertEqual(self.run_cmd("FLUSHDB"), ["OK"])
        self.assertEqual(self.run_cmd("MGET a b"), ["nil", "nil"])

    def test_hashes(self):
        self.assertEqual(self.run_cmd("HSET user name alice"), ["1"])
        self.assertEqual(self.run_cmd("HSET user age 20"), ["1"])
        self.assertEqual(self.run_cmd("HGET user name"), ["alice"])
        self.assertEqual(self.run_cmd("HGET user nope"), ["nil"])
        self.assertEqual(self.run_cmd("HGETALL user"), ["age", "20", "name", "alice"])

    def test_lists(self):
        # same steps Gradebot uses
        self.assertEqual(self.run_cmd("LPUSH items item1"), ["1"])
        self.assertEqual(self.run_cmd("RPUSH items item2"), ["2"])
        self.run_cmd("LPUSH items item3")
        self.assertEqual(self.run_cmd("LRANGE items 0 -1"), ["item3", "item1", "item2"])
        self.assertEqual(self.run_cmd("LPOP items"), ["item3"])

    def test_transaction_abort(self):
        self.run_cmd("SET a old")
        self.assertEqual(self.run_cmd("BEGIN"), ["OK"])
        self.run_cmd("SET a new")
        self.assertEqual(self.run_cmd("GET a"), ["new"])  # sees its own write
        self.assertEqual(self.run_cmd("ABORT"), ["OK"])
        self.assertEqual(self.run_cmd("GET a"), ["old"])

    def test_transaction_commit_survives_restart(self):
        self.run_cmd("BEGIN")
        self.run_cmd("SET a 1")
        self.assertEqual(self.run_cmd("COMMIT"), ["OK"])
        self.restart()
        self.assertEqual(self.run_cmd("GET a"), ["1"])

    def test_everything_survives_restart(self):
        self.run_cmd("SET a 1")
        self.run_cmd("SET a 2")
        self.run_cmd("SET b 3")
        self.run_cmd("DEL b")
        self.run_cmd("EXPIRE a 100")
        self.run_cmd("HSET h f v")
        self.run_cmd("RPUSH l x")
        self.restart()
        self.assertEqual(self.run_cmd("MGET a b"), ["2", "nil"])
        self.assertTrue(0 < int(self.run_cmd("TTL a")[0]) <= 100)
        self.assertEqual(self.run_cmd("HGET h f"), ["v"])
        self.assertEqual(self.run_cmd("LRANGE l 0 -1"), ["x"])


if __name__ == "__main__":
    unittest.main()
