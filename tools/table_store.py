import json
import os
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TASK_DIR = ROOT / "tasks"
SCHEMA_DIR = ROOT / "schemas"

TABLES = {
    "project_table": TASK_DIR / "project_table.json",
    "module_task_table": TASK_DIR / "module_task_table.json",
    "agent_sub_task": TASK_DIR / "agent_sub_task.json",
    "asset_status_table": TASK_DIR / "asset_status_table.json",
    "review_table": TASK_DIR / "review_table.json",
    "contract_table": TASK_DIR / "contract_table.json",
    "agent_output_table": TASK_DIR / "agent_output_table.json",
    "retrospective_table": TASK_DIR / "retrospective_table.json",
    "module_lock": TASK_DIR / "module_lock.json",
    "exception_log": TASK_DIR / "exception_log.json",
    "bug_table": TASK_DIR / "bug_table.json",
    "follow_up_table": TASK_DIR / "follow_up_table.json",
    "compat_check_table": TASK_DIR / "compat_check_table.json",
    "stage_report_table": TASK_DIR / "stage_report_table.json",
    "workflow_event_log": TASK_DIR / "workflow_event_log.json",
}


@contextmanager
def file_lock(path):
    import fcntl

    lock_path = Path(str(path) + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("w", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def now_ts():
    return int(time.time())


def table_path(table_name):
    if table_name not in TABLES:
        raise KeyError(f"unknown table: {table_name}")
    return TABLES[table_name]


def load_table(table_name):
    path = table_path(table_name)
    path.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(path):
        if not path.exists():
            path.write_text("[]", encoding="utf-8")
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            return []
        return json.loads(text)


def save_table(table_name, rows):
    path = table_path(table_name)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
    with file_lock(path):
        fd, tmp_name = tempfile.mkstemp(prefix=path.name, suffix=".tmp", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
                tmp_file.write(payload)
            os.replace(tmp_name, path)
        finally:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)


def upsert_row(table_name, key_name, row):
    rows = load_table(table_name)
    now = now_ts()
    row.setdefault("created_at", now)
    row["updated_at"] = now
    replaced = False
    for idx, current in enumerate(rows):
        if current.get(key_name) == row.get(key_name):
            merged = dict(current)
            merged.update(row)
            rows[idx] = merged
            replaced = True
            break
    if not replaced:
        rows.append(row)
    save_table(table_name, rows)
    return row


def find_one(table_name, key_name, key_value):
    for row in load_table(table_name):
        if row.get(key_name) == key_value:
            return row
    return None


def update_where(table_name, predicate, updater):
    rows = load_table(table_name)
    changed = 0
    for row in rows:
        if predicate(row):
            updater(row)
            row["updated_at"] = now_ts()
            changed += 1
    save_table(table_name, rows)
    return changed


def load_schema(table_name):
    schema_path = SCHEMA_DIR / f"{table_name}.schema.json"
    if not schema_path.exists():
        return None
    return json.loads(schema_path.read_text(encoding="utf-8"))


def validate_type(value, expected_type):
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "number":
        return isinstance(value, (int, float))
    if expected_type == "boolean":
        return isinstance(value, bool)
    if expected_type == "array":
        return isinstance(value, list)
    if expected_type == "object":
        return isinstance(value, dict)
    return True


def validate_table(table_name):
    rows = load_table(table_name)
    schema = load_schema(table_name)
    errors = []
    if schema is None:
        return errors
    if not isinstance(rows, list):
        return [f"{table_name}: table root must be an array"]
    item_schema = schema.get("items", {})
    required = item_schema.get("required", [])
    properties = item_schema.get("properties", {})
    for idx, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append(f"{table_name}[{idx}]: row must be object")
            continue
        for field in required:
            if field not in row:
                errors.append(f"{table_name}[{idx}]: missing required field {field}")
        for field, expected in properties.items():
            if field in row and not validate_type(row[field], expected):
                errors.append(f"{table_name}[{idx}].{field}: expected {expected}")
    return errors


def validate_all_tables():
    errors = []
    for table_name in TABLES:
        errors.extend(validate_table(table_name))
    return errors
