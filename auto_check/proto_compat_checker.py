import argparse
import json
import re
from pathlib import Path


FIELD_RE = re.compile(r"^\s*(optional|required|repeated)?\s*([A-Za-z_][\w.]*)\s+([A-Za-z_]\w*)\s*=\s*(\d+)\s*(\[.*?\])?\s*;")
MESSAGE_RE = re.compile(r"^\s*message\s+([A-Za-z_]\w*)\s*\{")
ENUM_RE = re.compile(r"^\s*enum\s+([A-Za-z_]\w*)\s*\{")
ENUM_VALUE_RE = re.compile(r"^\s*([A-Za-z_]\w*)\s*=\s*(\d+)\s*;")
RESERVED_RE = re.compile(r"^\s*reserved\s+(.+);")


def strip_comment(line):
    return line.split("//", 1)[0].strip()


def parse_reserved_numbers(raw):
    result = set()
    for part in raw.split(","):
        token = part.strip().strip('"')
        if not token or not token[0].isdigit():
            continue
        if "to" in token:
            start, end = [x.strip() for x in token.split("to", 1)]
            if end == "max":
                continue
            result.update(range(int(start), int(end) + 1))
        else:
            result.add(int(token))
    return result


def parse_proto(lines):
    scope_stack = []
    messages = {}
    enums = {}
    reserved = {}

    for raw in lines:
        line = strip_comment(raw)
        if not line:
            continue
        message = MESSAGE_RE.match(line)
        enum = ENUM_RE.match(line)
        if message:
            scope_stack.append(("message", message.group(1)))
            messages.setdefault(message.group(1), {})
            continue
        if enum:
            scope_stack.append(("enum", enum.group(1)))
            enums.setdefault(enum.group(1), {})
            continue
        if line.startswith("}"):
            if scope_stack:
                scope_stack.pop()
            continue
        if not scope_stack:
            continue

        scope_type, scope_name = scope_stack[-1]
        reserved_match = RESERVED_RE.match(line)
        if reserved_match:
            reserved.setdefault(scope_name, set()).update(parse_reserved_numbers(reserved_match.group(1)))
            continue
        if scope_type == "message":
            field = FIELD_RE.match(line)
            if field:
                label, field_type, name, number, _options = field.groups()
                messages.setdefault(scope_name, {})[int(number)] = {
                    "label": label or "",
                    "type": field_type,
                    "name": name,
                }
        elif scope_type == "enum":
            value = ENUM_VALUE_RE.match(line)
            if value:
                name, number = value.groups()
                enums.setdefault(scope_name, {})[int(number)] = name

    return {"messages": messages, "enums": enums, "reserved": reserved}


def analyze_proto_compat(old_lines, new_lines):
    old = parse_proto(old_lines)
    new = parse_proto(new_lines)
    break_changes = []
    warnings = []

    for message_name, old_fields in old["messages"].items():
        new_fields = new["messages"].get(message_name, {})
        reserved_numbers = new["reserved"].get(message_name, set())
        if message_name not in new["messages"]:
            break_changes.append(f"message deleted: {message_name}")
            continue
        for number, old_field in old_fields.items():
            new_field = new_fields.get(number)
            if not new_field:
                if number not in reserved_numbers:
                    break_changes.append(f"{message_name}.{old_field['name']} field number {number} deleted without reserved")
                continue
            if old_field["type"] != new_field["type"]:
                break_changes.append(f"{message_name} field {number} type changed: {old_field['type']} -> {new_field['type']}")
            if old_field["label"] != new_field["label"]:
                warnings.append(f"{message_name} field {number} label changed: {old_field['label']} -> {new_field['label']}")
            if old_field["name"] != new_field["name"]:
                warnings.append(f"{message_name} field {number} renamed: {old_field['name']} -> {new_field['name']}")

    for enum_name, old_values in old["enums"].items():
        new_values = new["enums"].get(enum_name, {})
        if enum_name not in new["enums"]:
            break_changes.append(f"enum deleted: {enum_name}")
            continue
        for number, old_name in old_values.items():
            new_name = new_values.get(number)
            if new_name is None:
                break_changes.append(f"{enum_name}.{old_name} enum value {number} deleted")
            elif new_name != old_name:
                break_changes.append(f"{enum_name} enum value {number} renamed: {old_name} -> {new_name}")

    return {"compatible": not break_changes, "break_changes": break_changes, "warnings": warnings}


def check_proto_compat(old_lines, new_lines):
    return analyze_proto_compat(old_lines, new_lines)["compatible"]


def main():
    parser = argparse.ArgumentParser(description="Check protobuf compatibility.")
    parser.add_argument("--old", required=True)
    parser.add_argument("--new", required=True)
    args = parser.parse_args()
    old_lines = Path(args.old).read_text(encoding="utf-8").splitlines()
    new_lines = Path(args.new).read_text(encoding="utf-8").splitlines()
    result = analyze_proto_compat(old_lines, new_lines)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["compatible"] else 1)


if __name__ == "__main__":
    main()
