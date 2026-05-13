import json
import shutil
import subprocess
import uuid
from pathlib import Path

from tools.table_store import load_table, now_ts, save_table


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


def record_stage_report(agent, stage, status, report_path_value="", module_id="", version="", artifact_path="", summary="", detail=None):
    now = now_ts()
    row = {
        "report_id": str(uuid.uuid4())[:8],
        "module_id": module_id,
        "agent": agent,
        "stage": stage,
        "status": status,
        "version": version,
        "report_path": report_path_value,
        "artifact_path": artifact_path,
        "summary": summary,
        "detail": detail or {},
        "created_at": now,
        "updated_at": now,
    }
    rows = load_table("stage_report_table")
    rows.append(row)
    save_table("stage_report_table", rows)
    return row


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
    result = write_report("unity_project_reports", project_path.name, result)
    record_stage_report(
        "unity",
        "project_prepare",
        "passed",
        report_path_value=result.get("report_path", ""),
        artifact_path=str(project_path),
        summary="Unity project created from NexusLite template",
        detail=result,
    )
    return result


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
    result = write_report("unity_project_reports", f"{project_path.name}_package_link", result)
    record_stage_report(
        "unity",
        "project_prepare",
        "passed",
        report_path_value=result.get("report_path", ""),
        artifact_path=str(manifest_path),
        summary="Unity flow package linked",
        detail=result,
    )
    return result


def verify_unity_project(project_path=None, config_path=None):
    config = load_unity_config(config_path)
    project_path = Path(project_path or config.get("unity_project_path", "")).expanduser()
    if not project_path.is_absolute():
        project_path = ROOT / project_path
    project_path = project_path.resolve()

    package_path = Path(config.get("flow_package_path") or DEFAULT_FLOW_PACKAGE).expanduser()
    if not package_path.is_absolute():
        package_path = ROOT / package_path
    package_path = package_path.resolve()

    executable = Path(config.get("unity_executable", "")).expanduser()
    manifest_path = project_path / "Packages" / "manifest.json"
    required_dirs = [
        project_path / "Assets" / "Game" / "Business",
        project_path / "Assets" / "Game" / "UI",
        project_path / "Assets" / "Game" / "Art",
        project_path / "Assets" / "Game" / "Config",
        project_path / "Assets" / "Game" / "Generated",
    ]
    errors = []
    if not project_path.exists():
        errors.append(f"project path missing: {project_path}")
    if not executable.exists():
        errors.append(f"unity executable missing: {executable}")
    if not package_path.exists():
        errors.append(f"flow package missing: {package_path}")
    if not manifest_path.exists():
        errors.append(f"manifest missing: {manifest_path}")
    for required_dir in required_dirs:
        if not required_dir.exists():
            errors.append(f"required Unity directory missing: {required_dir}")

    manifest_dependency = ""
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest_dependency = manifest.get("dependencies", {}).get("com.nexuslite.workflow", "")
        if "com.nexuslite.workflow" not in manifest.get("dependencies", {}):
            errors.append("manifest missing com.nexuslite.workflow dependency")

    result = {
        "ok": not errors,
        "project_path": str(project_path),
        "unity_executable": str(executable),
        "flow_package_path": str(package_path),
        "manifest_path": str(manifest_path),
        "manifest_dependency": manifest_dependency,
        "errors": errors,
    }
    result = write_report("unity_project_reports", f"{project_path.name}_verify", result)
    record_stage_report(
        "unity",
        "project_prepare",
        "passed" if result.get("ok") else "failed",
        report_path_value=result.get("report_path", ""),
        artifact_path=str(project_path),
        summary="Unity project verification " + ("passed" if result.get("ok") else "failed"),
        detail=result,
    )
    return result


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
        result = write_report("unity_sync_reports", module_id, result)
        record_stage_report("unity", "module_integrate", "failed", result.get("report_path", ""), module_id, summary=result["reason"], detail=result)
        return result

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
    result = write_report("unity_sync_reports", module_id, result)
    record_stage_report(
        "unity",
        "module_integrate",
        "passed",
        report_path_value=result.get("report_path", ""),
        module_id=module_id,
        summary=f"Unity sync copied {len(copied)} files",
        detail=result,
    )
    return result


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
    if method:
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
        result = write_report("unity_check_reports", f"{module_id}_{mode}", result)
        record_stage_report("unity", "runtime_verify", "failed", result.get("report_path", ""), module_id, summary=result["reason"], detail=result)
        return result
    if not executable.exists():
        result = {
            "ok": False,
            "module_id": module_id,
            "mode": mode,
            "reason": "unity executable does not exist",
            "unity_executable": str(executable),
        }
        result = write_report("unity_check_reports", f"{module_id}_{mode}", result)
        record_stage_report("unity", "runtime_verify", "failed", result.get("report_path", ""), module_id, summary=result["reason"], detail=result)
        return result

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
    result = write_report("unity_check_reports", f"{module_id}_{mode}", result)
    record_stage_report(
        "unity",
        "runtime_verify" if mode in {"compile", "editmode", "playmode", "qa"} else "module_integrate",
        "passed" if result.get("ok") else "failed",
        report_path_value=result.get("report_path", ""),
        module_id=module_id,
        summary=f"Unity {mode} returned {completed.returncode}",
        detail={"mode": mode, "returncode": completed.returncode, "log_path": result.get("log_path", "")},
    )
    return result


def build_prefabs(module_id, config_path=None):
    return run_unity_check(
        module_id,
        mode="prefab_build",
        config_path=config_path,
        execute_method="NexusLite.Workflow.Editor.PrefabBuilder.NexusLitePrefabBuilder.BuildAll",
    )


def check_prefabs(module_id, config_path=None):
    return run_unity_check(
        module_id,
        mode="prefab_check",
        config_path=config_path,
        execute_method="NexusLite.Workflow.Editor.PrefabChecker.NexusLitePrefabChecker.CheckAll",
    )


def build_bootstrap_scene(module_id, config_path=None):
    return run_unity_check(
        module_id,
        mode="bootstrap_build",
        config_path=config_path,
        execute_method="NexusLite.Workflow.Editor.Bootstrap.NexusLiteBootstrapSceneBuilder.Build",
    )


def run_unity_qa(module_id, config_path=None):
    return run_unity_check(
        module_id,
        mode="qa",
        config_path=config_path,
        execute_method="NexusLite.Workflow.Editor.QA.NexusLiteQaRunner.RunAll",
    )


def _validate_json_value(value, expected_type):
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


def validate_spec_file(path, schema_name):
    schema_path = ROOT / "schemas" / schema_name
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    data = json.loads(path.read_text(encoding="utf-8"))
    errors = []
    if schema.get("type") == "object" and not isinstance(data, dict):
        errors.append(f"{path}: root must be object")
        return errors
    for field in schema.get("required", []):
        if field not in data:
            errors.append(f"{path}: missing required field {field}")
    for field, expected_type in schema.get("properties", {}).items():
        if field in data and not _validate_json_value(data[field], expected_type):
            errors.append(f"{path}.{field}: expected {expected_type}")
    return errors


def validate_unity_specs(module_id):
    ui_root = ROOT / "src" / "unity_client" / module_id / "UI"
    qa_root = ROOT / "tasks" / "unity_test_specs" / module_id
    errors = []
    checked = []
    if ui_root.exists():
        for path in sorted(ui_root.rglob("*.ui.json")):
            checked.append(str(path))
            errors.extend(validate_spec_file(path, "unity_ui_spec.schema.json"))
    if qa_root.exists():
        for path in sorted(qa_root.rglob("*.ui_test.json")):
            checked.append(str(path))
            errors.extend(validate_spec_file(path, "unity_qa_spec.schema.json"))
    result = {
        "ok": not errors,
        "module_id": module_id,
        "checked_count": len(checked),
        "checked_files": checked,
        "errors": errors,
    }
    result = write_report("unity_spec_reports", module_id, result)
    record_stage_report(
        "unity",
        "module_integrate",
        "passed" if result.get("ok") else "failed",
        report_path_value=result.get("report_path", ""),
        module_id=module_id,
        summary=f"Unity spec validation checked {len(checked)} files",
        detail=result,
    )
    return result
