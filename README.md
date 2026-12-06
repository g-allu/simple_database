# Simple Database

Name: Gnaneswar Allu
Student ID: ga0579
Class: CSCE 4350.401 Fundamentals of Database Systems
Professor Jacob Hochstetler 

A simple persistent key-value store written in Python.

Commands are read from standard input and results are printed to standard output.
Every write is appended to a log file called data.db. When the program starts,
it replays data.db to rebuild the data in memory.

To run it:

python3 main.py

Supported commands:

SET key value
GET key
DEL key
EXISTS key
MSET key1 value1 key2 value2 ...
MGET key1 key2 ...
EXPIRE key seconds
TTL key
RANGE start end
BEGIN
COMMIT
ABORT
HSET hash field value
HGET hash field
HGETALL hash
LPUSH key value
RPUSH key value
LRANGE key start stop
LPOP key
INCR key
DECR key
FLUSHDB
EXIT

Files:

index.py - sorted list of key-value pairs with binary search, used instead of a dict
database.py - runs the commands and writes them to data.db
main.py - reads commands from standard input and prints the results
tests - unit tests

To run the tests:

python3 -m unittest discover -s tests

To run the linter:

pip install ruff
ruff check .
