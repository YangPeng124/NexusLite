import binascii
import re
import struct
import zlib
from pathlib import Path


MAX_DIMENSION = 2048


def parse_size(raw_size, fallback=(256, 256)):
    match = re.search(r"(\d{2,4})\s*[xX*]\s*(\d{2,4})", str(raw_size or ""))
    if not match:
        return fallback
    width = max(1, min(int(match.group(1)), MAX_DIMENSION))
    height = max(1, min(int(match.group(2)), MAX_DIMENSION))
    return width, height


def color_seed(text):
    value = sum(ord(char) for char in str(text))
    return (
        80 + value % 110,
        90 + (value * 3) % 105,
        120 + (value * 7) % 95,
    )


def png_chunk(chunk_type, data):
    payload = chunk_type + data
    return struct.pack(">I", len(data)) + payload + struct.pack(">I", binascii.crc32(payload) & 0xFFFFFFFF)


def write_rgb_png(path, width, height, pixels):
    raw_rows = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            row.extend(pixels[y][x])
        raw_rows.append(bytes(row))
    data = b"".join(raw_rows)
    payload = b"\x89PNG\r\n\x1a\n"
    payload += png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    payload += png_chunk(b"IDAT", zlib.compress(data, level=9))
    payload += png_chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def clamp(value):
    return max(0, min(255, int(value)))


def mix(color, amount):
    return tuple(clamp(channel * amount) for channel in color)


def render_pixels(asset_id, asset_type, width, height):
    base = color_seed(asset_id)
    accent = mix(base, 1.25)
    dark = mix(base, 0.55)
    light = mix(base, 1.55)
    asset_type = str(asset_type or "").lower()
    pixels = []

    for y in range(height):
        row = []
        for x in range(width):
            nx = x / max(1, width - 1)
            ny = y / max(1, height - 1)
            if "background" in asset_type or "bg" in asset_id.lower():
                wave = ((x // 48) + (y // 48)) % 2
                color = tuple(clamp(base[i] * (0.85 + 0.25 * ny) + wave * 10) for i in range(3))
            elif "button" in asset_type or "button" in asset_id.lower():
                border = x < 4 or y < 4 or x >= width - 4 or y >= height - 4
                highlight = y < max(6, height // 4)
                color = dark if border else (light if highlight else accent)
            elif "input" in asset_type or "field" in asset_id.lower():
                border = x < 3 or y < 3 or x >= width - 3 or y >= height - 3
                color = dark if border else (235, 238, 242)
            elif "icon" in asset_type or "icon" in asset_id.lower():
                cx = nx - 0.5
                cy = ny - 0.5
                inside = cx * cx + cy * cy < 0.18
                color = accent if inside else (245, 247, 250)
            else:
                border = x < 2 or y < 2 or x >= width - 2 or y >= height - 2
                color = dark if border else tuple(clamp(base[i] * (0.9 + 0.2 * nx)) for i in range(3))
            row.append(color)
        pixels.append(row)
    return pixels


def generate_art_asset(contract, output_dir):
    spec = contract.get("spec", {})
    asset_id = contract.get("item_id")
    asset_type = spec.get("asset_type", "")
    width, height = parse_size(spec.get("size"), fallback=(256, 256))
    output_path = Path(output_dir) / f"{asset_id}.png"
    pixels = render_pixels(asset_id, asset_type, width, height)
    write_rgb_png(output_path, width, height, pixels)
    return output_path
