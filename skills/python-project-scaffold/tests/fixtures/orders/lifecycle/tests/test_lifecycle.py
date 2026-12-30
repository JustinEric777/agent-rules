import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from bootstrap.dispatch import dispatch, lifecycle
from bootstrap.orders import execute
from db.connection import open_connection
from db.shipments import Shipments
from workflow import dispatch as dispatch_module


class Lifecycle(unittest.TestCase):
    def test_no_unchecked_dispatch(self) -> None:
        self.assertFalse(hasattr(dispatch_module, "ship"))

    def test_atomic_dispatch(self) -> None:
        with TemporaryDirectory() as folder:
            path = Path(folder) / "orders.sqlite"
            execute(path, "q", "original")
            with lifecycle(path) as service:
                self.assertEqual(service.get("q").status, "pending")
            record = Shipments.record

            def fail(repo, key):
                self.assertEqual(
                    repo.db.execute("SELECT * FROM order_states").fetchall(),
                    [("q", "shipped")],
                )
                record(repo, key)
                self.assertTrue(repo.exists(key))
                raise RuntimeError("after both writes")

            with (
                patch.object(Shipments, "record", fail),
                self.assertRaisesRegex(RuntimeError, "after both writes"),
            ):
                dispatch(path, "q")
            with open_connection(path) as conn:
                for name in ("shipments", "order_states"):
                    self.assertEqual(
                        conn.execute(f"SELECT * FROM {name}").fetchall(), []
                    )
            with lifecycle(path) as service:
                self.assertEqual(service.get("q").status, "pending")
                service.cancel("q")
            with self.assertRaisesRegex(ValueError, "already cancelled"):
                dispatch(path, "q")
            with open_connection(path) as conn:
                self.assertEqual(conn.execute("SELECT * FROM shipments").fetchall(), [])
                self.assertEqual(
                    conn.execute("SELECT * FROM order_states").fetchall(),
                    [("q", "cancelled")],
                )
