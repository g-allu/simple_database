# Key-value database that saves every write to data.db and replays it on startup.

import copy
import math
import os
import shlex
import time

from index import Index


class Database:
    def __init__(self, path):
        self.path = path
        self.data = Index()  # key -> value
        self.expires = Index()  # key -> unix time when the key expires
        self.replaying = False  # True while loading data.db at startup

        # transaction state
        self.in_transaction = False
        self.pending_lines = []  # log lines waiting for COMMIT
        self.backup_data = None  # copy of the data from before BEGIN
        self.backup_expires = None

        self.load()
        # open in append mode so new writes go to the end of the log
        self.file = open(self.path, "a", encoding="utf-8")

    # runs every line in data.db again to rebuild the data
    def load(self):
        if not os.path.exists(self.path):
            return
        self.replaying = True
        with open(self.path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    self.execute(line)
        self.replaying = False

    # saves a write command to data.db, or holds it during a transaction
    def log(self, parts):
        if self.replaying:
            return
        # shlex.join adds quotes around values with spaces
        line = shlex.join(parts) + "\n"
        if self.in_transaction:
            self.pending_lines.append(line)
        else:
            self.write_to_disk(line)

    # fsync makes sure the write is on disk before we answer
    def write_to_disk(self, text):
        self.file.write(text)
        self.file.flush()
        os.fsync(self.file.fileno())

    def close(self):
        self.file.close()

    # deletes the key if its time-to-live has run out
    def remove_if_expired(self, key):
        expire_at = self.expires.get(key)
        if expire_at is not None and time.time() >= expire_at:
            self.data.delete(key)
            self.expires.delete(key)

    # looks up a key, expired keys count as missing
    def get_value(self, key):
        self.remove_if_expired(key)
        return self.data.get(key)

    # runs one command and returns a list of output lines
    def execute(self, line):
        try:
            parts = shlex.split(line)
        except ValueError:
            return ["ERR could not parse command"]
        if not parts:
            return []

        command = parts[0].upper()
        args = parts[1:]

        if command == "SET":
            return self.cmd_set(args)
        elif command == "GET":
            return self.cmd_get(args)
        elif command == "DEL":
            return self.cmd_del(args)
        elif command == "EXISTS":
            return self.cmd_exists(args)
        elif command == "MSET":
            return self.cmd_mset(args)
        elif command == "MGET":
            return self.cmd_mget(args)
        elif command == "EXPIRE":
            return self.cmd_expire(args)
        elif command == "EXPIREAT":
            return self.cmd_expireat(args)
        elif command == "TTL":
            return self.cmd_ttl(args)
        elif command == "RANGE":
            return self.cmd_range(args)
        elif command == "INCR":
            return self.cmd_incr_decr(args, 1, "INCR")
        elif command == "DECR":
            return self.cmd_incr_decr(args, -1, "DECR")
        elif command == "FLUSHDB":
            return self.cmd_flushdb(args)
        elif command == "HSET":
            return self.cmd_hset(args)
        elif command == "HGET":
            return self.cmd_hget(args)
        elif command == "HGETALL":
            return self.cmd_hgetall(args)
        elif command == "LPUSH":
            return self.cmd_push(args, "LPUSH")
        elif command == "RPUSH":
            return self.cmd_push(args, "RPUSH")
        elif command == "LRANGE":
            return self.cmd_lrange(args)
        elif command == "LPOP":
            return self.cmd_lpop(args)
        elif command == "BEGIN":
            return self.cmd_begin(args)
        elif command == "COMMIT":
            return self.cmd_commit(args)
        elif command == "ABORT":
            return self.cmd_abort(args)
        else:
            return ["ERR unknown command '" + parts[0] + "'"]

    def cmd_set(self, args):
        if len(args) != 2:
            return [wrong_args("SET")]
        key, value = args
        self.data.set(key, value)
        self.expires.delete(key)
        self.log(["SET", key, value])
        return ["OK"]

    def cmd_get(self, args):
        if len(args) != 1:
            return [wrong_args("GET")]
        value = self.get_value(args[0])
        if value is None:
            return [""]  # a missing key prints an empty line
        if not isinstance(value, str):
            return [WRONG_TYPE]
        return [value]

    def cmd_del(self, args):
        if len(args) < 1:
            return [wrong_args("DEL")]
        count = 0
        for key in args:
            self.remove_if_expired(key)
            if self.data.delete(key):
                self.expires.delete(key)
                count += 1
                self.log(["DEL", key])
        return [str(count)]

    def cmd_exists(self, args):
        if len(args) != 1:
            return [wrong_args("EXISTS")]
        if self.get_value(args[0]) is not None:
            return ["1"]
        return ["0"]

    def cmd_mset(self, args):
        if len(args) == 0 or len(args) % 2 != 0:
            return [wrong_args("MSET")]
        for i in range(0, len(args), 2):
            self.data.set(args[i], args[i + 1])
            self.expires.delete(args[i])
        self.log(["MSET"] + args)
        return ["OK"]

    def cmd_mget(self, args):
        if len(args) < 1:
            return [wrong_args("MGET")]
        output = []
        for key in args:
            value = self.get_value(key)
            if isinstance(value, str):
                output.append(value)
            else:
                output.append("nil")
        return output

    def cmd_expire(self, args):
        if len(args) != 2:
            return [wrong_args("EXPIRE")]
        key = args[0]
        try:
            seconds = int(args[1])
        except ValueError:
            return ["ERR seconds must be an integer"]
        if self.get_value(key) is None:
            return ["0"]
        expire_at = time.time() + seconds
        self.expires.set(key, expire_at)
        # save the exact time so a restart doesn't reset the timer
        self.log(["EXPIREAT", key, str(expire_at)])
        return ["1"]

    # used when replaying EXPIRE from data.db
    def cmd_expireat(self, args):
        if len(args) != 2:
            return [wrong_args("EXPIREAT")]
        key = args[0]
        try:
            expire_at = float(args[1])
        except ValueError:
            return ["ERR time must be a number"]
        if self.data.get(key) is None:
            return ["0"]
        self.expires.set(key, expire_at)
        self.log(["EXPIREAT", key, str(expire_at)])
        return ["1"]

    # -1 means no expiry, -2 means the key doesn't exist
    def cmd_ttl(self, args):
        if len(args) != 1:
            return [wrong_args("TTL")]
        key = args[0]
        if self.get_value(key) is None:
            return ["-2"]
        expire_at = self.expires.get(key)
        if expire_at is None:
            return ["-1"]
        seconds_left = math.ceil(expire_at - time.time())
        return [str(seconds_left)]

    def cmd_range(self, args):
        if len(args) != 2:
            return [wrong_args("RANGE")]
        output = []
        for key in self.data.keys_in_range(args[0], args[1]):
            if self.get_value(key) is not None:
                output.append(key)
        output.append("END")
        return output

    # a missing key starts at 0
    def cmd_incr_decr(self, args, amount, name):
        if len(args) != 1:
            return [wrong_args(name)]
        key = args[0]
        value = self.get_value(key)
        if value is None:
            value = "0"
        try:
            number = int(value)
        except (ValueError, TypeError):
            return ["ERR value is not an integer"]
        number += amount
        self.data.set(key, str(number))
        self.log([name, key])
        return [str(number)]

    def cmd_flushdb(self, args):
        if len(args) != 0:
            return [wrong_args("FLUSHDB")]
        self.data.clear()
        self.expires.clear()
        self.log(["FLUSHDB"])
        return ["OK"]

    # a hash is stored as an Index inside the main index
    def cmd_hset(self, args):
        if len(args) != 3:
            return [wrong_args("HSET")]
        key, field, value = args
        hash_map = self.get_value(key)
        if hash_map is None:
            hash_map = Index()
            self.data.set(key, hash_map)
        elif not isinstance(hash_map, Index):
            return [WRONG_TYPE]

        is_new = not hash_map.contains(field)
        hash_map.set(field, value)
        self.log(["HSET", key, field, value])
        if is_new:
            return ["1"]
        return ["0"]

    def cmd_hget(self, args):
        if len(args) != 2:
            return [wrong_args("HGET")]
        key, field = args
        hash_map = self.get_value(key)
        if hash_map is None:
            return ["nil"]
        if not isinstance(hash_map, Index):
            return [WRONG_TYPE]
        value = hash_map.get(field)
        if value is None:
            return ["nil"]
        return [value]

    def cmd_hgetall(self, args):
        if len(args) != 1:
            return [wrong_args("HGETALL")]
        hash_map = self.get_value(args[0])
        if hash_map is None:
            return ["(empty)"]
        if not isinstance(hash_map, Index):
            return [WRONG_TYPE]
        output = []
        for field, value in hash_map.items():
            output.append(field)
            output.append(value)
        return output

    # a list is stored as a Python list inside the main index
    def cmd_push(self, args, name):
        if len(args) != 2:
            return [wrong_args(name)]
        key, value = args
        items = self.get_value(key)
        if items is None:
            items = []
            self.data.set(key, items)
        elif not isinstance(items, list):
            return [WRONG_TYPE]

        if name == "LPUSH":
            items.insert(0, value)
        else:
            items.append(value)
        self.log([name, key, value])
        return [str(len(items))]

    def cmd_lrange(self, args):
        if len(args) != 3:
            return [wrong_args("LRANGE")]
        key = args[0]
        try:
            start = int(args[1])
            stop = int(args[2])
        except ValueError:
            return ["ERR start and stop must be integers"]

        items = self.get_value(key)
        if items is None:
            return ["(empty)"]
        if not isinstance(items, list):
            return [WRONG_TYPE]

        # negative positions count from the end
        if start < 0:
            start = len(items) + start
        if stop < 0:
            stop = len(items) + stop
        start = max(start, 0)
        stop = min(stop, len(items) - 1)

        if start > stop:
            return ["(empty)"]
        return items[start : stop + 1]

    def cmd_lpop(self, args):
        if len(args) != 1:
            return [wrong_args("LPOP")]
        key = args[0]
        items = self.get_value(key)
        if items is None:
            return ["nil"]
        if not isinstance(items, list):
            return [WRONG_TYPE]

        value = items.pop(0)
        if len(items) == 0:
            self.data.delete(key)
            self.expires.delete(key)
        self.log(["LPOP", key])
        return [value]

    # saves a copy of the data so ABORT can put it back
    def cmd_begin(self, args):
        if len(args) != 0:
            return [wrong_args("BEGIN")]
        if self.in_transaction:
            return ["ERR already in a transaction"]
        self.backup_data = copy.deepcopy(self.data)
        self.backup_expires = copy.deepcopy(self.expires)
        self.pending_lines = []
        self.in_transaction = True
        return ["OK"]

    # writes all the held commands to data.db
    def cmd_commit(self, args):
        if len(args) != 0:
            return [wrong_args("COMMIT")]
        if not self.in_transaction:
            return ["ERR no transaction in progress"]
        if self.pending_lines:
            self.write_to_disk("".join(self.pending_lines))
        self.end_transaction()
        return ["OK"]

    def cmd_abort(self, args):
        if len(args) != 0:
            return [wrong_args("ABORT")]
        if not self.in_transaction:
            return ["ERR no transaction in progress"]
        self.data = self.backup_data
        self.expires = self.backup_expires
        self.end_transaction()
        return ["OK"]

    def end_transaction(self):
        self.in_transaction = False
        self.pending_lines = []
        self.backup_data = None
        self.backup_expires = None


WRONG_TYPE = "ERR WRONGTYPE operation against a key holding the wrong kind of value"


def wrong_args(command):
    return "ERR wrong number of arguments for '" + command + "'"
