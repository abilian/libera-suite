"""Pictures of nothing in particular, drawn here: a landscape of three hills."""

from __future__ import annotations

import io
import math
import struct
import zlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import random

WIDE, HIGH = 360, 240


def picture(draw: random.Random) -> io.BytesIO:
    """A PNG, of the standard library: the same bytes on every machine."""
    sky = [draw.randrange(150, 230) for _ in range(3)]
    hills = [
        (draw.randrange(90, 190), draw.randrange(10, 40), draw.random() * 6,
         [draw.randrange(20, 150) for _ in range(3)])
        for _ in range(3)
    ]  # fmt: skip
    rows = bytearray()
    for y in range(HIGH):
        rows.append(0)
        for x in range(WIDE):
            colour = sky
            for base, tall, phase, own in hills:
                if y > base + tall * math.sin(x / 45 + phase):
                    colour = own
            rows += bytes(colour)

    def chunk(kind: bytes, data: bytes) -> bytes:
        whole = kind + data
        return (
            struct.pack(">I", len(data)) + whole + struct.pack(">I", zlib.crc32(whole))
        )

    header = struct.pack(">IIBBBBB", WIDE, HIGH, 8, 2, 0, 0, 0)
    # Stored, not compressed: zlib's output may differ from one build to another.
    return io.BytesIO(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(bytes(rows), 0))
        + chunk(b"IEND", b"")
    )
