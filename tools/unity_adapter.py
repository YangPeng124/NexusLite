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
UNITY_PROJECT_RECORD_ID = "default_unity_project"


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


def project_path_from_name(project_name):
    if not project_name:
        return None
    if any(sep in project_name for sep in ("/", "\\")) or project_name in {".", ".."}:
        raise SystemExit(f"invalid Unity project name: {project_name}")
    return (ROOT.parent / project_name).resolve()


def get_unity_project_record():
    for row in load_table("project_table"):
        if row.get("project_id") == UNITY_PROJECT_RECORD_ID:
            return row
    return None


def upsert_unity_project_record(row):
    rows = load_table("project_table")
    now = now_ts()
    row.setdefault("project_id", UNITY_PROJECT_RECORD_ID)
    row.setdefault("name", "unity_project")
    row.setdefault("type", "unity")
    row.setdefault("created_at", now)
    row["updated_at"] = now
    replaced = False
    for idx, current in enumerate(rows):
        if current.get("project_id") == row["project_id"]:
            merged = dict(current)
            merged.update(row)
            rows[idx] = merged
            replaced = True
            break
    if not replaced:
        rows.append(row)
    save_table("project_table", rows)
    return row


def resolve_unity_project_path(config, project_path=None, project_name=None, use_record=True):
    if project_name:
        return project_path_from_name(project_name)
    raw_project_path = project_path or config.get("unity_project_path", "")
    if not raw_project_path and use_record:
        record = get_unity_project_record()
        raw_project_path = record.get("project_path", "") if record else ""
    if not raw_project_path:
        return None
    project_path = Path(raw_project_path).expanduser()
    if not project_path.is_absolute():
        project_path = ROOT / project_path
    return project_path.resolve()


def unity_project_path(config):
    project_path = resolve_unity_project_path(config)
    if project_path is None:
        raise SystemExit("Unity project is not configured; provide a project name or project path first")
    return project_path


def resolve_template_path(config, template_path=None):
    path = Path(template_path or config.get("template_project_path") or DEFAULT_TEMPLATE).expanduser()
    if not path.is_absolute():
        path = ROOT / path
    return path.resolve()


def resolve_package_path(config, package_path=None):
    path = Path(package_path or config.get("flow_package_path") or DEFAULT_FLOW_PACKAGE).expanduser()
    if not path.is_absolute():
        path = ROOT / path
    return path.resolve()


def required_unity_dirs(config, project_path):
    return [
        project_path / config.get("client_output_root", "Assets/Game/Business"),
        project_path / config.get("ui_output_root", "Assets/Game/UI"),
        project_path / config.get("art_output_root", "Assets/Game/Art"),
        project_path / config.get("config_output_root", "Assets/Game/Config"),
        project_path / config.get("proto_output_root", "Assets/Game/Generated/Proto"),
        project_path / config.get("test_output_root", "Assets/Game/Tests"),
    ]


def ensure_unity_project_dirs(config, project_path):
    created = []
    for directory in required_unity_dirs(config, project_path):
        if not directory.exists():
            directory.mkdir(parents=True, exist_ok=True)
            created.append(str(directory))
    return created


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
    template_path = resolve_template_path(config, template_path=template_path)
    package_path = resolve_package_path(config, package_path=package_path)
    if not template_path.exists():
        raise SystemExit(f"Unity template project not found: {template_path}")
    if project_path.exists() and any(project_path.iterdir()) and not force:
        raise SystemExit(f"target project path is not empty: {project_path}; use --force to overwrite template files")

    project_path.mkdir(parents=True, exist_ok=True)
    shutil.copytree(template_path, project_path, dirs_exist_ok=True)
    manifest_path = update_manifest_package(project_path, package_path=package_path)
    created_dirs = ensure_unity_project_dirs(config, project_path)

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
        "created_dirs": created_dirs,
        "config_updated": config_updated,
    }
    upsert_unity_project_record(
        {
            "name": project_path.name,
            "status": "created",
            "project_path": str(project_path),
            "template_path": str(template_path),
            "flow_package_path": str(package_path),
            "manifest_path": str(manifest_path),
            "initialized": True,
            "manifest_linked": True,
            "verified": False,
        }
    )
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
    upsert_unity_project_record(
        {
            "name": project_path.name,
            "status": "linked",
            "project_path": str(project_path),
            "flow_package_path": str(Path(package_path or DEFAULT_FLOW_PACKAGE).expanduser().resolve()),
            "manifest_path": str(manifest_path),
            "initialized": True,
            "manifest_linked": True,
        }
    )
    return result


def verify_unity_project(project_path=None, config_path=None):
    config = load_unity_config(config_path)
    project_path = resolve_unity_project_path(config, project_path=project_path)
    if project_path is None:
        result = {
            "ok": False,
            "needs_project_name": True,
            "reason": "Unity project is not configured",
            "errors": ["Unity project is not configured; ask Owner for a Unity project name"],
        }
        result = write_report("unity_project_reports", "unity_project_unconfigured_verify", result)
        record_stage_report(
            "unity",
            "project_prepare",
            "blocked",
            report_path_value=result.get("report_path", ""),
            summary=result["reason"],
            detail=result,
        )
        upsert_unity_project_record(
            {
                "name": "unity_project",
                "status": "needs_project_name",
                "initialized": False,
                "manifest_linked": False,
                "verified": False,
                "errors": result["errors"],
            }
        )
        return result
    package_path = resolve_package_path(config)

    executable = Path(config.get("unity_executable", "")).expanduser()
    manifest_path = project_path / "Packages" / "manifest.json"
    required_dirs = required_unity_dirs(config, project_path)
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
    upsert_unity_project_record(
        {
            "name": project_path.name,
            "status": "verified" if result.get("ok") else "verify_failed",
            "project_path": str(project_path),
            "flow_package_path": str(package_path),
            "manifest_path": str(manifest_path),
            "initialized": project_path.exists(),
            "manifest_linked": bool(manifest_dependency),
            "verified": result.get("ok"),
            "errors": errors,
        }
    )
    return result


def ensure_unity_project(project_path=None, project_name=None, config_path=None, force=False):
    config = load_unity_config(config_path)
    target_path = resolve_unity_project_path(config, project_path=project_path, project_name=project_name)
    if target_path is None:
        result = {
            "ok": False,
            "needs_project_name": True,
            "reason": "Unity project is not configured",
            "message": "Ask Owner for a Unity project name before creating the first Unity project.",
            "errors": ["Unity project name required"],
        }
        result = write_report("unity_project_reports", "unity_project_unconfigured_ensure", result)
        record_stage_report(
            "unity",
            "project_prepare",
            "blocked",
            report_path_value=result.get("report_path", ""),
            summary=result["reason"],
            detail=result,
        )
        upsert_unity_project_record(
            {
                "name": "unity_project",
                "status": "needs_project_name",
                "initialized": False,
                "manifest_linked": False,
                "verified": False,
                "last_ensure_report_path": result.get("report_path", ""),
                "errors": result["errors"],
            }
        )
        return result
    template_path = resolve_template_path(config)
    package_path = resolve_package_path(config)
    actions = []

    if not template_path.exists():
        raise SystemExit(f"Unity template project not found: {template_path}")
    if not package_path.exists():
        raise SystemExit(f"Unity flow package not found: {package_path}")

    manifest_path = target_path / "Packages" / "manifest.json"
    should_create = force or not target_path.exists() or not manifest_path.exists()
    if should_create:
        create_project_from_template(
            target_path,
            template_path=str(template_path),
            package_path=str(package_path),
            force=force,
            update_config=True,
            config_path=config_path,
        )
        actions.append("created_project")
        config = load_unity_config(config_path)
    else:
        linked_manifest = update_manifest_package(target_path, package_path=package_path)
        actions.append("linked_package")
        created_dirs = ensure_unity_project_dirs(config, target_path)
        if created_dirs:
            actions.append("created_required_dirs")
        config["unity_project_path"] = str(target_path)
        save_unity_config(config, config_path=config_path)
        upsert_unity_project_record(
            {
                "name": target_path.name,
                "status": "ensured",
                "project_path": str(target_path),
                "template_path": str(template_path),
                "flow_package_path": str(package_path),
                "manifest_path": str(linked_manifest),
                "initialized": True,
                "manifest_linked": True,
            }
        )

    verify = verify_unity_project(project_path=str(target_path), config_path=config_path)
    result = {
        "ok": verify.get("ok", False),
        "project_id": UNITY_PROJECT_RECORD_ID,
        "project_path": str(target_path),
        "template_path": str(template_path),
        "flow_package_path": str(package_path),
        "actions": actions,
        "verify": verify,
        "errors": verify.get("errors", []),
    }
    result = write_report("unity_project_reports", f"{target_path.name}_ensure", result)
    record_stage_report(
        "unity",
        "project_prepare",
        "passed" if result.get("ok") else "failed",
        report_path_value=result.get("report_path", ""),
        artifact_path=str(target_path),
        summary="Unity project ensure " + ("passed" if result.get("ok") else "failed"),
        detail={"actions": actions, "errors": result.get("errors", [])},
    )
    upsert_unity_project_record(
        {
            "name": target_path.name,
            "status": "ready" if result.get("ok") else "blocked",
            "project_path": str(target_path),
            "template_path": str(template_path),
            "flow_package_path": str(package_path),
            "manifest_path": str(target_path / "Packages" / "manifest.json"),
            "initialized": target_path.exists(),
            "manifest_linked": bool(verify.get("manifest_dependency")),
            "verified": result.get("ok"),
            "last_ensure_report_path": result.get("report_path", ""),
            "errors": result.get("errors", []),
        }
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


def sprite_meta_template(guid):
    return f"""fileFormatVersion: 2
guid: {guid}
TextureImporter:
  internalIDToNameTable: []
  externalObjects: {{}}
  serializedVersion: 13
  mipmaps:
    mipMapMode: 0
    enableMipMap: 0
    sRGBTexture: 1
    linearTexture: 0
    fadeOut: 0
    borderMipMap: 0
    mipMapsPreserveCoverage: 0
    alphaTestReferenceValue: 0.5
    mipMapFadeDistanceStart: 1
    mipMapFadeDistanceEnd: 3
  bumpmap:
    convertToNormalMap: 0
    externalNormalMap: 0
    heightScale: 0.25
    normalMapFilter: 0
    flipGreenChannel: 0
  isReadable: 0
  streamingMipmaps: 0
  streamingMipmapsPriority: 0
  vTOnly: 0
  ignoreMipmapLimit: 0
  grayScaleToAlpha: 0
  generateCubemap: 6
  cubemapConvolution: 0
  seamlessCubemap: 0
  textureFormat: 1
  maxTextureSize: 2048
  textureSettings:
    serializedVersion: 2
    filterMode: 1
    aniso: 1
    mipBias: 0
    wrapU: 1
    wrapV: 1
    wrapW: 1
  nPOTScale: 0
  lightmap: 0
  compressionQuality: 50
  spriteMode: 1
  spriteExtrude: 1
  spriteMeshType: 1
  alignment: 0
  spritePivot: {{x: 0.5, y: 0.5}}
  spritePixelsToUnits: 100
  spriteBorder: {{x: 0, y: 0, z: 0, w: 0}}
  spriteGenerateFallbackPhysicsShape: 1
  alphaUsage: 1
  alphaIsTransparency: 1
  spriteTessellationDetail: -1
  textureType: 8
  textureShape: 1
  singleChannelComponent: 0
  spriteSheet:
    serializedVersion: 2
    sprites: []
    outline: []
    customData: 
    physicsShape: []
    bones: []
    spriteID: {uuid.uuid4().hex[:24]}0000000000000000
    internalID: 0
    vertices: []
    indices: 
    edges: []
    weights: []
    secondaryTextures: []
    spriteCustomMetadata:
      entries: []
    nameFileIdTable: {{}}
  mipmapLimitGroupName: 
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""


def ensure_sprite_meta(png_path):
    meta_path = Path(str(png_path) + ".meta")
    if not meta_path.exists():
        meta_path.write_text(sprite_meta_template(uuid.uuid4().hex), encoding="utf-8")
        return {"path": str(meta_path), "action": "created"}

    text = meta_path.read_text(encoding="utf-8")
    updated = text
    replacements = {
        "enableMipMap: 1": "enableMipMap: 0",
        "nPOTScale: 1": "nPOTScale: 0",
        "spriteMode: 0": "spriteMode: 1",
        "alphaIsTransparency: 0": "alphaIsTransparency: 1",
        "textureType: 0": "textureType: 8",
    }
    for old, new in replacements.items():
        updated = updated.replace(old, new)
    if updated != text:
        meta_path.write_text(updated, encoding="utf-8")
        return {"path": str(meta_path), "action": "updated"}
    return {"path": str(meta_path), "action": "unchanged"}


def ensure_copied_art_pngs_are_sprites(config, copied):
    project_path = unity_project_path(config)
    art_root = (project_path / config.get("art_output_root", "Assets/Game/Art")).resolve()
    ensured = []
    for item in copied:
        path = Path(item)
        if path.suffix.lower() != ".png":
            continue
        try:
            path.resolve().relative_to(art_root)
        except ValueError:
            continue
        ensured.append(ensure_sprite_meta(path))
    return ensured


def sync_unity_module(module_id, config_path=None):
    ensure_result = ensure_unity_project(config_path=config_path)
    if not ensure_result.get("ok"):
        result = {
            "ok": False,
            "module_id": module_id,
            "reason": "unity project ensure failed",
            "ensure": ensure_result,
        }
        result = write_report("unity_sync_reports", module_id, result)
        record_stage_report("unity", "module_integrate", "failed", result.get("report_path", ""), module_id, summary=result["reason"], detail=result)
        return result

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
    sprite_meta = ensure_copied_art_pngs_are_sprites(config, copied)

    result = {
        "ok": True,
        "module_id": module_id,
        "unity_project_path": str(project_path),
        "copied_count": len(copied),
        "copied_files": copied,
        "sprite_meta": sprite_meta,
        "skipped": skipped,
        "ensure": ensure_result,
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


def build_game_entry(module_id, config_path=None):
    return run_unity_check(
        module_id,
        mode="game_entry_build",
        config_path=config_path,
        execute_method="NexusLite.Workflow.Editor.GameEntry.NexusLiteGameEntryBuilder.Build",
    )


def build_launch_profile(module_id, config_path=None):
    config = load_unity_config(config_path)
    project_path = unity_project_path(config)
    profile_root = project_path / "Assets" / "Game" / "LaunchProfiles"
    profile_root.mkdir(parents=True, exist_ok=True)

    ui_specs = sorted((ROOT / "src" / "unity_client" / module_id / "UI").rglob("*.ui.json"))
    entry_ui = f"ui/{module_id}/panel"
    prefab_name = f"{module_id}_Panel"
    if ui_specs:
        try:
            spec = json.loads(ui_specs[0].read_text(encoding="utf-8"))
            entry_ui = spec.get("entry_ui") or entry_ui
            prefab_name = spec.get("prefab_name") or prefab_name
        except json.JSONDecodeError:
            pass

    profile = {
        "module_id": module_id,
        "entry_ui": entry_ui,
        "prefab_path": f"Assets/Game/UI/{module_id}/{prefab_name}.prefab",
        "transport": "mock",
        "qa_spec": f"Assets/Game/Tests/{module_id}/{module_id}.ui_test.json",
        "run_qa_on_start": True,
    }
    profile_path = profile_root / f"{module_id}.qa.json"
    current_path = profile_root / "current.json"
    profile_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    current_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    result = {
        "ok": True,
        "module_id": module_id,
        "profile_path": str(profile_path),
        "current_profile_path": str(current_path),
        "profile": profile,
    }
    result = write_report("unity_check_reports", f"{module_id}_launch_profile", result)
    record_stage_report(
        "unity",
        "module_integrate",
        "passed",
        report_path_value=result.get("report_path", ""),
        module_id=module_id,
        artifact_path=str(profile_path),
        summary="Unity launch profile generated",
        detail=result,
    )
    return result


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
    if schema_name == "unity_ui_spec.schema.json":
        errors.extend(validate_unity_ui_layout(path, data))
    return errors


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_unity_ui_layout(path, data):
    visible_types = {
        "image",
        "panel",
        "button",
        "input",
        "inputfield",
        "tmp_inputfield",
        "tmp_input",
        "text",
        "tmp_text",
        "scrollview",
        "virtuallist",
    }
    errors = []

    def walk(nodes, prefix):
        if not isinstance(nodes, list):
            return
        for index, node in enumerate(nodes):
            if not isinstance(node, dict):
                errors.append(f"{path}: node {prefix}{index} must be object")
                continue
            name = node.get("name") or f"#{index}"
            node_type = str(node.get("type", "panel")).lower()
            node_path = f"{prefix}{name}"
            if node_type in visible_types:
                rect = node.get("rect")
                if not isinstance(rect, list) or len(rect) != 4 or not all(is_number(item) for item in rect):
                    errors.append(f"{path}: visible UI node {node_path} must declare numeric rect [x,y,width,height]")
                elif node.get("anchor") != "stretch" and (rect[2] <= 0 or rect[3] <= 0):
                    errors.append(f"{path}: visible UI node {node_path} rect width/height must be positive")
            children = node.get("children", [])
            if children:
                walk(children, f"{node_path}/")

    walk(data.get("nodes", []), "")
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
        "ok": not errors and len(checked) > 0,
        "module_id": module_id,
        "checked_count": len(checked),
        "checked_files": checked,
        "errors": errors if checked else ["unity spec missing; create UI or QA specs before Unity integration"],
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


def unity_pipeline(module_id, config_path=None):
    steps = [
        ("unity-project-ensure", lambda: ensure_unity_project(config_path=config_path)),
        ("unity-sync", lambda: sync_unity_module(module_id, config_path=config_path)),
        ("unity-spec-validate", lambda: validate_unity_specs(module_id)),
        ("unity-prefab-build", lambda: build_prefabs(module_id, config_path=config_path)),
        ("unity-prefab-check", lambda: check_prefabs(module_id, config_path=config_path)),
        ("unity-game-entry-build", lambda: build_game_entry(module_id, config_path=config_path)),
        ("unity-launch-profile-build", lambda: build_launch_profile(module_id, config_path=config_path)),
        ("unity-test-compile", lambda: run_unity_check(module_id, mode="compile", config_path=config_path)),
        ("unity-qa", lambda: run_unity_qa(module_id, config_path=config_path)),
    ]
    results = []
    for step_name, runner in steps:
        result = runner()
        results.append({"step": step_name, "ok": bool(result.get("ok")), "result": result})
        if not result.get("ok"):
            pipeline_result = {
                "ok": False,
                "module_id": module_id,
                "blocked_step": step_name,
                "blocked_reason": result.get("reason") or result.get("errors") or "step failed",
                "steps": results,
            }
            pipeline_result = write_report("unity_check_reports", f"{module_id}_pipeline", pipeline_result)
            record_stage_report(
                "unity",
                "unity_pipeline",
                "failed",
                report_path_value=pipeline_result.get("report_path", ""),
                module_id=module_id,
                summary=f"Unity pipeline blocked at {step_name}",
                detail=pipeline_result,
            )
            return pipeline_result

    pipeline_result = {
        "ok": True,
        "module_id": module_id,
        "blocked_step": "",
        "blocked_reason": "",
        "steps": results,
    }
    pipeline_result = write_report("unity_check_reports", f"{module_id}_pipeline", pipeline_result)
    record_stage_report(
        "unity",
        "unity_pipeline",
        "passed",
        report_path_value=pipeline_result.get("report_path", ""),
        module_id=module_id,
        summary="Unity pipeline passed",
        detail=pipeline_result,
    )
    return pipeline_result
