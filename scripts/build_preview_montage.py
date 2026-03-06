#!/usr/bin/env python3
import argparse
import json
import math
from pathlib import Path

from PIL import Image


def collect_images(input_dir: Path | None, images: list[str]) -> list[Path]:
    if images:
        return [Path(item).resolve() for item in images]
    if not input_dir:
        return []
    return sorted(path.resolve() for path in input_dir.rglob("*.png"))


def build_montage(image_paths: list[Path], output_path: Path, max_columns: int) -> dict:
    if not image_paths:
        raise ValueError("no images found for montage")

    images = [Image.open(path).convert("RGB") for path in image_paths]
    try:
        columns = min(max_columns, max(1, math.ceil(math.sqrt(len(images)))))
        rows = math.ceil(len(images) / columns)
        cell_width = max(image.width for image in images)
        cell_height = max(image.height for image in images)
        canvas = Image.new("RGB", (columns * cell_width, rows * cell_height), color=(0, 0, 0))

        for index, image in enumerate(images):
            row = index // columns
            column = index % columns
            x = column * cell_width + (cell_width - image.width) // 2
            y = row * cell_height + (cell_height - image.height) // 2
            canvas.paste(image, (x, y))

        output_path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(output_path)
    finally:
        for image in images:
            image.close()

    return {
        "status": "pass",
        "output_path": str(output_path.resolve()),
        "image_count": len(image_paths),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir")
    parser.add_argument("--images", nargs="*")
    parser.add_argument("--output", required=True)
    parser.add_argument("--max-columns", type=int, default=3)
    args = parser.parse_args()

    image_paths = collect_images(Path(args.input_dir).resolve() if args.input_dir else None, args.images or [])
    payload = build_montage(image_paths, Path(args.output).resolve(), args.max_columns)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
