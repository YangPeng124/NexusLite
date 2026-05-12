import json
import os
import tempfile
import time
import uuid
from contextlib import contextmanager
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TASK_DIR = ROOT / "tasks"
LOCK_FILE = TASK_DIR / "module_lock.json"
BUG_FILE = TASK_DIR / "bug_table.json"
FOLLOW_UP_FILE = TASK_DIR / "follow_up_table.json"
EVENT_FILE = TASK_DIR / "workflow_event_log.json"


@contextmanager
def table_lock(file_path):
    import fcntl

    lock_path = Path(str(file_path) + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("w", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def resolve_path(file_path):
    path = Path(file_path)
    if not path.is_absolute():
        path = ROOT / path
    return path


def load_json(file_path, default=None):
    if default is None:
        default = []
    path = resolve_path(file_path)
    with table_lock(path):
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(default, ensure_ascii=False, indent=2), encoding="utf-8")
            return default
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return default


def save_json(file_path, data):
    path = resolve_path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    with table_lock(path):
        fd, tmp_name = tempfile.mkstemp(prefix=path.name, suffix=".tmp", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
                tmp_file.write(payload)
            os.replace(tmp_name, path)
        finally:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
    return True


def now_ts():
    return int(time.time())


def event(module_id, event_type, detail=None):
    rows = load_json(EVENT_FILE)
    rows.append(
        {
            "event_id": str(uuid.uuid4())[:8],
            "module_id": module_id,
            "event_type": event_type,
            "detail": detail or {},
            "time": now_ts(),
        }
    )
    save_json(EVENT_FILE, rows)


def clean_stale_locks(timeout=1800):
    locks = load_json(LOCK_FILE)
    current = time.time()
    new_locks = [
        item
        for item in locks
        if item.get("locked", False) and current - item.get("time", 0) < timeout
    ]
    save_json(LOCK_FILE, new_locks)


def lock_module(module_id, owner="scheduler", task_id=""):
    clean_stale_locks()
    locks = load_json(LOCK_FILE)
    for item in locks:
        if item.get("module_id") == module_id and item.get("locked"):
            return False
    locks.append(
        {
            "module_id": module_id,
            "locked": True,
            "owner": owner,
            "task_id": task_id,
            "time": time.time(),
        }
    )
    save_json(LOCK_FILE, locks)
    event(module_id, "module_locked", {"owner": owner, "task_id": task_id})
    return True


def unlock_module(module_id, owner=None):
    locks = load_json(LOCK_FILE)
    new_locks = []
    removed = False
    for item in locks:
        if item.get("module_id") != module_id:
            new_locks.append(item)
            continue
        if owner and item.get("owner") != owner:
            new_locks.append(item)
            continue
        removed = True
    save_json(LOCK_FILE, new_locks)
    if removed:
        event(module_id, "module_unlocked", {"owner": owner or "*"})
    return removed


def update_module_status(module_id, status):
    task_data = load_json("tasks/module_task_table.json")
    changed = False
    for task in task_data:
        if task.get("module_id") == module_id:
            task["current_status"] = status
            task["updated_at"] = now_ts()
            changed = True
    save_json("tasks/module_task_table.json", task_data)
    if changed:
        event(module_id, "status_changed", {"status": status})
    return changed


def get_module(module_id):
    for task in load_json("tasks/module_task_table.json"):
        if task.get("module_id") == module_id:
            return task
    return None


def check_review_result(module_id):
    review_data = [item for item in load_json("tasks/review_table.json") if item.get("module_id") == module_id]
    required_agents = {"client", "art", "qa", "server"}
    by_agent = {item.get("agent"): item for item in review_data if item.get("agent") in required_agents}
    missing = sorted(required_agents - set(by_agent.keys()))
    reject_reason = [
        item.get("comment", "")
        for item in by_agent.values()
        if item.get("review_status") == "驳回"
    ]
    conditional_list = [
        item.get("comment", "")
        for item in by_agent.values()
        if item.get("review_status") == "部分通过-需整改"
    ]
    if reject_reason:
        return {"status": "驳回", "missing": missing, "reject_reason": reject_reason, "conditional_list": conditional_list}
    if missing:
        return {"status": "待评审", "missing": missing, "reject_reason": [], "conditional_list": conditional_list}
    if conditional_list:
        return {"status": "部分通过", "missing": [], "reject_reason": [], "conditional_list": conditional_list}
    return {"status": "通过", "missing": [], "reject_reason": [], "conditional_list": []}


def check_asset_with_dependency(module_id):
    asset_data = load_json("tasks/asset_status_table.json")
    target_list = [x for x in asset_data if x.get("module_id") == module_id]
    hard_delay = False
    soft_delay = False
    for asset in target_list:
        if asset.get("status") != "已交付":
            if asset.get("dependency_level") == "hard":
                hard_delay = True
            else:
                soft_delay = True
    return {
        "all_finish": not hard_delay and not soft_delay,
        "can_linkage": not hard_delay,
        "can_archive": not hard_delay and not soft_delay,
        "hard_delay": hard_delay,
        "soft_delay": soft_delay,
    }


def exception_handler(module_id, skill_name, error_info):
    strategy = "挂起"
    next_step = ""
    if "asset" in skill_name:
        strategy = "降级-允许占位资源"
        next_step = "继续开发"
    elif "linkage" in skill_name:
        strategy = "回退-创建Bug单"
        next_step = "等待修复"
        create_bug(module_id, f"联调异常：{error_info}", "server", "serious")
    elif "review" in skill_name:
        strategy = "超时自动通过"
        next_step = "进入开发"

    log_list = load_json("tasks/exception_log.json")
    log = {
        "module_id": module_id,
        "skill": skill_name,
        "error": error_info,
        "strategy": strategy,
        "next_step": next_step,
        "time": now_ts(),
    }
    log_list.append(log)
    save_json("tasks/exception_log.json", log_list)
    event(module_id, "exception", log)
    return {"strategy": strategy, "next_step": next_step, "module_id": module_id}


def create_bug(module_id, desc, assigned_agent, severity="normal"):
    bugs = load_json(BUG_FILE)
    bug_id = str(uuid.uuid4())[:8]
    bug = {
        "bug_id": bug_id,
        "module_id": module_id,
        "description": desc,
        "source": "auto",
        "assigned_agent": assigned_agent,
        "severity": severity,
        "status": "new",
        "create_time": now_ts(),
        "updated_at": now_ts(),
    }
    bugs.append(bug)
    save_json(BUG_FILE, bugs)
    event(module_id, "bug_created", bug)
    return bug_id


def create_follow_up(module_id, desc, owner, deadline_ts):
    rows = load_json(FOLLOW_UP_FILE)
    follow_id = str(uuid.uuid4())[:8]
    item = {
        "follow_id": follow_id,
        "module_id": module_id,
        "item_description": desc,
        "owner": owner,
        "deadline": deadline_ts,
        "status": "pending",
        "confirmed_by": "",
        "created_at": now_ts(),
        "updated_at": now_ts(),
    }
    rows.append(item)
    save_json(FOLLOW_UP_FILE, rows)
    event(module_id, "follow_up_created", item)
    return follow_id


def confirm_fix(follow_id, confirmed_by):
    rows = load_json(FOLLOW_UP_FILE)
    changed = False
    module_id = ""
    for item in rows:
        if item.get("follow_id") == follow_id:
            item["status"] = "done"
            item["confirmed_by"] = confirmed_by
            item["updated_at"] = now_ts()
            module_id = item.get("module_id", "")
            changed = True
            break
    save_json(FOLLOW_UP_FILE, rows)
    if changed:
        event(module_id, "follow_up_done", {"follow_id": follow_id, "confirmed_by": confirmed_by})
    return changed


def set_module_archived_version(module_id, version):
    tasks = load_json("tasks/module_task_table.json")
    changed = False
    for item in tasks:
        if item.get("module_id") == module_id:
            item["last_archived_version"] = version
            item["current_status"] = "archived"
            item["updated_at"] = now_ts()
            changed = True
    save_json("tasks/module_task_table.json", tasks)
    if changed:
        event(module_id, "module_archived", {"version": version})
    return changed


def get_last_archived_version(module_id):
    tasks = load_json("tasks/module_task_table.json")
    for item in tasks:
        if item.get("module_id") == module_id:
            return item.get("last_archived_version", "v0")
    return "v0"
