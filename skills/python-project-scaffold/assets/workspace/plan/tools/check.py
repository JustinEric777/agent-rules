"""Check current workspace navigation without executing project code."""

import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import session as ws  # noqa: E402


def check(root):
    plan = root / "plan"
    errors = []
    warnings = []
    index = ws.read(root / ws.INDEX_PATH, root, ws.MAX_INDEX_BYTES)
    if not index.strip():
        raise ValueError("索引为空")
    if len(index.encode()) >= 6144:
        warnings.append("索引达到 6144 字节，请移出长证据")
    manifest = json.loads(ws.read(plan / "workspace.json", root, 65536))
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        raise ValueError("工作区清单格式不受支持")
    version = manifest.get("workspace_version")
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        errors.append("workspace_version 格式错误")
    tasks = ws.registry(index, "active")
    ws.waiting_tasks(index)
    areas = ws.registry(index, "areas")
    pages = {root / ws.INDEX_PATH: index}
    for folder, items in [("active", tasks), ("areas", areas)]:
        base = plan / folder
        if base.is_symlink():
            raise ValueError(f"目录为链接 {folder}")
        if base.is_dir():
            for path in base.glob("*.md"):
                if path.stem not in items:
                    errors.append(f"未登记 {path.name}")
        for name in items.values():
            path = plan / name
            try:
                text = ws.read(path, root)
                pages[path] = text
                if folder == "active":
                    current = ws.checkpoint(text)
                    if re.search(
                        r"(?im)^[- *]*(?:状态|status)[* ：:]+(?:已关闭|已结项|closed)",
                        current,
                    ):
                        raise ValueError("已关闭仍在活跃列表")
            except (ValueError, OSError) as e:
                errors.append(f"{name} {e}")
    for path, text in pages.items():
        for link in ws.links(text):
            if link.startswith(("http://", "https://", "mailto:")):
                continue
            name, _, anchor = unquote(link).partition("#")
            try:
                if Path(name).is_absolute():
                    raise ValueError("绝对路径")
                dest = Path(os.path.abspath(path.parent / name)) if name else path
                if not dest.is_relative_to(root) or dest.resolve() != dest:
                    raise ValueError("越界或链接")
                if not dest.exists():
                    raise ValueError("文件不存在")
                if (
                    dest.suffix == ".md"
                    and dest.parent == plan / "active"
                    and dest.stem not in tasks
                ):
                    raise ValueError("任务未登记")
                if anchor and dest.suffix == ".md":
                    headings = {
                        re.sub(r"[^\w -]", "", line.partition(" ")[2].lower()).replace(
                            " ", "-"
                        )
                        for line in ws.markdown(ws.read(dest, root))
                        if re.match("^#{1,6} ", line)
                    }
                    if anchor not in headings:
                        raise ValueError("锚点不存在")
                if dest.name == "result.json":
                    receipt = json.loads(ws.read(dest, root, 65536))
                    if not isinstance(receipt, dict) or not receipt.get("status"):
                        raise ValueError("缺少收据状态")
                    if receipt["status"] != "passed":
                        warnings.append(f"{link} 状态 {receipt['status']}")
            except (ValueError, OSError, RuntimeError) as e:
                errors.append(f"{path.name} {link} {e}")
    return dict(
        version=version,
        tasks=list(tasks),
        areas=list(areas),
        warnings=sorted(set(warnings)),
        errors=errors,
    )


if __name__ == "__main__":
    try:
        result = check(ws.ROOT)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        sys.exit(int(bool(result["errors"])))
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
