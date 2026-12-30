import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class Orders(unittest.TestCase):
    def test_register(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "orders.sqlite"
            cmd = [sys.executable, "-m", "cli.command", str(path), "key"]
            out = subprocess.check_output([*cmd, " O'Neil "], text=True)
            self.assertEqual(out, "O'Neil\n")
            conflict = subprocess.run([*cmd, "new"], capture_output=True, text=True)
            self.assertEqual(conflict.returncode, 2)
            self.assertIn("duplicate order", conflict.stderr)
            self.assertEqual(subprocess.check_output(cmd, text=True), out)
