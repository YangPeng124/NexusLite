import json
import shutil
import subprocess
from pathlib import Path

from tools.table_store import now_ts


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "unity_project.json"
DEFAULT_TEMPLATE = ROOT / "unity" / "template_project"
DEFAULT_FLOW_PACKAGE = ROOT / "unity" / "flow_package"


def _rel_workspace(path):
    return str(Path(path).resolve().relative_to(ROOT.resolve()))


def load_unity_config(config_path=None):
    path = Path(config_path) if config_path else DEFAULT_CONFIG
    if not path.is_absolute():
        path = ROOT / path
    if not path.exists():
        raise SystemExit(f"unity config not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def save_unity_config(config, config_path=None):
    path = Path(config_path) if config_path else DEFAULT_CONFIG
    if not path.is_absolute():
        path = ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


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


def update_manifest_package(project_path, package_path=None):
    project_path = Path(project_path).expanduser().resolve()
    package_path = Path(package_path or DEFAULT_FLOW_PACKAGE).expanduser().resolve()
    manifest_path = project_path / "Packages" / "manifest.json"
    if not manifest_path.exists():
        raise SystemExit(f"Unity manifest not found: {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    dependencies = manifest.setdefault("dependencies", {})
    dependencies["com.nexuslite.workflow"] = f"file:{package_path.as_posix()}"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest_path


def create_project_from_template(project_path, template_path=None, package_path=None, force=False, update_config=True, config_path=None):
    config = load_unity_config(config_path)
    project_path = Path(project_path).expanduser().resolve()
    template_path = Path(template_path or config.get("template_project_path") or DEFAULT_TEMPLATE).expanduser()
    package_path = Path(package_path or config.get("flow_package_path") or DEFAULT_FLOW_PACKAGE).expanduser()
    if not template_path.is_absolute():
        template_path = ROOT / template_path
    if not package_path.is_absolute():
        package_path = ROOT / package_path
    template_path = template_path.resolve()
    package_path = package_path.resolve()
    if not template_path.exists():
        raise SystemExit(f"Unity template project not found: {template_path}")
    if project_path.exists() and any(project_path.iterdir()) and not force:
        raise SystemExit(f"target project path is not empty: {project_path}; use --force to overwrite template files")

    project_path.mkdir(parents=True, exist_ok=True)
    shutil.copytree(template_path, project_path, dirs_exist_ok=True)
    manifest_path = update_manifest_package(project_path, package_path=package_path)

    config_updated = False
    if update_config:
        config["unity_project_path"] = str(project_path)
        save_unity_config(config, config_path=config_path)
        config_updated = True

    result = {
        "ok": True,
        "project_path": str(project_path),
        "template_path": str(template_path),
        "flow_package_path": str(package_path),
        "manifest_path": str(manifest_path),
        "config_updated": config_updated,
    }
    return write_report("unity_project_reports", project_path.name, result)


def link_flow_package(project_path, package_path=None):
    project_path = Path(project_path).expanduser().resolve()
    if not project_path.exists():
        raise SystemExit(f"Unity project not found: {project_path}")
    manifest_path = update_manifest_package(project_path, package_path=package_path)
    result = {
        "ok": True,
        "project_path": str(project_path),
        "flow_package_path": str(Path(package_path or DEFAULT_FLOW_PACKAGE).expanduser().resolve()),
        "manifest_path": str(manifest_path),
    }
    return write_report("unity_project_reports", f"{project_path.name}_package_link", result)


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
