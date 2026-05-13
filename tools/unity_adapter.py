import json
import shutil
import subprocess
from pathlib import Path

from tools.table_store import now_ts


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "unity_project.json"


def _rel_workspace(path):
    return str(Path(path).resolve().relative_to(ROOT.resolve()))


def load_unity_config(config_path=None):
    path = Path(config_path) if config_path else DEFAULT_CONFIG
    if not path.is_absolute():
        path = ROOT / path
    if not path.exists():
        raise SystemExit(f"unity config not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def unity_project_path(config):
    project_path = Path(config.get("unity_project_path", "")).expanduser()
    if not project_path.is_absolute():
        project_path = ROOT / project_path
    return project_path.resolve()


def report_path(kind, module_id):
    path = ROOT / "tasks" / kind / f"{module_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def write_report(kind, module_id, payload):
    payload["created_at"] = now_ts()
    path = report_path(kind, module_id)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    payload["report_path"] = _rel_workspace(path)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def resolve_source(pattern, module_id):
    raw_path = pattern.format(module_id=module_id)
    source = Path(raw_path)
    if not source.is_absolute():
        source = ROOT / source
    return source.resolve()


def resolve_target_root(config, target_key, module_id):
    if target_key not in config:
        raise SystemExit(f"unity config missing target key: {target_key}")
    project_path = unity_project_path(config)
    target_root = project_path / config[target_key] / module_id
    return target_root.resolve()


def ensure_target_allowed(config, target):
    project_path = unity_project_path(config)
    try:
        relative = target.resolve().relative_to(project_path)
    except ValueError as exc:
        raise SystemExit(f"target must stay inside Unity project: {target}") from exc

    protected_paths = [Path(item) for item in config.get("protected_paths", [])]
    for protected in protected_paths:
        if relative == protected or protected in relative.parents:
            raise SystemExit(f"target is inside protected Unity path: {relative}")


def copy_source_to_target(source, target_root):
    copied = []
    if source.is_file():
        target = target_root / source.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        copied.append(str(target))
        return copied

    for item in sorted(source.rglob("*")):
        if not item.is_file():
            continue
        target = target_root / item.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)
        copied.append(str(target))
    return copied


def sync_unity_module(module_id, config_path=None):
    config = load_unity_config(config_path)
    project_path = unity_project_path(config)
    if not project_path.exists():
        result = {
            "ok": False,
            "module_id": module_id,
            "reason": "unity project path does not exist",
            "unity_project_path": str(project_path),
        }
        return write_report("unity_sync_reports", module_id, result)

    copied = []
    skipped = []
    for mapping in config.get("sync_mappings", []):
        source = resolve_source(mapping["source"], module_id)
        target_root = resolve_target_root(config, mapping["target_key"], module_id)
        ensure_target_allowed(config, target_root)
        if not source.exists():
            skipped.append({"source": str(source), "reason": "missing"})
            continue
        copied.extend(copy_source_to_target(source, target_root))

    result = {
        "ok": True,
        "module_id": module_id,
        "unity_project_path": str(project_path),
        "copied_count": len(copied),
        "copied_files": copied,
        "skipped": skipped,
    }
    return write_report("unity_sync_reports", module_id, result)


def unity_command(config, mode, log_path, execute_method=None):
    executable = Path(config.get("unity_executable", "")).expanduser()
    project_path = unity_project_path(config)
    command = [
        str(executable),
        "-batchmode",
        "-quit",
        "-projectPath",
        str(project_path),
        "-logFile",
        str(log_path),
    ]
    method = execute_method or config.get("compile_check_method", "")
    if mode == "compile" and method:
        command.extend(["-executeMethod", method])
    elif mode == "editmode":
        command.extend(["-runTests", "-testPlatform", "EditMode"])
    elif mode == "playmode":
        command.extend(["-runTests", "-testPlatform", "PlayMode"])
    return command


def run_unity_check(module_id, mode="compile", config_path=None, execute_method=None):
    config = load_unity_config(config_path)
    project_path = unity_project_path(config)
    executable = Path(config.get("unity_executable", "")).expanduser()
    if not project_path.exists():
        result = {
            "ok": False,
            "module_id": module_id,
            "mode": mode,
            "reason": "unity project path does not exist",
            "unity_project_path": str(project_path),
        }
        return write_report("unity_check_reports", f"{module_id}_{mode}", result)
    if not executable.exists():
        result = {
            "ok": False,
            "module_id": module_id,
            "mode": mode,
            "reason": "unity executable does not exist",
            "unity_executable": str(executable),
        }
        return write_report("unity_check_reports", f"{module_id}_{mode}", result)

    log_path = ROOT / "tasks" / "unity_check_reports" / f"{module_id}_{mode}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    command = unity_command(config, mode, log_path, execute_method=execute_method)
    completed = subprocess.run(command, check=False, text=True, capture_output=True)
    result = {
        "ok": completed.returncode == 0,
        "module_id": module_id,
        "mode": mode,
        "returncode": completed.returncode,
        "command": command,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
        "log_path": _rel_workspace(log_path),
    }
    return write_report("unity_check_reports", f"{module_id}_{mode}", result)
