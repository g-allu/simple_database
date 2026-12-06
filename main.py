"""Command-line interface for the key-value store.

Reads one command per line from standard input and prints the result to
standard output. Type EXIT (or send end-of-file) to quit.

Example:
    $ python3 main.py
    SET name alice
    OK
    GET name
    alice
"""

import os
import sys

from database import Database

# keep data.db next to this file so it is found no matter where we run from
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.db")


def main():
    db = Database(DB_PATH)

    for line in sys.stdin:
        line = line.strip()
        if line == "":
            continue
        if line.upper() == "EXIT":
            break

        for output in db.execute(line):
            # flush so the tester sees each answer right away
            print(output, flush=True)

    db.close()


if __name__ == "__main__":
    main()
