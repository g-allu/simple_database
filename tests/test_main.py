"""Black-box tests: run main.py as a separate program and pipe commands in.

This is similar to how Gradebot tests the project.
"""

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
        # copy the program into a temp folder so data.db is created there,
        # not in the real project folder
        self.tmp = tempfile.TemporaryDirectory()
        for name in SOURCE_FILES:
            shutil.copy(os.path.join(PROJECT_DIR, name), self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_program(self, commands):
        """Run main.py with the given input lines. Returns the output lines."""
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

    def test_data_persists_between_runs(self):
        self.run_program(["SET a hello", "EXIT"])
        output = self.run_program(["GET a"])
        self.assertEqual(output, ["hello"])

    def test_commands_after_exit_are_ignored(self):
        output = self.run_program(["SET a 1", "EXIT", "SET a 2"])
        self.assertEqual(output, ["OK"])
        self.assertEqual(self.run_program(["GET a"]), ["1"])


if __name__ == "__main__":
    unittest.main()
