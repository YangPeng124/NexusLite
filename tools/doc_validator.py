import argparse
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.contract_extractor import parse_markdown_tables  # noqa: E402
REQUIRED_SECTIONS = {
    "logic": "程序逻辑板块",
    "art": "美术资产板块",
    "test": "测试验收板块",
    "network_proto": "网络协议板块",
}


def read_text(path):
    return Path(path).read_text(encoding="utf-8")


def section_pattern(section_key):
    return re.compile(rf"^##\s+.*[（(]{re.escape(section_key)}[）)].*$", re.MULTILINE)


def metadata_value(text, key):
    match = re.search(rf"^{re.escape(key)}:\s*(.+?)\s*$", text, re.MULTILINE)
    return match.group(1).strip() if match else ""


def section_text(text, section_key):
    pattern = section_pattern(section_key)
    match = pattern.search(text)
    if not match:
        return ""
    next_match = re.search(r"^##\s+", text[match.end() :], re.MULTILINE)
    end = match.end() + next_match.start() if next_match else len(text)
    return text[match.start() : end].strip()


def has_test_case(text):
    test_text = section_text(text, "test")
    return bool(re.search(r"^\s*[-*]\s+.+", test_text, re.MULTILINE))


def validate_art_section(text):
    errors = []
    art_text = section_text(text, "art")
    tables = parse_markdown_tables(art_text)
    asset_tables = [table for table in tables if "asset_id" in table["headers"]]
    if not asset_tables:
        return ["art section must contain an asset table with asset_id"]
    required_headers = {"asset_id", "dependency_level"}
    for table in asset_tables:
        missing_headers = required_headers - set(table["headers"])
        if missing_headers:
            errors.append(f"art asset table missing headers: {', '.join(sorted(missing_headers))}")
        if not table["rows"]:
            errors.append("art asset table must contain at least one asset row")
        for row in table["rows"]:
            asset_id = row.get("asset_id", "").strip()
            dependency = row.get("dependency_level", "").strip()
            if not asset_id or asset_id == "TBD":
                errors.append("art asset row has empty or TBD asset_id")
            if dependency not in {"hard", "soft"}:
                errors.append(f"art asset {asset_id or '<empty>'} dependency_level must be hard or soft")
    return errors


def validate_network_section(text):
    errors = []
    network_text = section_text(text, "network_proto")
    tables = parse_markdown_tables(network_text)
    proto_tables = [table for table in tables if "proto" in table["headers"]]
    if not proto_tables:
        return ["network_proto section must contain a proto table"]
    required_headers = {"proto", "direction", "fields"}
    for table in proto_tables:
        missing_headers = required_headers - set(table["headers"])
        if missing_headers:
            errors.append(f"network proto table missing headers: {', '.join(sorted(missing_headers))}")
        if not table["rows"]:
            errors.append("network proto table must contain at least one proto row")
        for row in table["rows"]:
            proto = row.get("proto", "").strip()
            direction = row.get("direction", "").strip()
            fields = row.get("fields", "").strip()
            if not proto or proto == "TBD":
                errors.append("network proto row has empty or TBD proto")
            if direction and direction not in {"C2S", "S2C", "Both", "C2S/S2C"}:
                errors.append(f"network proto {proto or '<empty>'} direction is invalid: {direction}")
            if not fields or fields == "TBD":
                errors.append(f"network proto {proto or '<empty>'} fields must not be empty")
    return errors


def validate_doc(path, expected_module_id=None):
    text = read_text(path)
    errors = []
    if not re.search(r"^#\s+.+", text, re.MULTILINE):
        errors.append("missing title heading")
    for key, title in REQUIRED_SECTIONS.items():
        if not section_pattern(key).search(text):
            errors.append(f"missing section: {title}（{key}）")
        elif not section_text(text, key).strip():
            errors.append(f"empty section: {title}（{key}）")
    if "module_id:" not in text:
        errors.append("missing metadata: module_id")
    if "version:" not in text:
        errors.append("missing metadata: version")
    module_id = metadata_value(text, "module_id")
    if expected_module_id and module_id and module_id != expected_module_id:
        errors.append(f"metadata module_id mismatch: expected {expected_module_id}, got {module_id}")
    if re.search(r"\bTBD\b|待补充", text):
        errors.append("document contains placeholder content: TBD or 待补充")
    if section_pattern("art").search(text):
        errors.extend(validate_art_section(text))
    if section_pattern("test").search(text) and not has_test_case(text):
        errors.append("test section must contain at least one bullet test case")
    if section_pattern("network_proto").search(text):
        errors.extend(validate_network_section(text))
    return errors


def main():
    parser = argparse.ArgumentParser(description="Validate four-in-one markdown document.")
    parser.add_argument("path")
    args = parser.parse_args()
    target = Path(args.path)
    if not target.is_absolute():
        target = ROOT / target
    errors = validate_doc(target)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        raise SystemExit(1)
    print("OK")


if __name__ == "__main__":
    main()
