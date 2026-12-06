# Reads commands from standard input and prints the results.

import os
import sys

from database import Database

# data.db is kept in the same folder as this file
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
            # flush so each answer shows up right away
            print(output, flush=True)

    db.close()


if __name__ == "__main__":
    main()
