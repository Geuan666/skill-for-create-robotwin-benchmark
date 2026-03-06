#!/usr/bin/env python3
import argparse
import json
import shlex
import re
from pathlib import Path


def snake_case(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    value = re.sub(r"_+", "_", value)
    return value.strip("_")


def infer_task_kind(text: str) -> str:
    lowered = text.lower()
    if any(token in lowered for token in ("open ", "close ", "drawer", "door", "microwave", "laptop", "cabinet")):
        return "articulated"
    if any(token in lowered for token in ("stack", "pile", "put on top")):
        return "stacking"
    if any(token in lowered for token in ("handover", "pass to", "give to")):
        return "handover"
    if any(token in lowered for token in ("place", "put", "move", "pick")):
        return "pick_place"
    return "generic"


def parse_raw(raw: str) -> tuple[str | None, str | None, str | None]:
    text = raw.strip()
    if text.lower().startswith("/robotwin cb"):
        text = text[len("/robotwin cb"):].strip()
    if "||" in text:
        parts = [part.strip() for part in text.split("||")]
        task_name = parts[0] or None
        task_description = parts[1] if len(parts) > 1 and parts[1] else None
        other_demands = " || ".join(parts[2:]).strip() if len(parts) > 2 else None
        return task_name, task_description, other_demands
    if "::" in text:
        parts = [part.strip() for part in text.split("::")]
        task_name = parts[0] or None
        task_description = parts[1] if len(parts) > 1 and parts[1] else None
        other_demands = " :: ".join(parts[2:]).strip() if len(parts) > 2 else None
        return task_name, task_description, other_demands
    tokens = shlex.split(text) if text else []
    if not tokens:
        return None, None, None
    task_name = tokens[0]
    task_description = tokens[1] if len(tokens) > 1 else None
    other_demands = " ".join(tokens[2:]).strip() if len(tokens) > 2 else None
    return task_name, task_description, other_demands


def build_spec(task_name: str, task_description: str, other_demands: str | None) -> dict:
    normalized_name = snake_case(task_name)
    merged_text = "\n".join(part for part in [task_description, other_demands or ""] if part).strip()
    return {
        "task_name": normalized_name,
        "class_name": normalized_name,
        "task_description": task_description.strip(),
        "other_demands": (other_demands or "").strip(),
        "task_kind": infer_task_kind(merged_text),
        "review_policy": {
            "require_render_preview": True,
            "require_vision_review": True,
            "preview_phase": "initial",
        },
        "play_once_policy": {
            "mode": "approximate_only",
            "note": "play_once only needs rough structural intent; downstream code_gen can refine executable behavior later.",
        },
        "environment_policy": {
            "check_python_env": True,
            "check_render_env": True,
        },
        "generation_policy": {
            "direct_generation": True,
            "repo_wide_similarity_search": False,
            "fixed_reference_limit": 3,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-name")
    parser.add_argument("--task-description")
    parser.add_argument("--other-demands", default="")
    parser.add_argument("--raw")
    parser.add_argument("--output")
    args = parser.parse_args()

    task_name = args.task_name
    task_description = args.task_description
    other_demands = args.other_demands

    if args.raw:
        raw_task_name, raw_task_description, raw_other_demands = parse_raw(args.raw)
        task_name = task_name or raw_task_name
        task_description = task_description or raw_task_description
        if raw_other_demands and not other_demands:
            other_demands = raw_other_demands

    if not task_name or not task_description:
        raise SystemExit("task-name and task-description are required after normalization")

    spec = build_spec(task_name, task_description, other_demands)
    text = json.dumps(spec, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        print(text)


if __name__ == "__main__":
    main()
