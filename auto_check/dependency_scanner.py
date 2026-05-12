import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.table_store import load_table  # noqa: E402


def scan_module_dependencies(module_id):
    slices_path = ROOT / "tasks" / "slices" / f"{module_id}.json"
    affected_modules = {module_id}
    required_tests = {"主流程", "边界", "异常"}
    risk_level = "low"

    if slices_path.exists():
        text = slices_path.read_text(encoding="utf-8")
        if "network_proto" in text or "协议" in text:
            affected_modules.add(module_id + "_server")
            required_tests.add("协议兼容")
            risk_level = "medium"
        if "hard" in text:
            affected_modules.add(module_id + "_art")
            required_tests.add("资源阻塞")

    for asset in load_table("asset_status_table"):
        if asset.get("module_id") == module_id and asset.get("dependency_level") == "hard" and asset.get("status") != "已交付":
            risk_level = "high"

    return {
        "affected_modules": sorted(affected_modules),
        "required_tests": sorted(required_tests),
        "risk_level": risk_level,
        "manual_required": risk_level == "high",
    }


def main():
    parser = argparse.ArgumentParser(description="Scan module dependency impact.")
    parser.add_argument("--module-id", required=True)
    args = parser.parse_args()
    print(json.dumps(scan_module_dependencies(args.module_id), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
