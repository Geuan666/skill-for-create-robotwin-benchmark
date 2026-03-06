#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

import yaml


def load_template(root: Path) -> dict:
    template_path = root / "task_config" / "_config_template.yml"
    if template_path.exists():
        data = yaml.load(template_path.read_text(encoding="utf-8"), Loader=yaml.FullLoader)
        return data or {}
    return {}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--task-name", required=True)
    parser.add_argument("--embodiment", default="aloha-agilex")
    parser.add_argument("--episode-num", type=int, default=10)
    parser.add_argument("--render-freq", type=int, default=0)
    parser.add_argument("--collect-data", action="store_true")
    parser.add_argument("--output")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    config = load_template(root)
    config["render_freq"] = args.render_freq
    config["episode_num"] = args.episode_num
    config["embodiment"] = [args.embodiment]
    config["collect_data"] = args.collect_data

    output_path = Path(args.output).resolve() if args.output else root / "task_config" / f"{args.task_name}.yml"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(yaml.dump(config, sort_keys=False), encoding="utf-8")

    print(
        json.dumps(
            {
                "task_name": args.task_name,
                "output_path": str(output_path.resolve()),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
