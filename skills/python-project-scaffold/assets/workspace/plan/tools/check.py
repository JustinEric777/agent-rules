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


def anchor_id(heading):
    title = heading.partition(" ")[2].lower()
    return re.sub(r"[^\w -]", "", title).replace(" ", "-")


def field(body, key):
    match = re.search(rf"(?m)^- {key}[ \t　：:]+(.+)$", body)
    return match[1].strip() if match else ""


def receipt_candidate(receipt):
    actual = receipt.get("candidate")
    if isinstance(actual, str) and actual.strip():
        return actual.strip()
    if isinstance(actual, dict):
        for key in ("source_digest", "digest", "sha256", "commit", "id"):
            value = actual.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    for key in ("source_digest", "candidate_digest"):
        value = receipt.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def check_receipt(dest, root, receipt, seen, candidate, warnings):
    status = receipt.get("status") if isinstance(receipt, dict) else None
    if not status:
        raise ValueError("缺少收据状态")
    name = str(dest.relative_to(root))
    if status != "passed":
        warnings.append(f"{name} 状态 {status}")
    if "current" not in dest.parts or "reports" not in dest.parts:
        return
    scenario = receipt.get("scenario") or receipt.get("scene")
    if isinstance(scenario, str) and scenario:
        key = str(receipt.get("scope", "")), scenario
        if seen.setdefault(key, dest) != dest:
            warnings.append(f"{name} 重复当前场景 {scenario}")
    actual = receipt_candidate(receipt)
    if candidate and not actual:
        warnings.append(f"{name} 缺少候选，需复核")
    elif candidate and actual != candidate:
        raise ValueError("当前收据候选不匹配")
    if status == "reused" and not receipt.get("evidence"):
        warnings.append(f"{name} 缺少原始实测依据")
    if status == "passed" and receipt.get("collected") == 0:
        raise ValueError("空收集不能计为通过")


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
    waiting = ws.waiting_tasks(index)
    seen = {}
    checkpoints = {}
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
                    checkpoints[path] = current
                    if len(text.splitlines()) > 500:
                        warnings.append(f"{name} 超过 500 行，评估拆分独立交付")
                    if name in waiting and not field(current, "解除条件"):
                        warnings.append(f"{name} 请核对解除条件")
                    if field(current, "状态") == "待外部条件" and name not in waiting:
                        raise ValueError("等待状态与索引不一致")
                    if name in waiting and field(current, "状态") == "进行中":
                        raise ValueError("活跃状态与索引不一致")
                    for ref in re.findall(r"/tmp/[\w./-]+", current):
                        if ".." in Path(ref).parts or not Path(ref).exists():
                            warnings.append(f"{name} 临时证据路径失效 {ref}")
                    if re.search(
                        r"(?im)^[- *]*(?:状态|status)[* 　：:]+"
                        r"(?:已关闭|已结项|closed)",
                        current,
                    ):
                        raise ValueError("已关闭仍在活跃列表")
            except (ValueError, OSError) as e:
                errors.append(f"{name} {e}")
    for path, text in pages.items():
        checkpoint = checkpoints.get(path, "")
        references = set(ws.links(checkpoint))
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
                        anchor_id(line)
                        for line in ws.markdown(ws.read(dest, root))
                        if re.match("^#{1,6} ", line)
                    }
                    if anchor not in headings:
                        raise ValueError("锚点不存在")
                if dest.name == "result.json":
                    receipt = json.loads(ws.read(dest, root, 65536))
                    candidate = ""
                    if link in references:
                        candidate = field(checkpoint, "候选摘要")
                    check_receipt(dest, root, receipt, seen, candidate, warnings)
            except (ValueError, OSError, RuntimeError) as e:
                errors.append(f"{path.name} {link} {e}")
    for path, original in pages.items():
        if ws.read(path, root) != original:
            errors.append(f"{path.name} 并行修改，请重新读取")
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
