import argparse
import json
import os
import struct
from pathlib import Path


ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".prefab", ".fbx", ".mat", ".asset"}


def is_big_camel(name):
    stem = Path(name).stem
    return bool(stem) and stem[0].isupper() and "_" not in stem and "-" not in stem


def read_png_size(path):
    with open(path, "rb") as file:
        header = file.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", header[16:24])


def read_jpeg_size(path):
    with open(path, "rb") as file:
        data = file.read()
    idx = 2
    while idx < len(data):
        if data[idx] != 0xFF:
            idx += 1
            continue
        marker = data[idx + 1]
        idx += 2
        if marker in {0xC0, 0xC2}:
            height, width = struct.unpack(">HH", data[idx + 3 : idx + 7])
            return width, height
        length = struct.unpack(">H", data[idx : idx + 2])[0]
        idx += length
    return None


def image_size(path):
    suffix = Path(path).suffix.lower()
    if suffix == ".png":
        return read_png_size(path)
    if suffix in {".jpg", ".jpeg"}:
        return read_jpeg_size(path)
    return None


def check_asset_spec(path, max_size=2048):
    target = Path(path)
    if not target.exists():
        return False, "资源文件不存在"
    if target.suffix.lower() not in ALLOWED_EXTENSIONS:
        return False, f"资源格式不允许: {target.suffix}"
    if not is_big_camel(target.name):
        return False, "命名必须大驼峰，且不得包含下划线或中划线"
    size = image_size(target)
    if size:
        width, height = size
        if width > max_size or height > max_size:
            return False, f"图片尺寸超限: {width}x{height}, max={max_size}"
    return True, "OK"


def main():
    parser = argparse.ArgumentParser(description="Check local asset naming and image size.")
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--max-size", type=int, default=2048)
    args = parser.parse_args()
    results = []
    ok = True
    for path in args.paths:
        passed, message = check_asset_spec(path, args.max_size)
        ok = ok and passed
        results.append({"path": path, "ok": passed, "message": message})
    print(json.dumps({"ok": ok, "results": results}, ensure_ascii=False, indent=2))
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
