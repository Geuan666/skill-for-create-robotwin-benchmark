#!/usr/bin/env python3
import argparse
import json
import os
from pathlib import Path


SIGNALS = {
    "envs/_base_task.py": 40,
    "script/collect_data.py": 30,
    "task_config/_embodiment_config.yml": 20,
    "assets/_download.py": 10,
}

SKIP_DIRS = {
    ".git",
    "__pycache__",
    ".venv",
    "node_modules",
    ".mypy_cache",
    ".pytest_cache",
}


def confidence(score: int) -> str:
    if score >= 90:
        return "high"
    if score >= 60:
        return "medium"
    return "low"


def score_candidate(root: Path) -> dict:
    hits = []
    missing = []
    score = 0
    for relative_path, weight in SIGNALS.items():
        if (root / relative_path).exists():
            hits.append(relative_path)
            score += weight
        else:
            missing.append(relative_path)

    env_dir = root / "envs"
    env_file_count = len(list(env_dir.glob("*.py"))) if env_dir.is_dir() else 0
    if env_file_count >= 5:
        score += min(10, env_file_count // 2)

    readme = root / "README.md"
    if readme.exists():
        text = readme.read_text(encoding="utf-8", errors="ignore").lower()
        if "robotwin" in text or "robo twin" in text:
            hits.append("README.md")
            score += 5

    return {
        "root": str(root.resolve()),
        "score": score,
        "confidence": confidence(score),
        "hits": hits,
        "missing": missing,
        "env_file_count": env_file_count,
    }


def find_candidates(start: Path, max_depth: int) -> list[dict]:
    reports = []
    seen = set()
    for dirpath, dirnames, _ in os.walk(start):
        current = Path(dirpath)
        try:
            depth = len(current.relative_to(start).parts)
        except ValueError:
            continue
        if depth > max_depth:
            dirnames[:] = []
            continue
        dirnames[:] = [name for name in dirnames if name not in SKIP_DIRS and not name.startswith(".")]
        report = score_candidate(current)
        key = report["root"]
        if key in seen:
            continue
        seen.add(key)
        if report["score"] >= 60 or "envs/_base_task.py" in report["hits"]:
            reports.append(report)
    reports.sort(key=lambda item: (-item["score"], item["root"]))
    return reports


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default=".")
    parser.add_argument("--max-depth", type=int, default=5)
    parser.add_argument("--best-only", action="store_true")
    parser.add_argument("--output")
    args = parser.parse_args()

    start = Path(args.start).resolve()
    candidates = find_candidates(start, args.max_depth)
    payload = {
        "start": str(start),
        "candidate_count": len(candidates),
        "best": candidates[0] if candidates else None,
        "candidates": candidates,
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2)

    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        return
    if args.best_only:
        if candidates:
            print(candidates[0]["root"])
        return
    print(text)


if __name__ == "__main__":
    main()
