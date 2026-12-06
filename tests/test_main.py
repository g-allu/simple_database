# Runs main.py as a separate program and pipes commands in, like Gradebot does.

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_FILES = ["main.py", "database.py", "index.py"]


class TestMain(unittest.TestCase):
    def setUp(self):
        # copy the program to a temp folder so data.db is created there
        self.tmp = tempfile.TemporaryDirectory()
        for name in SOURCE_FILES:
            shutil.copy(os.path.join(PROJECT_DIR, name), self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    # runs main.py with the given commands and returns the output lines
    def run_program(self, commands):
        result = subprocess.run(
            [sys.executable, "main.py"],
            input="\n".join(commands) + "\n",
            capture_output=True,
            text=True,
            cwd=self.tmp.name,
            timeout=10,
        )
        return result.stdout.splitlines()

    def test_set_get_exit(self):
        output = self.run_program(["SET a 1", "GET a", "EXIT"])
        self.assertEqual(output, ["OK", "1"])

    def test_data_survives_kill(self):
        # Gradebot kills the program without EXIT, so writes must already be on disk
        program = subprocess.Popen(
            [sys.executable, "main.py"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            cwd=self.tmp.name,
        )
        for command in ["SET a 1", "BEGIN", "SET b 2", "COMMIT"]:
            program.stdin.write(command + "\n")
            program.stdin.flush()
            program.stdout.readline()  # wait for the answer
        program.kill()
        program.wait()
        program.stdin.close()
        program.stdout.close()

        self.assertEqual(self.run_program(["MGET a b"]), ["1", "2"])


if __name__ == "__main__":
    unittest.main()
