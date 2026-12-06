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
