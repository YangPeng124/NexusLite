import argparse
import json
import re
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SLICE_DIR = ROOT / "tasks" / "slices"
SECTION_KEYS = ["logic", "art", "test", "network_proto"]
PERMISSION_BY_SECTION = {
    "logic": "logic",
    "art": "art",
    "test": "test",
    "network_proto": "network_proto",
}


def detect_version(text):
    match = re.search(r"^version:\s*(.+)$", text, re.MULTILINE)
    return match.group(1).strip() if match else "v1"


def split_sections(text):
    matches = list(re.finditer(r"^##\s+(.+?[（(](logic|art|test|network_proto)[）)].*)$", text, re.MULTILINE))
    sections = {}
    for idx, match in enumerate(matches):
        key = match.group(2)
        start = match.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        sections[key] = text[start:end].strip() + "\n"
    return sections


def split_third_level(section_text):
    matches = list(re.finditer(r"^###\s+(.+)$", section_text, re.MULTILINE))
    if not matches:
        return [("section", section_text)]
    chunks = []
    section_header = section_text[: matches[0].start()].strip()
    for idx, match in enumerate(matches):
        title = match.group(1).strip()
        start = match.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(section_text)
        content = section_text[start:end].strip()
        if section_header:
            content = section_header + "\n\n" + content
        chunks.append((title, content + "\n"))
    return chunks


def slice_doc(final_doc_path, module_id):
    path = Path(final_doc_path)
    if not path.is_absolute():
        path = ROOT / path
    text = path.read_text(encoding="utf-8")
    version = detect_version(text)
    sections = split_sections(text)
    missing = [key for key in SECTION_KEYS if key not in sections]
    if missing:
        raise ValueError(f"missing sections: {', '.join(missing)}")

    slices = []
    created_at = int(time.time())
    for section_key in SECTION_KEYS:
        for idx, (title, content) in enumerate(split_third_level(sections[section_key]), start=1):
            slice_id = f"{module_id}_{section_key}_{idx:02d}"
            slices.append(
                {
                    "slice_id": slice_id,
                    "module_id": module_id,
                    "section": section_key,
                    "permission_tag": PERMISSION_BY_SECTION[section_key],
                    "title": title,
                    "content": content,
                    "source_doc": str(path.relative_to(ROOT)),
                    "version": version,
                    "created_at": created_at,
                }
            )

    SLICE_DIR.mkdir(parents=True, exist_ok=True)
    output = SLICE_DIR / f"{module_id}.json"
    output.write_text(json.dumps(slices, ensure_ascii=False, indent=2), encoding="utf-8")
    return slices, output


def main():
    parser = argparse.ArgumentParser(description="Split final four-in-one document into permission slices.")
    parser.add_argument("--module-id", required=True)
    parser.add_argument("--doc", required=True)
    args = parser.parse_args()
    slices, output = slice_doc(args.doc, args.module_id)
    print(json.dumps({"slice_count": len(slices), "slice_path": str(output.relative_to(ROOT))}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
