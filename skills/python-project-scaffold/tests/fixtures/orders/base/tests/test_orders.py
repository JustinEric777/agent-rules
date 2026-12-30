import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from api.router import application
from bootstrap.orders import execute
from db.orders import Orders


class Registration(unittest.TestCase):
    def test_http(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "orders.sqlite"

            def call(method, query, status):
                seen = []
                env = dict(
                    PATH_INFO="/orders", REQUEST_METHOD=method, QUERY_STRING=query
                )
                env["orders.path"] = path
                result = application(env, lambda s, h: seen.append(s))
                self.assertEqual(seen, [status])
                return result[0]

            self.assertEqual(call("POST", "key=a&label=first", "200 OK"), b"first")
            self.assertEqual(
                call("POST", "key=a&label=second", "400 Bad Request"),
                b"duplicate order",
            )
            self.assertEqual(
                call("POST", "key=b&label=+", "400 Bad Request"), b"invalid order"
            )
            self.assertEqual(call("GET", "key=a", "200 OK"), b"first")
            self.assertEqual(execute(path, "a", None), "first")

    def test_rollback(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "orders.sqlite"
            execute(path, "existing", "keep")
            insert = Orders.insert

            def fail(repo, order):
                insert(repo, order)
                self.assertEqual(repo.load(order.key), order)
                raise RuntimeError("after write")

            with (
                patch.object(Orders, "insert", fail),
                self.assertRaisesRegex(RuntimeError, "after write"),
            ):
                execute(path, "new", "temporary")
            with self.assertRaisesRegex(ValueError, "unknown order"):
                execute(path, "new", None)
            self.assertEqual(execute(path, "existing", None), "keep")
