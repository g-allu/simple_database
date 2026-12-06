"""The key-value database.

How persistence works:
  - Every command that changes data is appended to the log file (data.db)
    as one line of text, e.g. "SET name alice".
  - Each write is flushed and fsync'ed right away so it survives a crash.
  - When the database starts, it reads data.db from top to bottom and runs
    every line again. That rebuilds the in-memory index. Because later lines
    run after earlier ones, the last write for a key always wins.
"""

import os
import shlex

from index import Index


class Database:
    def __init__(self, path):
        self.path = path
        self.data = Index()  # key -> value
        self.replaying = False  # True while loading data.db at startup

        self.load()
        # open in append mode so new writes go to the end of the log
        self.file = open(self.path, "a", encoding="utf-8")

    # ---------- persistence ----------

    def load(self):
        """Replay data.db to rebuild the data in memory."""
        if not os.path.exists(self.path):
            return
        self.replaying = True
        with open(self.path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    self.execute(line)
        self.replaying = False

    def log(self, parts):
        """Append a write command to data.db and force it to disk."""
        if self.replaying:
            return  # don't write the log again while we are reading it
        # shlex.join adds quotes when needed, so values with spaces are safe
        self.file.write(shlex.join(parts) + "\n")
        self.file.flush()
        os.fsync(self.file.fileno())

    def close(self):
        self.file.close()

    # ---------- command handling ----------

    def execute(self, line):
        """Run one command line. Returns a list of output lines."""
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
        else:
            return ["ERR unknown command '" + parts[0] + "'"]

    def cmd_set(self, args):
        if len(args) != 2:
            return [wrong_args("SET")]
        key, value = args
        self.data.set(key, value)
        self.log(["SET", key, value])
        return ["OK"]

    def cmd_get(self, args):
        if len(args) != 1:
            return [wrong_args("GET")]
        value = self.data.get(args[0])
        if value is None:
            return ["nil"]
        return [value]

    def cmd_del(self, args):
        if len(args) < 1:
            return [wrong_args("DEL")]
        # DEL can take several keys and returns how many were removed
        count = 0
        for key in args:
            if self.data.delete(key):
                count += 1
                self.log(["DEL", key])
        return [str(count)]

    def cmd_exists(self, args):
        if len(args) != 1:
            return [wrong_args("EXISTS")]
        if self.data.contains(args[0]):
            return ["1"]
        return ["0"]

    def cmd_mset(self, args):
        # needs key value pairs, so an even number of arguments
        if len(args) == 0 or len(args) % 2 != 0:
            return [wrong_args("MSET")]
        for i in range(0, len(args), 2):
            self.data.set(args[i], args[i + 1])
        self.log(["MSET"] + args)
        return ["OK"]

    def cmd_mget(self, args):
        if len(args) < 1:
            return [wrong_args("MGET")]
        output = []
        for key in args:
            value = self.data.get(key)
            if value is None:
                output.append("nil")
            else:
                output.append(value)
        return output


def wrong_args(command):
    return "ERR wrong number of arguments for '" + command + "'"
