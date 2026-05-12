import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

AGENT_PERMISSIONS = {
    "planner": {"logic", "art", "test", "network_proto"},
    "scheduler": {"logic", "art", "test", "network_proto"},
    "client": {"logic", "network_proto"},
    "code": {"logic", "network_proto"},
    "art": {"art"},
    "qa": {"test"},
    "test": {"test"},
    "server": {"network_proto"},
    "backend": {"network_proto"},
    "compat": {"network_proto", "test"},
}


def read_slices(module_id, agent):
    if agent not in AGENT_PERMISSIONS:
        raise ValueError(f"unknown agent: {agent}")
    slice_path = ROOT / "tasks" / "slices" / f"{module_id}.json"
    if not slice_path.exists():
        raise FileNotFoundError(f"slice file not found: {slice_path}")
    slices = json.loads(slice_path.read_text(encoding="utf-8"))
    allowed = AGENT_PERMISSIONS[agent]
    return [item for item in slices if item.get("permission_tag") in allowed]


def render_slices(module_id, agent):
    slices = read_slices(module_id, agent)
    lines = [f"# Authorized slices for {agent} / {module_id}", ""]
    for item in slices:
        lines.append(f"<!-- slice_id: {item['slice_id']} section: {item['section']} -->")
        lines.append(item["content"].rstrip())
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def main():
    parser = argparse.ArgumentParser(description="Read module slices with agent permissions.")
    parser.add_argument("--module-id", required=True)
    parser.add_argument("--agent", required=True)
    args = parser.parse_args()
    print(render_slices(args.module_id, args.agent), end="")


if __name__ == "__main__":
    main()
