#!/usr/bin/env python3
"""It rose sideways -- entry for "One Image: A Friendly Robot Trying to Bake Bread".

The picture: a tiny flour-dusted robot leans sideways on tiptoe like a
counterweight, holding up a sourdough loaf that rose sideways into a
leaning comma shape instead of a round. A pretzel medal hangs at its
chest, a flour handprint marks its side, one hand wears a red oven
mitt, and a trail of flour footprints crosses the floor of a deep
teal kitchen. The joke is balance: the bread went sideways, so the
baker did too.

This script is the delivery mechanism for that one image. It verifies
the bundled entry.jpg (exact size, SHA-256, JPEG dimensions, and the
1 MiB limit) and then copies it byte-for-byte to entry.png inside
$MAKEFUN_OUTPUT_DIR, falling back to /output when the variable is
unset. Nothing is re-encoded, resized, or otherwise altered, so the
bytes the judges receive are exactly the bytes that were approved.
"""

import hashlib
import os
import shutil
import struct
import sys
from pathlib import Path

EXPECTED_SIZE = 251072
EXPECTED_SHA256 = "209ef2b2c82cdded5962c7420edda1ad33a49b1fb61eaf449f48e65dcaec0cda"
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1024 * 1024  # 1 MiB

# Start-of-frame markers that carry image dimensions (all except the
# differential / arithmetic variants C4, C8 and CC).
SOF_MARKERS = {
    0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
    0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
}


class EntryError(RuntimeError):
    """Raised when the bundled image fails any verification step."""


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Return (width, height) parsed from the JPEG start-of-frame segment."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise EntryError("entry.jpg does not start with the JPEG SOI marker")
    offset = 2
    while offset + 4 <= len(data):
        if data[offset] != 0xFF:
            raise EntryError(f"corrupt JPEG: expected marker at byte {offset}")
        marker = data[offset + 1]
        # Standalone markers (RSTn, SOI, EOI, TEM) have no length field.
        if marker == 0x01 or 0xD0 <= marker <= 0xD9:
            offset += 2
            continue
        segment_length = struct.unpack_from(">H", data, offset + 2)[0]
        if segment_length < 2:
            raise EntryError(f"corrupt JPEG: bad segment length at byte {offset}")
        if marker in SOF_MARKERS:
            if offset + 9 > len(data):
                raise EntryError("truncated JPEG start-of-frame segment")
            height, width = struct.unpack_from(">HH", data, offset + 5)
            return width, height
        offset += 2 + segment_length
    raise EntryError("no JPEG start-of-frame segment found")


def verify(data: bytes) -> None:
    """Check size, hash, dimensions and the 1 MiB cap; raise EntryError."""
    if len(data) > MAX_BYTES:
        raise EntryError(
            f"entry.jpg is {len(data)} bytes, over the 1 MiB ({MAX_BYTES}) limit"
        )
    if len(data) != EXPECTED_SIZE:
        raise EntryError(
            f"entry.jpg is {len(data)} bytes, expected exactly {EXPECTED_SIZE}"
        )
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        raise EntryError(
            f"entry.jpg sha256 is {digest}, expected {EXPECTED_SHA256}"
        )
    width, height = jpeg_dimensions(data)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise EntryError(
            f"entry.jpg is {width}x{height}, "
            f"expected {EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )


def main(argv: list[str]) -> int:
    # --check verifies the bundled image without writing any output,
    # which is handy for a quick sanity pass before submitting.
    if argv not in ([], ["--check"]):
        print("usage: python3 main.py [--check]", file=sys.stderr)
        return 2
    check_only = argv == ["--check"]

    source = Path(__file__).resolve().parent / "entry.jpg"
    if not source.is_file():
        print(f"error: bundled image not found: {source}", file=sys.stderr)
        return 1

    data = source.read_bytes()
    try:
        verify(data)
    except EntryError as exc:
        print(
            f"error: verification failed for {source}: {exc}",
            file=sys.stderr,
        )
        return 1

    if check_only:
        print(
            f"check ok: {source} ({len(data)} bytes, "
            f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}, sha256 {EXPECTED_SHA256})"
        )
        return 0

    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        destination = output_dir / "entry.png"
        shutil.copyfile(source, destination)
    except OSError as exc:
        print(f"error: could not write output: {exc}", file=sys.stderr)
        return 1

    written = destination.read_bytes()
    if written != data:
        print(
            "error: output bytes differ from entry.jpg after copying",
            file=sys.stderr,
        )
        return 1

    print(
        f"wrote {destination} ({len(written)} bytes, "
        f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}, sha256 {EXPECTED_SHA256})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
