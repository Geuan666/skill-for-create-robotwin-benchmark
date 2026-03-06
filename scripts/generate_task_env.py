#!/usr/bin/env python3
import argparse
import json
import textwrap
import re
from pathlib import Path


def snake_case(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    value = re.sub(r"_+", "_", value)
    return value.strip("_")


def normalize_block(block: str | None, fallback: str) -> str:
    text = textwrap.dedent((block or "").strip("\n"))
    return text if text.strip() else fallback


def indent_block(block: str) -> str:
    return textwrap.indent(block.rstrip(), " " * 8)


def build_file(spec: dict) -> str:
    task_name = snake_case(spec["task_name"])
    extra_imports = spec.get("extra_imports") or []
    imports = ["from ._base_task import Base_Task", "from .utils import *"]
    imports.extend(extra_imports)

    setup_demo_code = normalize_block(spec.get("setup_demo_code"), "super()._init_task_env_(**kwags)")
    load_actors_code = normalize_block(spec.get("load_actors_code"), "pass")
    play_once_code = normalize_block(
        spec.get("play_once_code"),
        'self.info["info"] = {}\nreturn self.info',
    )
    check_success_code = normalize_block(spec.get("check_success_code"), "return False")

    sections = [
        "\n".join(imports),
        "",
        "",
        f"class {task_name}(Base_Task):",
        "",
        "    def setup_demo(self, **kwags):",
        indent_block(setup_demo_code),
        "",
        "    def load_actors(self):",
        indent_block(load_actors_code),
        "",
        "    def play_once(self):",
        indent_block(play_once_code),
        "",
        "    def check_success(self):",
        indent_block(check_success_code),
        "",
    ]
    return "\n".join(sections)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", required=True)
    parser.add_argument("--root")
    parser.add_argument("--output")
    parser.add_argument("--print-only", action="store_true")
    args = parser.parse_args()

    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    task_name = snake_case(spec["task_name"])
    if not task_name:
        raise SystemExit("task_name must normalize to a non-empty snake_case name")

    if args.output:
        output_path = Path(args.output)
    elif args.root:
        output_path = Path(args.root).resolve() / "envs" / f"{task_name}.py"
    else:
        raise SystemExit("either --root or --output is required")

    content = build_file(spec)
    if args.print_only:
        print(content)
        return

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    print(
        json.dumps(
            {
                "task_name": task_name,
                "output_path": str(output_path.resolve()),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
