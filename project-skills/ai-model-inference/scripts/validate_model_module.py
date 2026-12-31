#!/usr/bin/env python3
"""可复用 ai/model 模型推理模块的静态验证脚本。

脚本只读取源码并做 AST/文本检查，不导入目标项目，不加载模型权重。
"""

from __future__ import annotations

import argparse
import ast
from dataclasses import dataclass
from pathlib import Path
import sys


@dataclass
class Finding:
    level: str
    message: str


RUNTIME_LIBS = {"onnxruntime", "rknn", "rknnlite", "openvino", "tensorrt"}
BACKEND_DIRS = {"onnx", "rk3588", "rknn", "openvino", "tensorrt"}


def main() -> int:
    parser = argparse.ArgumentParser(description="验证可复用 ai/model 模型推理模块。")
    parser.add_argument("--project-root", default=".", help="要验证的项目根目录。")
    parser.add_argument("--model-dir", default="ai/model", help="相对项目根目录的模型模块目录。")
    parser.add_argument(
        "--forbid-imports",
        default="",
        help="逗号分隔的运行态禁用包前缀（如 torch,torchvision,open_clip）。",
    )
    args = parser.parse_args()

    root = Path(args.project_root).resolve()
    model_dir = root / args.model_dir
    forbidden = [x.strip() for x in args.forbid_imports.split(",") if x.strip()]
    findings: list[Finding] = []

    base_file = model_dir / "base.py" if (model_dir / "base.py").exists() else model_dir / "base_inference.py"
    _check_required_files(model_dir, base_file, findings)
    _check_base_contract(base_file, findings)
    _check_factory_contract(model_dir / "factory.py", findings)
    _check_loader_contract(model_dir / "loader.py", findings)
    _check_model_wrappers(model_dir, findings)
    _check_backend_isolation(model_dir, forbidden, findings)

    for finding in findings:
        print(f"{finding.level}: {finding.message}")

    errors = [finding for finding in findings if finding.level == "ERROR"]
    if errors:
        print(f"失败: {len(errors)} 个错误，{len(findings) - len(errors)} 个警告/信息")
        return 1
    print(f"通过: 无阻塞错误，共 {len(findings)} 条发现")
    return 0


def _check_required_files(model_dir: Path, base_file: Path, findings: list[Finding]) -> None:
    required = [
        base_file,
        model_dir / "registry.py",
        model_dir / "factory.py",
        model_dir / "loader.py",
    ]
    for path in required:
        if not path.exists():
            findings.append(Finding("ERROR", f"缺少 ai/model 核心文件: {path}"))


def _check_base_contract(path: Path, findings: list[Finding]) -> None:
    tree = _parse(path, findings)
    if tree is None:
        return

    base_cls = _find_class(tree, "BaseInference")
    if base_cls is None:
        findings.append(Finding("ERROR", "base_inference.py 未定义 BaseInference"))
        return

    methods = _class_methods(base_cls)
    for method_name in ["load_model", "unload_model", "preprocess", "predict", "postprocess", "run"]:
        if method_name not in methods:
            findings.append(Finding("ERROR", f"BaseInference 缺少方法: {method_name}"))

    for method_name in ["preprocess", "predict", "postprocess"]:
        method = methods.get(method_name)
        if method is not None and not _has_decorator(method, "abstractmethod"):
            findings.append(Finding("WARN", f"BaseInference.{method_name} 建议声明为 abstractmethod"))

    if _find_class(tree, "InferenceResult") is None:
        findings.append(Finding("WARN", "base_inference.py 未定义 InferenceResult"))


def _check_factory_contract(path: Path, findings: list[Finding]) -> None:
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    if "importlib.import_module" not in text:
        findings.append(Finding("WARN", "factory.py 未明显使用 importlib.import_module 做动态导入"))
    if "issubclass" not in text or "BaseInference" not in text:
        findings.append(Finding("ERROR", "factory.py 应校验动态导入类是 BaseInference 子类"))
    if "load_model(" in text:
        findings.append(Finding("WARN", "factory.py 出现 load_model 调用；工厂层通常不负责加载权重"))


def _check_loader_contract(path: Path, findings: list[Finding]) -> None:
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    if "load_model(" not in text:
        findings.append(Finding("WARN", "loader.py 未明显调用 load_model()"))
    if "unload_model(" not in text:
        findings.append(Finding("ERROR", "loader.py 应在淘汰或清理时调用 unload_model()"))
    if "OrderedDict" not in text and "last_used" not in text:
        findings.append(Finding("WARN", "loader.py 未明显体现 LRU 或最近使用时间"))
    if "threading" not in text and "Lock" not in text:
        findings.append(Finding("WARN", "loader.py 未明显保护并发缓存访问"))


def _check_model_wrappers(model_dir: Path, findings: list[Finding]) -> None:
    if not model_dir.exists():
        return

    wrapper_count = 0
    for path in sorted(model_dir.rglob("*.py")):
        if _should_skip_model_file(model_dir, path):
            continue
        tree = _parse(path, findings)
        if tree is None:
            continue

        text = path.read_text(encoding="utf-8")
        for cls in _base_inference_subclasses(tree):
            wrapper_count += 1
            _check_wrapper_class(path, cls, text, findings)

    if wrapper_count == 0:
        findings.append(Finding("WARN", f"未发现 BaseInference 子类: {model_dir}"))


def _check_wrapper_class(
    path: Path,
    cls: ast.ClassDef,
    text: str,
    findings: list[Finding],
) -> None:
    methods = _class_methods(cls)
    for method_name in ["preprocess", "predict", "postprocess"]:
        if method_name not in methods:
            findings.append(Finding("ERROR", f"{path}:{cls.name} 缺少 {method_name}()"))

    load_model = methods.get("load_model")
    if load_model is None:
        findings.append(Finding("WARN", f"{path}:{cls.name} 未实现 load_model()"))
    elif not _assigns_loaded(load_model, True):
        findings.append(Finding("WARN", f"{path}:{cls.name}.load_model() 未明显设置 _loaded = True"))

    unload_model = methods.get("unload_model")
    if unload_model is None:
        findings.append(Finding("WARN", f"{path}:{cls.name} 未实现 unload_model()"))
    elif not _assigns_loaded(unload_model, False):
        findings.append(Finding("WARN", f"{path}:{cls.name}.unload_model() 未明显设置 _loaded = False"))

    if "from_pretrained(" in text and "local_files_only=True" not in text:
        findings.append(Finding("WARN", f"{path}:{cls.name} 使用 from_pretrained 但未看到 local_files_only=True"))

    network_markers = ["requests.", "urllib.", "http://", "https://"]
    if any(marker in text for marker in network_markers):
        findings.append(Finding("WARN", f"{path}:{cls.name} 出现联网相关标记，请确认不会在推理路径隐式下载权重"))


def _iter_imports(tree: ast.Module) -> list[str]:
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def _check_backend_isolation(
    model_dir: Path, forbidden: list[str], findings: list[Finding]
) -> None:
    if not model_dir.exists():
        return
    present_backends = {
        p.name for p in model_dir.iterdir() if p.is_dir() and p.name in BACKEND_DIRS
    }
    for path in sorted(model_dir.rglob("*.py")):
        rel = path.relative_to(model_dir)
        if "__pycache__" in rel.parts or "third_part" in rel.parts:
            continue
        tree = _parse(path, findings)
        if tree is None:
            continue
        imported = _iter_imports(tree)
        top_part = rel.parts[0] if len(rel.parts) > 1 else ""
        if top_part == "shared":
            for mod in imported:
                head = mod.split(".")[0]
                if head in RUNTIME_LIBS:
                    findings.append(
                        Finding("ERROR", f"{path}: shared 预处理禁止导入推理运行时 {head}")
                    )
        if top_part in present_backends:
            other_backends = present_backends - {top_part}
            for mod in imported:
                parts = mod.split(".")
                for other in other_backends:
                    if other in parts:
                        findings.append(
                            Finding(
                                "ERROR",
                                f"{path}: 后端 {top_part} 禁止交叉导入后端 {other} ({mod})",
                            )
                        )
        for mod in imported:
            for limit in forbidden:
                if mod == limit or mod.startswith(limit + "."):
                    findings.append(
                        Finding("ERROR", f"{path}: 运行态推理目录禁止导入 {limit} ({mod})")
                    )


def _should_skip_model_file(model_dir: Path, path: Path) -> bool:
    relative = path.relative_to(model_dir)
    if relative.name in {"__init__.py", "base.py", "base_inference.py", "registry.py", "factory.py", "loader.py", "runtime.py"}:
        return True
    if "__pycache__" in relative.parts:
        return True
    if "third_part" in relative.parts:
        return True
    return False


def _parse(path: Path, findings: list[Finding]) -> ast.Module | None:
    if not path.exists():
        return None
    try:
        return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except SyntaxError as exc:
        findings.append(Finding("ERROR", f"Python 语法错误: {path}: {exc}"))
        return None


def _find_class(tree: ast.Module, name: str) -> ast.ClassDef | None:
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == name:
            return node
    return None


def _base_inference_subclasses(tree: ast.Module) -> list[ast.ClassDef]:
    result: list[ast.ClassDef] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and any(_base_name(base) == "BaseInference" for base in node.bases):
            result.append(node)
    return result


def _base_name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Subscript):
        return _base_name(node.value)
    return ""


def _class_methods(cls: ast.ClassDef) -> dict[str, ast.FunctionDef | ast.AsyncFunctionDef]:
    methods: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {}
    for node in cls.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            methods[node.name] = node
    return methods


def _has_decorator(node: ast.FunctionDef | ast.AsyncFunctionDef, name: str) -> bool:
    return any(_decorator_name(decorator) == name for decorator in node.decorator_list)


def _decorator_name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Call):
        return _decorator_name(node.func)
    return ""


def _assigns_loaded(node: ast.FunctionDef | ast.AsyncFunctionDef, value: bool) -> bool:
    for child in ast.walk(node):
        if isinstance(child, ast.Assign):
            for target in child.targets:
                if _is_loaded_target(target) and _is_bool(child.value, value):
                    return True
        if isinstance(child, ast.AnnAssign) and _is_loaded_target(child.target) and _is_bool(child.value, value):
            return True
    return False


def _is_loaded_target(node: ast.expr) -> bool:
    return (
        isinstance(node, ast.Attribute)
        and node.attr == "_loaded"
        and isinstance(node.value, ast.Name)
        and node.value.id == "self"
    )


def _is_bool(node: ast.expr | None, value: bool) -> bool:
    return isinstance(node, ast.Constant) and node.value is value


if __name__ == "__main__":
    sys.exit(main())
