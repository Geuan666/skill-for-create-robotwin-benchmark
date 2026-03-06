#!/usr/bin/env python3
import argparse
import ast
import json
from pathlib import Path


def name_of(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def has_base_task_import(tree: ast.Module) -> bool:
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module in {"._base_task", "_base_task"}:
            if any(alias.name == "Base_Task" for alias in node.names):
                return True
    return False


def find_class(tree: ast.Module, class_name: str) -> ast.ClassDef | None:
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            return node
    return None


def inherits_base_task(class_node: ast.ClassDef) -> bool:
    return any(name_of(base) == "Base_Task" for base in class_node.bases)


def method_map(class_node: ast.ClassDef) -> dict[str, ast.FunctionDef]:
    result = {}
    for node in class_node.body:
        if isinstance(node, ast.FunctionDef):
            result[node.name] = node
    return result


def setup_calls_init(method: ast.FunctionDef) -> bool:
    for node in ast.walk(method):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "_init_task_env_":
            return True
    return False


def method_is_stub(method: ast.FunctionDef) -> bool:
    if len(method.body) == 1 and isinstance(method.body[0], ast.Pass):
        return True
    if len(method.body) == 1 and isinstance(method.body[0], ast.Return):
        value = method.body[0].value
        if value is None:
            return True
        if isinstance(value, ast.Constant) and value.value in {None, False}:
            return True
    return False


def validate(path: Path, task_name: str) -> dict:
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
    except Exception as exc:
        return {
            "path": str(path),
            "task_name": task_name,
            "status": "fail",
            "errors": [f"{type(exc).__name__}: {exc}"],
            "warnings": [],
            "play_once_requirement": "play_once may remain approximate for this skill.",
        }

    errors = []
    warnings = []
    if not has_base_task_import(tree):
        errors.append("Base_Task import is missing")

    class_node = find_class(tree, task_name)
    if class_node is None:
        errors.append("expected task class is missing")
        return {
            "path": str(path),
            "task_name": task_name,
            "status": "fail",
            "errors": errors,
            "warnings": warnings,
            "play_once_requirement": "play_once may remain approximate for this skill.",
        }

    if not inherits_base_task(class_node):
        errors.append("task class does not inherit Base_Task")

    methods = method_map(class_node)
    required_methods = ["setup_demo", "load_actors", "play_once", "check_success"]
    missing_methods = [name for name in required_methods if name not in methods]
    if missing_methods:
        errors.append("missing methods: " + ", ".join(missing_methods))

    if "setup_demo" in methods and not setup_calls_init(methods["setup_demo"]):
        errors.append("setup_demo does not call _init_task_env_")

    if "play_once" in methods and method_is_stub(methods["play_once"]):
        warnings.append("play_once looks stubby, which is allowed here but may need downstream refinement")
    if "check_success" in methods and method_is_stub(methods["check_success"]):
        warnings.append("check_success looks stubby and should be reviewed")

    status = "fail" if errors else "warn" if warnings else "pass"
    return {
        "path": str(path),
        "task_name": task_name,
        "status": status,
        "errors": errors,
        "warnings": warnings,
        "play_once_requirement": "play_once may remain approximate for this skill.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-file")
    parser.add_argument("--root")
    parser.add_argument("--task-name", required=True)
    parser.add_argument("--output")
    args = parser.parse_args()

    if args.task_file:
        task_file = Path(args.task_file).resolve()
    elif args.root:
        task_file = Path(args.root).resolve() / "envs" / f"{args.task_name}.py"
    else:
        raise SystemExit("either --task-file or --root is required")

    payload = validate(task_file, args.task_name)
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        print(text)


if __name__ == "__main__":
    main()
