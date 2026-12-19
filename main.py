#!/usr/bin/env python3
"""Robot bread entry v2: it rose sideways.

Writes one 1024x1024 picture to /output/entry.png, or to
$MAKEFUN_OUTPUT_DIR/entry.png when that variable is set.

The picture: a tiny earnest kitchen robot dusted in flour leans far
sideways on tiptoe like a counterweight, both arms raised, proudly
holding a hilariously lopsided sourdough loaf that rose sideways into
a leaning comma shape bigger than the robot itself. A pretzel medal on
its chest, a flour handprint on its belly, a red oven mitt hanging
from the medal cord and flour footprints behind it finish the one
clear comic idea, readable at 300px against a deep teal kitchen.

The image file is copied byte for byte, so every run writes exactly
the same bytes. Standard library only, no network, no randomness.
"""

import hashlib
import os
import shutil
import sys

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.jpg")
EXPECTED_SHA256 = "209ef2b2c82cdded5962c7420edda1ad33a49b1fb61eaf449f48e65dcaec0cda"
EXPECTED_BYTES = 251072


def jpeg_size(data: bytes) -> tuple[int, int]:
    """Read width and height from a JPEG start-of-frame segment."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("entry.jpg is not a JPEG")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("entry.jpg has a broken JPEG marker")
        marker = data[pos + 1]
        length = int.from_bytes(data[pos + 2 : pos + 4], "big")
        if marker in (0xC0, 0xC1, 0xC2):
            height = int.from_bytes(data[pos + 5 : pos + 7], "big")
            width = int.from_bytes(data[pos + 7 : pos + 9], "big")
            return width, height
        pos += 2 + length
    raise ValueError("entry.jpg has no JPEG frame segment")


def main() -> int:
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    out_path = os.path.join(out_dir, "entry.png")
    os.makedirs(out_dir, exist_ok=True)
    with open(SOURCE, "rb") as handle:
        data = handle.read()
    if len(data) != EXPECTED_BYTES:
        print("entry.jpg size mismatch", file=sys.stderr)
        return 1
    if hashlib.sha256(data).hexdigest() != EXPECTED_SHA256:
        print("entry.jpg sha256 mismatch", file=sys.stderr)
        return 1
    try:
        width, height = jpeg_size(data)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 1
    if (width, height) != (1024, 1024):
        print(f"entry.jpg is {width}x{height}, expected 1024x1024", file=sys.stderr)
        return 1
    if len(data) > 1048576:
        print("entry.jpg is over the 1 MiB gate", file=sys.stderr)
        return 1
    shutil.copyfile(SOURCE, out_path)
    print(f"wrote {out_path} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
