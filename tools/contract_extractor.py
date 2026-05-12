import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOGIC_CONTRACT_TITLES = {"功能目标", "主流程", "边界与异常"}


def normalize_id(value):
    text = re.sub(r"\s+", "", str(value).strip())
    text = re.sub(r"[^0-9A-Za-z_\u4e00-\u9fff]+", "", text)
    return text or "Item"


def parse_markdown_tables(text):
    tables = []
    lines = text.splitlines()
    idx = 0
    while idx < len(lines):
        line = lines[idx].strip()
        if not line.startswith("|") or not line.endswith("|"):
            idx += 1
            continue
        if idx + 1 >= len(lines) or "---" not in lines[idx + 1]:
            idx += 1
            continue
        headers = [cell.strip() for cell in line.strip("|").split("|")]
        rows = []
        idx += 2
        while idx < len(lines):
            row_line = lines[idx].strip()
            if not row_line.startswith("|") or not row_line.endswith("|"):
                break
            cells = [cell.strip() for cell in row_line.strip("|").split("|")]
            if len(cells) == len(headers):
                rows.append(dict(zip(headers, cells)))
            idx += 1
        tables.append({"headers": headers, "rows": rows})
    return tables


def bullet_items(text):
    items = []
    for line in text.splitlines():
        match = re.match(r"^\s*[-*]\s+(.+)$", line)
        if match:
            item = match.group(1).strip()
            if item and "待补充" not in item:
                items.append(item)
    return items


def contract_id(module_id, kind, item_id):
    return f"{module_id}_{kind}_{normalize_id(item_id)}"


def extract_contracts(module_id, version, slice_path):
    path = Path(slice_path)
    if not path.is_absolute():
        path = ROOT / path
    slices = json.loads(path.read_text(encoding="utf-8"))
    contracts = []

    for item in slices:
        section = item.get("section")
        content = item.get("content", "")
        slice_id = item.get("slice_id", "")
        title = item.get("title", "")

        if section == "logic":
            if title not in LOGIC_CONTRACT_TITLES:
                continue
            logic_name = normalize_id(title)
            if logic_name and "待补充" not in content:
                contracts.append(
                    {
                        "contract_id": contract_id(module_id, "logic", logic_name),
                        "module_id": module_id,
                        "version": version,
                        "contract_type": "logic_item",
                        "item_id": logic_name,
                        "owner_agent": "client",
                        "required": True,
                        "source_slice_id": slice_id,
                        "status": "pending",
                        "spec": {"title": title},
                    }
                )

        if section == "art":
            for table in parse_markdown_tables(content):
                headers = table["headers"]
                if "asset_id" not in headers:
                    continue
                for row in table["rows"]:
                    asset_id = row.get("asset_id", "").strip()
                    if not asset_id or asset_id == "TBD":
                        continue
                    dependency = row.get("dependency_level", "soft").strip() or "soft"
                    contracts.append(
                        {
                            "contract_id": contract_id(module_id, "art", asset_id),
                            "module_id": module_id,
                            "version": version,
                            "contract_type": "art_asset",
                            "item_id": asset_id,
                            "owner_agent": "art",
                            "required": dependency == "hard",
                            "source_slice_id": slice_id,
                            "status": "pending",
                            "spec": row,
                        }
                    )

        if section == "test":
            for idx, case in enumerate(bullet_items(content), start=1):
                item_id = f"TestCase{idx:02d}"
                contracts.append(
                    {
                        "contract_id": contract_id(module_id, "test", item_id),
                        "module_id": module_id,
                        "version": version,
                        "contract_type": "test_case",
                        "item_id": item_id,
                        "owner_agent": "qa",
                        "required": True,
                        "source_slice_id": slice_id,
                        "status": "pending",
                        "spec": {"case": case},
                    }
                )

        if section == "network_proto":
            for table in parse_markdown_tables(content):
                headers = table["headers"]
                if "proto" not in headers:
                    continue
                for row in table["rows"]:
                    proto = row.get("proto", "").strip()
                    if not proto or proto == "TBD":
                        continue
                    contracts.append(
                        {
                            "contract_id": contract_id(module_id, "proto", proto),
                            "module_id": module_id,
                            "version": version,
                            "contract_type": "proto_message",
                            "item_id": proto,
                            "owner_agent": "server",
                            "required": True,
                            "source_slice_id": slice_id,
                            "status": "pending",
                            "spec": row,
                        }
                    )

    unique = {}
    for item in contracts:
        unique[item["contract_id"]] = item
    return list(unique.values())
