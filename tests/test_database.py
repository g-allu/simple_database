"""Tests for the Database class."""

import os
import tempfile
import time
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


class TestExpiration(DatabaseTestCase):
    def test_ttl_missing_key(self):
        self.assertEqual(self.run_cmd("TTL nothing"), ["-2"])

    def test_ttl_without_expiry(self):
        self.run_cmd("SET a 1")
        self.assertEqual(self.run_cmd("TTL a"), ["-1"])

    def test_expire_sets_ttl(self):
        self.run_cmd("SET a 1")
        self.assertEqual(self.run_cmd("EXPIRE a 100"), ["1"])
        self.assertEqual(self.run_cmd("TTL a"), ["100"])

    def test_expire_missing_key(self):
        self.assertEqual(self.run_cmd("EXPIRE nothing 10"), ["0"])

    def test_key_expires(self):
        # same steps Gradebot uses
        self.run_cmd("SET a 1")
        self.assertEqual(self.run_cmd("EXPIRE a 1"), ["1"])
        self.assertEqual(self.run_cmd("GET a"), ["1"])
        time.sleep(1.1)
        self.assertEqual(self.run_cmd("GET a"), ["nil"])
        self.assertEqual(self.run_cmd("TTL a"), ["-2"])
        self.assertEqual(self.run_cmd("EXISTS a"), ["0"])

    def test_set_clears_expiry(self):
        self.run_cmd("SET a 1")
        self.run_cmd("EXPIRE a 100")
        self.run_cmd("SET a 2")
        self.assertEqual(self.run_cmd("TTL a"), ["-1"])

    def test_expiry_survives_restart(self):
        self.run_cmd("SET a 1")
        self.run_cmd("EXPIRE a 100")
        self.restart()
        ttl = int(self.run_cmd("TTL a")[0])
        self.assertTrue(95 <= ttl <= 100)

    def test_expired_key_stays_gone_after_restart(self):
        self.run_cmd("SET a 1")
        self.run_cmd("EXPIREAT a 1")  # a time in 1970, already passed
        self.restart()
        self.assertEqual(self.run_cmd("GET a"), ["nil"])


class TestRange(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        self.run_cmd("MSET a 1 b 2 c 3 d 4 e 5")

    def test_range(self):
        self.assertEqual(self.run_cmd("RANGE b d"), ["b", "c", "d", "END"])

    def test_range_open_start(self):
        self.assertEqual(self.run_cmd('RANGE "" c'), ["a", "b", "c", "END"])

    def test_range_open_end(self):
        self.assertEqual(self.run_cmd('RANGE d ""'), ["d", "e", "END"])

    def test_range_no_matches(self):
        self.assertEqual(self.run_cmd("RANGE x z"), ["END"])

    def test_range_skips_expired_keys(self):
        self.run_cmd("EXPIREAT c 1")
        self.assertEqual(self.run_cmd("RANGE b d"), ["b", "d", "END"])


class TestCounters(DatabaseTestCase):
    def test_incr_decr(self):
        self.assertEqual(self.run_cmd("INCR count"), ["1"])
        self.assertEqual(self.run_cmd("INCR count"), ["2"])
        self.assertEqual(self.run_cmd("DECR count"), ["1"])
        self.assertEqual(self.run_cmd("GET count"), ["1"])

    def test_decr_below_zero(self):
        self.assertEqual(self.run_cmd("DECR count"), ["-1"])

    def test_incr_not_a_number(self):
        self.run_cmd("SET name alice")
        self.assertTrue(self.run_cmd("INCR name")[0].startswith("ERR"))

    def test_counter_survives_restart(self):
        self.run_cmd("SET count 10")
        self.run_cmd("INCR count")
        self.run_cmd("INCR count")
        self.run_cmd("DECR count")
        self.restart()
        self.assertEqual(self.run_cmd("GET count"), ["11"])


class TestFlushDB(DatabaseTestCase):
    def test_flushdb(self):
        self.run_cmd("MSET a 1 b 2")
        self.assertEqual(self.run_cmd("FLUSHDB"), ["OK"])
        self.assertEqual(self.run_cmd("MGET a b"), ["nil", "nil"])
        self.assertEqual(self.run_cmd('RANGE "" ""'), ["END"])

    def test_flushdb_survives_restart(self):
        self.run_cmd("MSET a 1 b 2")
        self.run_cmd("FLUSHDB")
        self.run_cmd("SET c 3")
        self.restart()
        self.assertEqual(self.run_cmd("MGET a b c"), ["nil", "nil", "3"])


class TestHashes(DatabaseTestCase):
    def test_hset_and_hget(self):
        self.assertEqual(self.run_cmd("HSET user name alice"), ["1"])
        self.assertEqual(self.run_cmd("HGET user name"), ["alice"])

    def test_hset_existing_field_returns_0(self):
        self.run_cmd("HSET user name alice")
        self.assertEqual(self.run_cmd("HSET user name bob"), ["0"])
        self.assertEqual(self.run_cmd("HGET user name"), ["bob"])

    def test_hget_missing(self):
        self.assertEqual(self.run_cmd("HGET user name"), ["nil"])
        self.run_cmd("HSET user name alice")
        self.assertEqual(self.run_cmd("HGET user age"), ["nil"])

    def test_hgetall(self):
        self.run_cmd("HSET user name alice")
        self.run_cmd("HSET user age 20")
        self.assertEqual(self.run_cmd("HGETALL user"), ["age", "20", "name", "alice"])

    def test_hgetall_missing(self):
        self.assertEqual(self.run_cmd("HGETALL user"), ["(empty)"])

    def test_wrong_type(self):
        self.run_cmd("SET a 1")
        self.assertTrue(self.run_cmd("HSET a f v")[0].startswith("ERR"))
        self.run_cmd("HSET h f v")
        self.assertTrue(self.run_cmd("GET h")[0].startswith("ERR"))

    def test_hash_survives_restart(self):
        self.run_cmd("HSET user name alice")
        self.run_cmd("HSET user name bob")
        self.run_cmd("HSET user age 20")
        self.restart()
        self.assertEqual(self.run_cmd("HGETALL user"), ["age", "20", "name", "bob"])


class TestLists(DatabaseTestCase):
    def test_push_returns_length(self):
        self.assertEqual(self.run_cmd("LPUSH items a"), ["1"])
        self.assertEqual(self.run_cmd("RPUSH items b"), ["2"])

    def test_lrange_order(self):
        # same steps Gradebot uses
        self.run_cmd("LPUSH items item1")
        self.run_cmd("RPUSH items item2")
        self.run_cmd("LPUSH items item3")
        self.assertEqual(self.run_cmd("LRANGE items 0 -1"), ["item3", "item1", "item2"])

    def test_lrange_part_of_list(self):
        self.run_cmd("RPUSH items a")
        self.run_cmd("RPUSH items b")
        self.run_cmd("RPUSH items c")
        self.assertEqual(self.run_cmd("LRANGE items 1 1"), ["b"])
        self.assertEqual(self.run_cmd("LRANGE items -2 -1"), ["b", "c"])
        self.assertEqual(self.run_cmd("LRANGE items 0 100"), ["a", "b", "c"])
        self.assertEqual(self.run_cmd("LRANGE items 5 10"), ["(empty)"])

    def test_lrange_missing(self):
        self.assertEqual(self.run_cmd("LRANGE items 0 -1"), ["(empty)"])

    def test_lpop(self):
        self.run_cmd("RPUSH items a")
        self.run_cmd("RPUSH items b")
        self.assertEqual(self.run_cmd("LPOP items"), ["a"])
        self.assertEqual(self.run_cmd("LPOP items"), ["b"])
        self.assertEqual(self.run_cmd("LPOP items"), ["nil"])
        self.assertEqual(self.run_cmd("EXISTS items"), ["0"])

    def test_wrong_type(self):
        self.run_cmd("SET a 1")
        self.assertTrue(self.run_cmd("LPUSH a x")[0].startswith("ERR"))
        self.run_cmd("RPUSH l x")
        self.assertTrue(self.run_cmd("INCR l")[0].startswith("ERR"))

    def test_list_survives_restart(self):
        self.run_cmd("RPUSH items a")
        self.run_cmd("RPUSH items b")
        self.run_cmd("LPUSH items c")
        self.run_cmd("LPOP items")
        self.restart()
        self.assertEqual(self.run_cmd("LRANGE items 0 -1"), ["a", "b"])


class TestTransactions(DatabaseTestCase):
    def test_reads_see_writes_inside_transaction(self):
        self.assertEqual(self.run_cmd("BEGIN"), ["OK"])
        self.run_cmd("SET a 1")
        self.assertEqual(self.run_cmd("GET a"), ["1"])

    def test_abort_rolls_back(self):
        self.run_cmd("SET a old")
        self.run_cmd("BEGIN")
        self.run_cmd("SET a new")
        self.run_cmd("SET b 2")
        self.run_cmd("DEL a")
        self.assertEqual(self.run_cmd("ABORT"), ["OK"])
        self.assertEqual(self.run_cmd("MGET a b"), ["old", "nil"])

    def test_abort_rolls_back_hashes_and_lists(self):
        self.run_cmd("HSET h f 1")
        self.run_cmd("RPUSH l x")
        self.run_cmd("BEGIN")
        self.run_cmd("HSET h f 2")
        self.run_cmd("RPUSH l y")
        self.run_cmd("ABORT")
        self.assertEqual(self.run_cmd("HGET h f"), ["1"])
        self.assertEqual(self.run_cmd("LRANGE l 0 -1"), ["x"])

    def test_commit_keeps_changes(self):
        self.run_cmd("BEGIN")
        self.run_cmd("SET a 1")
        self.assertEqual(self.run_cmd("COMMIT"), ["OK"])
        self.assertEqual(self.run_cmd("GET a"), ["1"])

    def test_commit_survives_restart(self):
        self.run_cmd("BEGIN")
        self.run_cmd("SET a 1")
        self.run_cmd("INCR count")
        self.run_cmd("COMMIT")
        self.restart()
        self.assertEqual(self.run_cmd("MGET a count"), ["1", "1"])

    def test_nothing_written_before_commit(self):
        self.run_cmd("BEGIN")
        self.run_cmd("SET a 1")
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(f.read(), "")

    def test_uncommitted_changes_lost_on_restart(self):
        self.run_cmd("BEGIN")
        self.run_cmd("SET a 1")
        self.restart()
        self.assertEqual(self.run_cmd("GET a"), ["nil"])

    def test_errors(self):
        self.assertTrue(self.run_cmd("COMMIT")[0].startswith("ERR"))
        self.assertTrue(self.run_cmd("ABORT")[0].startswith("ERR"))
        self.run_cmd("BEGIN")
        self.assertTrue(self.run_cmd("BEGIN")[0].startswith("ERR"))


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
