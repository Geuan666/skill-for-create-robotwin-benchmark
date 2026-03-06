#!/usr/bin/env python3
import argparse
import glob
import importlib
import json
import sys
import traceback
from pathlib import Path

import yaml


def load_yaml(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(str(path))
    data = yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.FullLoader)
    return data or {}


def ensure_render_env() -> dict:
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


def resolve_config_path(root: Path, config_name: str | None) -> Path:
    if not config_name:
        return root / "task_config" / "_config_template.yml"
    candidate = Path(config_name)
    if candidate.is_absolute() and candidate.exists():
        return candidate
    if candidate.exists():
        return candidate.resolve()
    if not config_name.endswith(".yml"):
        config_name = f"{config_name}.yml"
    return root / "task_config" / config_name


def get_embodiment_config(robot_dir: str) -> dict:
    return load_yaml(Path(robot_dir) / "config.yml")


def build_args(root: Path, task_name: str, config_name: str | None, output_dir: Path) -> dict:
    args = load_yaml(resolve_config_path(root, config_name))
    randomization = args.get("domain_randomization", args.get("augmentation", {})) or {}
    args["domain_randomization"] = {
        "random_background": bool(randomization.get("random_background", False)),
        "cluttered_table": bool(randomization.get("cluttered_table", randomization.get("messy_table", False))),
        "clean_background_rate": float(randomization.get("clean_background_rate", 0.0)),
        "random_head_camera_dis": float(randomization.get("random_head_camera_dis", 0.0)),
        "random_table_height": float(randomization.get("random_table_height", 0.0)),
        "random_light": bool(randomization.get("random_light", False)),
        "crazy_random_light_rate": float(randomization.get("crazy_random_light_rate", 0.0)),
        "random_embodiment": bool(randomization.get("random_embodiment", False)),
    }

    embodiment_type = args.get("embodiment", ["aloha-agilex"])
    if isinstance(embodiment_type, str):
        embodiment_type = [embodiment_type]

    embodiment_map = load_yaml(root / "task_config" / "_embodiment_config.yml")

    def resolve_robot_file(name: str) -> str:
        raw = embodiment_map[name]["file_path"]
        raw_path = Path(raw)
        if raw_path.is_absolute():
            return str(raw_path)
        return str((root / raw).resolve())

    if len(embodiment_type) == 1:
        args["left_robot_file"] = resolve_robot_file(embodiment_type[0])
        args["right_robot_file"] = resolve_robot_file(embodiment_type[0])
        args["dual_arm_embodied"] = True
    elif len(embodiment_type) == 3:
        args["left_robot_file"] = resolve_robot_file(embodiment_type[0])
        args["right_robot_file"] = resolve_robot_file(embodiment_type[1])
        args["embodiment_dis"] = embodiment_type[2]
        args["dual_arm_embodied"] = False
    else:
        raise ValueError("embodiment should contain 1 or 3 items")

    args["left_embodiment_config"] = get_embodiment_config(args["left_robot_file"])
    args["right_embodiment_config"] = get_embodiment_config(args["right_robot_file"])
    args["embodiment_name"] = embodiment_type[0] if len(embodiment_type) == 1 else f"{embodiment_type[0]}+{embodiment_type[1]}"
    args["task_name"] = task_name
    args["save_path"] = str((output_dir / "_runtime").resolve())
    args["save_data"] = False
    args["render_freq"] = 0
    args["need_plan"] = False
    args["eval_mode"] = False
    args["eval_video_log"] = False
    args["collect_data"] = False
    return args


def load_task_class(root: Path, task_name: str):
    root_str = str(root.resolve())
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    importlib.invalidate_caches()
    module = importlib.import_module(f"envs.{task_name}")
    importlib.reload(module)
    return getattr(module, task_name)


def run_seed(root: Path, task_name: str, config_name: str | None, output_dir: Path, seed: int, phase: str) -> dict:
    TaskClass = load_task_class(root, task_name)
    task = TaskClass()
    args = build_args(root, task_name, config_name, output_dir)
    seed_dir_name = f"seed_{seed:03d}"
    try:
        task.setup_demo(now_ep_num=0, seed=seed, **args)
        play_once_error = None
        if phase == "after_play_once":
            try:
                task.play_once()
            except Exception as exc:
                play_once_error = f"{type(exc).__name__}: {exc}"
        task.save_camera_images(
            task_name=task_name,
            step_name=f"step0_{phase}",
            generate_num_id=seed_dir_name,
            save_dir=str(output_dir),
        )
        pattern = output_dir / task_name / seed_dir_name / "*.png"
        image_paths = sorted(glob.glob(str(pattern)))
        return {
            "seed": seed,
            "status": "pass" if image_paths else "warn",
            "phase": phase,
            "image_paths": image_paths,
            "play_once_error": play_once_error,
        }
    finally:
        try:
            task.close_env(clear_cache=False)
        except Exception:
            pass


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--task-name", required=True)
    parser.add_argument("--config")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--phase", choices=["initial", "after_play_once"], default="initial")
    parser.add_argument("--seeds", nargs="+", type=int, default=[0])
    parser.add_argument("--output")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    render_env = ensure_render_env()
    if not render_env["ok"]:
        payload = {
            "root": str(root),
            "task_name": args.task_name,
            "status": "fail",
            "render_env": render_env,
            "results": [],
        }
    else:
        results = []
        status = "pass"
        for seed in args.seeds:
            try:
                results.append(run_seed(root, args.task_name, args.config, output_dir, seed, args.phase))
            except Exception as exc:
                results.append(
                    {
                        "seed": seed,
                        "status": "fail",
                        "phase": args.phase,
                        "image_paths": [],
                        "error": f"{type(exc).__name__}: {exc}",
                        "traceback": traceback.format_exc(),
                    }
                )
        if any(item["status"] == "fail" for item in results):
            status = "fail"
        elif any(item["status"] == "warn" for item in results):
            status = "warn"
        payload = {
            "root": str(root),
            "task_name": args.task_name,
            "status": status,
            "render_env": render_env,
            "results": results,
        }

    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        print(text)


if __name__ == "__main__":
    main()
