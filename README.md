# Simple Database

Name: Gnaneswar Allu
Student ID: ga0579
Class: CSCE 4350.401 Fundamentals of Database Systems
Professor Jacob Hochstetler 

A simple persistent key-value store written in Python for CSCE 4350.

Commands are read from standard input and results are printed to standard output.
Every write is appended to a log file called `data.db`. When the program starts,
it replays `data.db` to rebuild the data in memory.

Based on the [Build Your Own Database](https://build-your-own.org/database/) project.

## Running

Requires Python 3.10 or newer. No packages need to be installed.

```bash
python3 main.py
```

Type one command per line. Type `EXIT` to quit. You can also pipe commands in:

```bash
printf 'SET name alice\nGET name\nEXIT\n' | python3 main.py
```

## Commands

| Command | What it does | Output |
|---|---|---|
| `SET key value` | Store a value | `OK` |
| `GET key` | Get a value | the value, or an empty line |
| `DEL key` | Delete a key | `1` if deleted, `0` if not found |
| `EXISTS key` | Check if a key exists | `1` or `0` |
| `MSET k1 v1 k2 v2 ...` | Set several keys | `OK` |
| `MGET k1 k2 ...` | Get several keys | one line per key |
| `EXPIRE key seconds` | Set a time-to-live | `1`, or `0` if no key |
| `TTL key` | Seconds left | seconds, `-1` if no expiry, `-2` if no key |
| `RANGE start end` | Keys from start to end, sorted (`""` = no limit) | keys, then `END` |
| `BEGIN` / `COMMIT` / `ABORT` | Start, save, or cancel a transaction | `OK` |
| `HSET hash field value` | Set a field in a hash | `1` if new, `0` if updated |
| `HGET hash field` | Get a field from a hash | the value, or `nil` |
| `HGETALL hash` | Get all fields of a hash | field and value on alternating lines |
| `LPUSH key value` / `RPUSH key value` | Add to the front / back of a list | new length |
| `LRANGE key start stop` | Items of a list (`-1` = last item) | one item per line |
| `LPOP key` | Remove the first item of a list | the item, or `nil` |
| `INCR key` / `DECR key` | Add / subtract 1 | the new number |
| `FLUSHDB` | Delete everything | `OK` |
| `EXIT` | Quit | |

Errors are printed as one line starting with `ERR`.

## How it works

- `index.py` – the in-memory index. It is a list of `[key, value]` pairs kept
  sorted by key, searched with binary search (no built-in `dict`). Sorted order
  makes `RANGE` easy. Hashes use the same class.
- `database.py` – runs the commands. Every write is appended to `data.db` and
  flushed with `fsync` before the answer is printed, so data survives a crash.
  On startup the log is replayed line by line, so the last write wins.
  - `EXPIRE` is saved as `EXPIREAT key <unix time>` so restarts don't reset the timer.
    Expired keys are removed when they are next used (lazy expiration).
  - Inside a transaction, log lines are held in memory. `COMMIT` writes them all
    to `data.db`; `ABORT` restores a copy of the data saved at `BEGIN`.
- `main.py` – reads commands from standard input and prints the results.

## Testing and linting

```bash
python3 -m unittest discover -s tests -v
```

```bash
pip install ruff
ruff check .
ruff format --check .
```

GitHub Actions runs both on every push (`.github/workflows/ci.yml`).
