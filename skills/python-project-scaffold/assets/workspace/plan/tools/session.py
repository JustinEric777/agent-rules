"""Explicit, bounded reads of registered local tasks. No automatic injection."""

import argparse
import os
import re
import stat
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
INDEX_PATH = Path("plan/README.md")
MAX_INDEX_BYTES = 8192
MAX_PAGE = 512 * 1024
NAME = r"[a-z0-9]+(?:-[a-z0-9]+)*"
CHECKPOINT = "## 当前续接检查点"


def read(path, root=ROOT, limit=MAX_PAGE):
    """Walk from the checkout with no symlink following at any step."""
    rel = path.relative_to(root)
    if not rel.parts or ".." in rel.parts:
        raise ValueError(f"越界路径 {rel}")
    fd = os.open(root, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in rel.parts[:-1]:
            nxt = os.open(part, os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = nxt
        file = os.open(rel.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    finally:
        os.close(fd)
    with os.fdopen(file, "rb") as stream:
        if not stat.S_ISREG(os.fstat(file).st_mode):
            raise ValueError(f"需要常规文件 {rel}")
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"{rel} 超过 {limit} 字节")
    return data.decode("utf-8")


def read_index(cwd, root=ROOT):
    try:
        current = cwd.resolve(strict=True)
        if (
            not cwd.is_absolute()
            or not current.is_dir()
            or not current.is_relative_to(root)
        ):
            return ""
        while current != root:
            if os.path.lexists(current / ".git"):
                return ""
            current = current.parent
        return read(root / INDEX_PATH, root, MAX_INDEX_BYTES).strip()
    except (OSError, ValueError, RuntimeError):
        return ""


def markdown(text):
    """Drop fenced examples, including sample task headings and links."""
    fence = ""
    for line in text.splitlines():
        start = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if fence:
            if line.strip().startswith(fence) and not line.strip().strip(fence[0]):
                fence = ""
        elif start:
            fence = start[1]
        else:
            yield line.rstrip()


def links(text):
    for line in markdown(text):
        yield from re.findall(r"\[[^\]]*\]\(([^)\s]+)\)", re.sub(r"`[^`]*`", "", line))


def registry(index, folder):
    items = {}
    for link in links(index):
        path = unquote(link.split("#")[0]).removeprefix("./")
        if path.startswith(folder + "/"):
            match = re.fullmatch(folder + r"/(" + NAME + r")\.md", path)
            if not match:
                raise ValueError(f"非法登记路径 {path}")
            items[match[1]] = path
    return items


def waiting_tasks(index):
    """Classify only explicit waiting headings or first-column labels."""
    waiting = set()
    ready = set()
    section = False
    for line in markdown(index):
        if re.match(r"^#{1,2} ", line):
            section = line.lstrip("# ").strip() == "待外部条件"
        row = line.strip()
        if row.startswith("|"):
            is_waiting = row.split("|")[1].strip() == "待外部条件"
        else:
            is_waiting = section
        for link in links(line):
            path = unquote(link.split("#")[0]).removeprefix("./")
            if path.startswith("active/"):
                (waiting if is_waiting else ready).add(path)
    if waiting & ready:
        raise ValueError("同一任务同时登记为活跃与等待，请先核对索引")
    return waiting


def checkpoint(text):
    lines = list(markdown(text))
    if lines.count(CHECKPOINT) != 1:
        raise ValueError("需要唯一的二级标题“当前续接检查点”")
    start = lines.index(CHECKPOINT) + 1
    stop = next(
        (i for i in range(start, len(lines)) if re.match(r"^#{1,3} ", lines[i])),
        len(lines),
    )
    body = "\n".join(lines[start:stop]).strip()
    if not body or len(body.encode()) > MAX_INDEX_BYTES:
        raise ValueError("检查点为空或超过字节上限")
    return body


def main():
    if len(sys.argv) == 1:
        print("{}")
        return
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["list", "show"])
    p.add_argument("task", nargs="?")
    p.add_argument("--area")
    args = p.parse_args()
    if (args.task and args.area) or (
        args.action == "list" and (args.task or args.area)
    ):
        p.error("使用 list、show [任务名] 或 show --area 能力名")
    index = read_index(Path.cwd())
    if not index:
        p.error("没有可读的本地索引，请核对工作区，从 README、源码和正式文档开工")
    tasks = registry(index, "active")
    if args.action == "list":
        waiting = waiting_tasks(index)
        for name, path in tasks.items():
            print(name + (" [待外部条件]" if path in waiting else ""))
        if not tasks:
            print("暂无活跃任务")
    elif args.task is not None:
        if args.task not in tasks:
            p.error("任务未登记，请先 list")
        path = tasks[args.task]
        print(path, checkpoint(read(ROOT / "plan" / path)), sep="\n")
    elif args.area is not None:
        areas = registry(index, "areas")
        if args.area not in areas:
            p.error("能力未登记")
        area = read(ROOT / "plan" / areas[args.area], limit=MAX_INDEX_BYTES)
        candidates = [
            name
            for name, path in tasks.items()
            if any(link.split("#")[0] == "../" + path for link in links(area))
        ]
        print(area.strip(), "关联任务 " + (", ".join(candidates) or "无"), sep="\n")
    else:
        print(index)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
