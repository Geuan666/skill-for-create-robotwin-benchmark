#!/usr/bin/env python3
import argparse
import importlib
import json
from pathlib import Path


REQUIRED_FILES = [
    "envs/_base_task.py",
    "script/collect_data.py",
    "task_config/_embodiment_config.yml",
]

REQUIRED_DIRS = [
    "envs",
    "script",
    "task_config",
    "assets",
]


def try_import(module_name: str) -> dict:
    try:
        importlib.import_module(module_name)
        return {"ok": True}
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def render_smoke() -> dict:
    try:
        import sapien.core as sapien

        engine = sapien.Engine()
        renderer = sapien.SapienRenderer()
        engine.set_renderer(renderer)
        scene = engine.create_scene()
        scene.set_timestep(1 / 240)
        scene.add_ground(0)
        scene.step()
        scene.update_render()
        return {"ok": True}
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def summarize(root: Path, check_render: bool) -> dict:
    file_checks = {path: (root / path).exists() for path in REQUIRED_FILES}
    dir_checks = {path: (root / path).is_dir() for path in REQUIRED_DIRS}

    objects_dir = root / "assets" / "objects"
    embodiments_dir = root / "assets" / "embodiments"
    asset_summary = {
        "objects_dir_exists": objects_dir.is_dir(),
        "embodiments_dir_exists": embodiments_dir.is_dir(),
        "objects_entry_count": len(list(objects_dir.iterdir())) if objects_dir.is_dir() else 0,
        "embodiments_entry_count": len(list(embodiments_dir.iterdir())) if embodiments_dir.is_dir() else 0,
        "download_script_exists": (root / "assets" / "_download.py").exists(),
    }

    python_env = {
        "sapien": try_import("sapien.core"),
        "gymnasium": try_import("gymnasium"),
        "yaml": try_import("yaml"),
        "numpy": try_import("numpy"),
        "toppra": try_import("toppra"),
        "transforms3d": try_import("transforms3d"),
    }

    render_env = {"checked": False, "ok": None}
    if check_render:
        smoke = render_smoke()
        render_env = {"checked": True, **smoke}

    issues = []
    if not all(file_checks.values()):
        issues.append("required project files are missing")
    if not all(dir_checks.values()):
        issues.append("required project directories are missing")
    if not all(item["ok"] for item in python_env.values()):
        issues.append("python environment is missing required RoboTwin packages")
    if check_render and not render_env.get("ok"):
        issues.append("render environment failed to initialize")
    if not asset_summary["objects_dir_exists"] or not asset_summary["embodiments_dir_exists"]:
        issues.append("default assets appear incomplete")

    if not all(file_checks.values()) or not all(dir_checks.values()) or not all(item["ok"] for item in python_env.values()):
        status = "fail"
    elif check_render and not render_env.get("ok"):
        status = "fail"
    elif issues:
        status = "warn"
    else:
        status = "pass"

    questions = []
    if asset_summary["download_script_exists"] and (not asset_summary["objects_dir_exists"] or not asset_summary["embodiments_dir_exists"]):
        questions.append("Default assets seem incomplete. Ask the user whether to download RoboTwin assets before continuing.")
    if check_render and not render_env.get("ok"):
        questions.append("Render readiness failed. Ask the user whether to repair the environment before claiming verification.")

    return {
        "root": str(root.resolve()),
        "status": status,
        "required_files": file_checks,
        "required_dirs": dir_checks,
        "assets": asset_summary,
        "python_env": python_env,
        "render_env": render_env,
        "issues": issues,
        "questions": questions,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--check-render", action="store_true")
    parser.add_argument("--output")
    args = parser.parse_args()

    payload = summarize(Path(args.root).resolve(), args.check_render)
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        print(text)


if __name__ == "__main__":
    main()
