import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.table_store import validate_all_tables, validate_table


def main():
    parser = argparse.ArgumentParser(description="Validate workflow JSON tables against local schemas.")
    parser.add_argument("--table", default="")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    errors = validate_table(args.table) if args.table else validate_all_tables()
    if args.json:
        print(json.dumps({"ok": not errors, "errors": errors}, ensure_ascii=False, indent=2))
    else:
        if errors:
            for error in errors:
                print(f"ERROR: {error}")
        else:
            print("OK")
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
