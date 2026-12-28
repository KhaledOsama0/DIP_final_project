"""Replay the README experiments against Flask in-process, without a server."""

import argparse
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

from app import app

ROOT = Path(__file__).resolve().parent


def run(client, image, operation, **settings):
    """Send an image like the browser does and keep the exact returned PNG."""
    data = {"image": (BytesIO(image), "input.png"), "operation": operation, **settings}
    response = client.post("/api/process", data=data)
    if response.status_code != 200:
        raise RuntimeError(f"{operation} failed: {response.get_json()}")
    with Image.open(BytesIO(response.data)) as result:
        pixels = np.array(result)
    return response.data, pixels


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, help="Write the four example PNGs to this folder")
    args = parser.parse_args()
    source = (ROOT / "static" / "coastal-drive.png").read_bytes()
    with app.test_client() as client:
        _, gray = run(client, source, "grayscale")
        print(f"Image: {gray.shape[1]} x {gray.shape[0]} = {gray.size:,} pixels")
        binary_png, mask = run(client, source, "binary", level=128)
        _, stricter = run(client, source, "binary", level=200)
        for level, pixels in [(128, mask), (200, stricter)]:
            white = np.count_nonzero(pixels)
            print(f"Threshold {level}: {white:,} white pixels ({white / pixels.size:.2%})")
            np.testing.assert_array_equal(pixels, (gray >= level) * 255)

        # Stack the same two operations in opposite orders.
        brighter_png, _ = run(client, source, "brightness", bias=30)
        _, first = run(client, brighter_png, "binary", level=128)
        _, second = run(client, binary_png, "brightness", bias=30)
        print(f"Brightness first: {np.unique(first).tolist()}")
        print(f"Threshold first: {np.unique(second).tolist()}")
        print(f"Pixels with different outputs: {np.count_nonzero(first != second):,}")

        sobel_png, _ = run(client, source, "sobel")
        examples = {"binary": binary_png, "sobel": sobel_png}
        for label, x, y in [("sea", 25, 37), ("road", 40, 94)]:
            png, knn = run(client, source, "knn", k=5, obj_x=28, obj_y=61, bg_x=x, bg_y=y)
            print(f"KNN with {label} background: {np.count_nonzero(knn):,} foreground pixels")
            examples[f"knn-{label}"] = png

    if args.export:
        args.export.mkdir(exist_ok=True, parents=True)
        for name, png in examples.items():
            (args.export / f"{name}.png").write_bytes(png)
        print(f"Saved {len(examples)} results in {args.export}")


if __name__ == "__main__":
    main()
