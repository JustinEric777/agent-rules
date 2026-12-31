"""List available local skills through a fresh Codex app-server without model calls."""

import json
import os
import select
import subprocess
import time
from pathlib import Path


def discover(home, cwd):
    (home / ".codex").mkdir(parents=True, exist_ok=True)
    env = dict(
        PATH=os.environ["PATH"],
        HOME=str(home),
        CODEX_HOME=str(home / ".codex"),
        TMPDIR=os.getenv("TMPDIR", "/tmp"),
        LANG="C.UTF-8",
    )
    proc = subprocess.Popen(
        ["codex", "app-server"],
        cwd=cwd,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        bufsize=0,
    )

    def rpc(id, method, params):
        proc.stdin.write(
            (json.dumps(dict(id=id, method=method, params=params)) + "\n").encode()
        )
        end = time.monotonic() + 20
        while (
            time.monotonic() < end
            and select.select([proc.stdout], [], [], max(0, end - time.monotonic()))[0]
        ):
            line = proc.stdout.readline()
            if not line:
                break
            obj = json.loads(line)
            if obj.get("id") == id:
                if "error" in obj:
                    raise RuntimeError(obj["error"])
                return obj["result"]
        raise RuntimeError(method)

    try:
        rpc(
            1,
            "initialize",
            {"clientInfo": {"name": "local_inspection", "version": "1.0"}},
        )
        proc.stdin.write(b'{"method":"initialized","params":{}}\n')
        result = rpc(2, "skills/list", {"cwds": [str(cwd)], "forceReload": True})[
            "data"
        ][0]
        if result.get("errors"):
            raise AssertionError(result["errors"])
        return [
            (s["name"], s["scope"], str(Path(s["path"]).resolve()))
            for s in result["skills"]
            if s.get("enabled", True) and s["scope"] in ["user", "repo"]
        ]
    finally:
        proc.stdin.close()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.terminate()
            proc.wait(5)
