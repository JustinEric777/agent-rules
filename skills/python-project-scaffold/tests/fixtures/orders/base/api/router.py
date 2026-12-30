from pathlib import Path
from urllib.parse import parse_qs
from wsgiref.types import StartResponse, WSGIEnvironment

from bootstrap.orders import execute


def application(environ: WSGIEnvironment, start_response: StartResponse) -> list[bytes]:
    method = environ["REQUEST_METHOD"]
    args = parse_qs(environ["QUERY_STRING"], keep_blank_values=True)
    if environ["PATH_INFO"] != "/orders":
        status, body = "404 Not Found", ""
    elif method not in {"GET", "POST"}:
        status, body = "405 Method Not Allowed", ""
    else:
        label = args.get("label", [""])[0] if method == "POST" else None
        try:
            body = execute(
                Path(environ["orders.path"]), args.get("key", [""])[0], label
            )
            status = "200 OK"
        except ValueError as exc:
            status, body = "400 Bad Request", str(exc)
    start_response(status, [("Content-Type", "text/plain; charset=utf-8")])
    return [body.encode()]
