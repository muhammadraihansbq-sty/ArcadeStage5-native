"""Generate a small Initial D 'D' badge as a Windows .ico (no PIL needed)."""
import math
import struct
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent


def in_round(x, y, x1, y1, x2, y2, r):
    if x < x1 or x > x2 or y < y1 or y > y2:
        return False
    cx = min(max(x, x1 + r), x2 - r)
    cy = min(max(y, y1 + r), y2 - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def sample(u, v):
    if not in_round(u, v, 2.0, 2.0, 62.0, 62.0, 12.0):
        return (0, 0, 0, 0)
    if not in_round(u, v, 3.0, 3.0, 61.0, 61.0, 11.0):
        return (38, 44, 54, 255)
    color = (10, 12, 17, 255)

    # D stem + right-hand bowl
    stem = 15.0 <= u <= 23.0 and 13.0 <= v <= 51.0
    dx, dy = u - 30.0, v - 32.0
    outer = u >= 23.0 and dx * dx + dy * dy <= 18.0 * 18.0
    inner = u >= 23.0 and dx * dx + dy * dy <= 9.5 * 9.5
    if (stem or outer) and not inner:
        color = (242, 245, 249, 255) if u < 36.0 else (255, 45, 70, 255)

    # gold underline
    if 14.0 <= u <= 50.0 and 54.0 <= v <= 57.0:
        color = (255, 200, 87, 255)
    return color


def render(size, supersample=4):
    rows = []
    for py in range(size):
        row = []
        for px in range(size):
            r = g = b = a = 0
            hits = 0
            for sy in range(supersample):
                for sx in range(supersample):
                    u = (px + (sx + 0.5) / supersample) * 64.0 / size
                    v = (py + (sy + 0.5) / supersample) * 64.0 / size
                    cr, cg, cb, ca = sample(u, v)
                    if ca:
                        r += cr
                        g += cg
                        b += cb
                        a += ca
                        hits += 1
            total = supersample * supersample
            if hits:
                row.append((r // hits, g // hits, b // hits, a // total))
            else:
                row.append((0, 0, 0, 0))
        rows.append(row)
    return rows


def write_png(path, rows):
    height, width = len(rows), len(rows[0])
    raw = b"".join(b"\x00" + b"".join(bytes(p) for p in row) for row in rows)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    path.write_bytes(png)


def write_ico(path, rows):
    height, width = len(rows), len(rows[0])
    pixels = []
    for row in reversed(rows):
        for r, g, b, a in row:
            pixels.append(bytes((b, g, r, a)))
    xor = b"".join(pixels)
    mask_row = b"\x00" * ((width + 31) // 32 * 4)
    mask = mask_row * height
    header = struct.pack("<IiiHHIIiiII", 40, width, height * 2, 1, 32, 0,
                         len(xor) + len(mask), 0, 0, 0, 0)
    image = header + xor + mask
    entry = struct.pack("<BBBBHHII", width, height, 0, 0, 1, 32, len(image), 22)
    path.write_bytes(struct.pack("<HHH", 0, 1, 1) + entry + image)


if __name__ == "__main__":
    icon_rows = render(64, 4)
    write_ico(HERE / "icon.ico", icon_rows)
    preview_rows = render(256, 3)
    write_png(HERE / "icon_preview.png", preview_rows)
    print("wrote", HERE / "icon.ico", (HERE / "icon.ico").stat().st_size, "bytes")
