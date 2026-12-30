import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from bootstrap.dispatch import dispatch
from bootstrap.orders import execute
from db.connection import open_connection


class Shipping(unittest.TestCase):
    def test_dispatch(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "orders.sqlite"
            execute(path, "q", "original")
            with self.assertRaisesRegex(ValueError, "unknown order"):
                dispatch(path, "other")
            dispatch(path, "q")
            with self.assertRaisesRegex(ValueError, "already shipped"):
                dispatch(path, "q")
            with open_connection(path) as conn:
                self.assertEqual(
                    conn.execute("SELECT * FROM shipments").fetchall(), [("q",)]
                )
                self.assertEqual(
                    conn.execute("SELECT * FROM items").fetchall(), [("q", "original")]
                )
