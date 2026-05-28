import argparse
import json
import shutil
import sys
import uuid
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core_scheduler import (  # noqa: E402
    check_asset_with_dependency,
    check_review_result,
    create_bug,
    event,
    get_last_archived_version,
    lock_module,
    set_module_archived_version,
    unlock_module,
    update_module_status,
)
from auto_check.asset_size_checker import check_asset_spec  # noqa: E402
from auto_check.proto_compat_checker import analyze_proto_compat  # noqa: E402
from init_db import init_workspace  # noqa: E402
from tools.art_generator import generate_art_asset  # noqa: E402
from tools.contract_extractor import extract_contracts  # noqa: E402
from tools.doc_slicer import slice_doc  # noqa: E402
from tools.doc_validator import validate_doc  # noqa: E402
from tools.slice_reader import read_slices, render_slices  # noqa: E402
from tools.table_store import load_table, now_ts, save_table, upsert_row, validate_all_tables  # noqa: E402
from tools.unity_adapter import (  # noqa: E402
    build_prefabs,
    build_bootstrap_scene,
    build_game_entry,
    build_launch_profile,
    check_prefabs,
    create_project_from_template,
    link_flow_package,
    ensure_unity_project,
    run_unity_check,
    run_unity_qa,
    sync_unity_module,
    unity_pipeline,
    validate_unity_specs,
    verify_unity_project,
)


REVIEW_AGENTS = {"client", "art", "qa", "server"}
REVIEW_STATUS = {"同意", "驳回", "部分通过-需整改", "附带建议-同意"}
BUG_SEVERITY = {"fatal", "serious", "normal", "tiny"}
ACTIVE_OUTPUT_STATUS = {"done", "submitted"}
RUNTIME_DIRS = [
    "docs/draft",
    "docs/final",
    "tasks/slices",
    "tasks/checkpoints",
    "tasks/test_cases",
    "tasks/unity_test_specs",
    "tasks/unity_project_reports",
    "tasks/unity_sync_reports",
    "tasks/unity_spec_reports",
    "tasks/unity_check_reports",
]
OUTPUT_DIRS = ["src", "server", "proto", "assets", "config/excel_src", "config/csv_export"]
RESET_TABLES = [
    "project_table",
    "module_task_table",
    "agent_sub_task",
    "asset_status_table",
    "review_table",
    "contract_table",
    "agent_output_table",
    "retrospective_table",
    "module_lock",
    "exception_log",
    "bug_table",
    "follow_up_table",
    "compat_check_table",
    "stage_report_table",
    "workflow_event_log",
]
FLOW_STATUS = {
    "drafting",
    "finalized",
    "sliced",
    "contracted",
    "developing",
    "reviewing",
    "review_passed",
    "review_conditional",
    "linkage_ready",
    "linkage_failed",
    "linked",
    "qa_failed",
    "qa_passed",
    "compat_failed",
    "compat_passed",
    "archived",
    "blocked",
}


def rel(path):
    path = Path(path)
    if path.is_absolute():
        return str(path.relative_to(ROOT))
    return str(path)


def print_json(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))


def parse_bool(value):
    if isinstance(value, bool):
        return value
    lowered = value.lower()
    if lowered in {"true", "1", "yes", "y", "pass", "通过"}:
        return True
    if lowered in {"false", "0", "no", "n", "fail", "失败"}:
        return False
    raise argparse.ArgumentTypeError(f"invalid boolean: {value}")


def module_row(module_id):
    for row in load_table("module_task_table"):
        if row.get("module_id") == module_id:
            return row
    return None


def require_module(module_id):
    row = module_row(module_id)
    if not row:
        raise SystemExit(f"module not found: {module_id}")
    return row


def require_status(row, allowed, command):
    current = row.get("current_status")
    if current not in allowed:
        raise SystemExit(f"{command} requires status in {sorted(allowed)}, current={current}")


def resolve_workspace_path(path):
    target = Path(path)
    if not target.is_absolute():
        target = ROOT / target
    resolved = target.resolve()
    try:
        resolved.relative_to(ROOT.resolve())
    except ValueError as exc:
        raise SystemExit(f"path must stay inside workspace: {path}") from exc
    return resolved


def validate_output_files(paths, allow_missing=False):
    errors = []
    resolved = []
    for raw_path in paths:
        target = resolve_workspace_path(raw_path)
        resolved.append(target)
        if not target.exists():
            errors.append(f"output file does not exist: {raw_path}")
        elif not target.is_file():
            errors.append(f"output path is not a file: {raw_path}")
    if errors and not allow_missing:
        print_json({"ok": False, "reason": "invalid output files", "errors": errors})
        raise SystemExit(1)
    return resolved


def replace_module_row(module_id, updates):
    rows = load_table("module_task_table")
    changed = False
    for row in rows:
        if row.get("module_id") == module_id:
            row.update(updates)
            row["updated_at"] = now_ts()
            changed = True
            break
    if not changed:
        raise SystemExit(f"module not found: {module_id}")
    save_table("module_task_table", rows)
    return updates


def checkpoint_path(module_id):
    return ROOT / "tasks" / "checkpoints" / f"{module_id}.md"


def open_bugs(module_id):
    return [
        row
        for row in load_table("bug_table")
        if row.get("module_id") == module_id and row.get("status") not in {"fixed", "closed"}
    ]


def pending_tasks(module_id):
    return [task for task in current_tasks(module_id) if task.get("status") not in {"done", "cancelled", "stale"}]


def contract_summary(module_id):
    contracts = current_contracts(module_id)
    done = [item for item in contracts if item.get("status") == "done"]
    pending = [item for item in contracts if item.get("status") != "done"]
    by_type = {}
    for item in contracts:
        ctype = item.get("contract_type", "unknown")
        by_type.setdefault(ctype, {"total": 0, "done": 0, "pending": 0})
        by_type[ctype]["total"] += 1
        if item.get("status") == "done":
            by_type[ctype]["done"] += 1
        else:
            by_type[ctype]["pending"] += 1
    return {
        "total": len(contracts),
        "done": len(done),
        "pending": len(pending),
        "pending_ids": [item.get("contract_id") for item in pending],
        "by_type": by_type,
    }


def task_summary(module_id):
    tasks = current_tasks(module_id)
    return {
        "total": len(tasks),
        "pending": [
            {
                "task_id": task.get("task_id"),
                "agent": task.get("agent"),
                "task_type": task.get("task_type"),
                "status": task.get("status"),
                "contract_ids": task.get("contract_ids", []),
            }
            for task in tasks
            if task.get("status") not in {"done", "cancelled", "stale"}
        ],
        "done": len([task for task in tasks if task.get("status") == "done"]),
    }


def next_action_for_status(module_id):
    row = require_module(module_id)
    status = row.get("current_status")
    contracts = contract_summary(module_id)
    tasks = task_summary(module_id)
    bugs = bug_summary(module_id)

    if status == "drafting":
        return {
            "type": "owner_confirm_or_edit_draft",
            "command": "",
            "need_owner_confirm": True,
            "reason": "draft is not finalized",
        }
    if status == "sliced":
        return {
            "type": "contract-extract",
            "command": f"python3 tools/workflow_runner.py contract-extract --module-id {module_id}",
            "need_owner_confirm": False,
            "reason": "final document is sliced and contracts have not been extracted",
        }
    if status in {"review_passed", "review_conditional"}:
        if contracts["total"]:
            return {
                "type": "agent-task-create",
                "command": f"python3 tools/workflow_runner.py agent-task-create --module-id {module_id}",
                "need_owner_confirm": False,
                "reason": "optional high-risk review is complete and contracts already exist",
            }
        return {
            "type": "contract-extract",
            "command": f"python3 tools/workflow_runner.py contract-extract --module-id {module_id}",
            "need_owner_confirm": False,
            "reason": "optional high-risk review is complete; return to the contract-driven main path",
        }
    if status == "reviewing":
        return {
            "type": "manual_review",
            "command": f"python3 tools/workflow_runner.py review-check --module-id {module_id}",
            "need_owner_confirm": True,
            "reason": "optional high-risk manual review is still incomplete",
        }
    if status == "contracted":
        return {
            "type": "agent-task-create",
            "command": f"python3 tools/workflow_runner.py agent-task-create --module-id {module_id}",
            "need_owner_confirm": False,
            "reason": "contracts are extracted and Agent tasks need to be created",
        }
    if status == "developing":
        if contracts["total"] == 0:
            return {
                "type": "contract-extract",
                "command": f"python3 tools/workflow_runner.py contract-extract --module-id {module_id}",
                "need_owner_confirm": False,
                "reason": "module is developing but no contracts exist; return to contract extraction",
            }
        if not tasks["total"]:
            return {
                "type": "agent-task-create",
                "command": f"python3 tools/workflow_runner.py agent-task-create --module-id {module_id}",
                "need_owner_confirm": False,
                "reason": "module is developing but no Agent tasks exist",
            }
        if contracts["pending"] == 0:
            return {
                "type": "consistency-check",
                "command": f"python3 tools/workflow_runner.py consistency-check --module-id {module_id}",
                "need_owner_confirm": False,
                "reason": "all current contracts are marked done",
            }
        return {
            "type": "agent_outputs_pending",
            "command": "",
            "need_owner_confirm": False,
            "reason": "Agent outputs are still required before consistency-check",
        }
    if status == "linkage_ready":
        return {
            "type": "unity-pipeline",
            "command": f"python3 tools/workflow_runner.py unity-pipeline --module-id {module_id}",
            "need_owner_confirm": False,
            "reason": "consistency-check passed and Unity integration can run",
        }
    if status == "linkage_failed":
        return {
            "type": "fix_linkage_bugs",
            "command": f"python3 tools/workflow_runner.py bug-summary --module-id {module_id}",
            "need_owner_confirm": False,
            "reason": "linkage failed; fix open bugs and resubmit affected outputs",
        }
    if status == "linked":
        return {
            "type": "self-test",
            "command": f"python3 tools/workflow_runner.py self-test --module-id {module_id} --pass-result <true|false>",
            "need_owner_confirm": True,
            "reason": "linkage passed and test result must be declared",
        }
    if status == "qa_failed":
        return {
            "type": "fix_qa_bugs",
            "command": f"python3 tools/workflow_runner.py bug-summary --module-id {module_id}",
            "need_owner_confirm": False,
            "reason": "QA failed; fix open bugs and rerun QA",
        }
    if status == "qa_passed":
        return {
            "type": "compat",
            "command": f"python3 tools/workflow_runner.py compat --module-id {module_id}",
            "need_owner_confirm": False,
            "reason": "QA passed and compatibility check is required before archive",
        }
    if status == "compat_failed":
        return {
            "type": "fix_compat",
            "command": "",
            "need_owner_confirm": False,
            "reason": "compatibility check failed; fix break changes and rerun compat",
        }
    if status == "compat_passed":
        return {
            "type": "archive",
            "command": f"python3 tools/workflow_runner.py archive --module-id {module_id} --version {row.get('version', 'v1')}",
            "need_owner_confirm": True,
            "reason": "compatibility passed; archive requires Owner confirmation",
        }
    if status == "archived":
        return {
            "type": "done",
            "command": "",
            "need_owner_confirm": False,
            "reason": "module is archived",
        }
    if status == "blocked":
        return {
            "type": "owner_decision",
            "command": "",
            "need_owner_confirm": True,
            "reason": "module is blocked and requires Owner decision",
        }
    return {
        "type": "inspect",
        "command": f"python3 tools/workflow_runner.py status --module-id {module_id}",
        "need_owner_confirm": False,
        "reason": f"unknown status: {status}",
    }


def resume_context(module_id):
    row = require_module(module_id)
    contracts = contract_summary(module_id)
    tasks = task_summary(module_id)
    bugs = open_bugs(module_id)
    reports = latest_stage_reports(module_id, limit=5)
    assets = check_asset_with_dependency(module_id)
    next_action = next_action_for_status(module_id)
    blocking = []
    if bugs:
        blocking.append(f"open_bugs:{len(bugs)}")
    if not assets["can_linkage"]:
        blocking.append("hard_assets_not_delivered")
    if row.get("current_status") in {"blocked", "linkage_failed", "qa_failed", "compat_failed"}:
        blocking.append(f"status:{row.get('current_status')}")
    return {
        "module_id": module_id,
        "version": row.get("version", ""),
        "current_status": row.get("current_status", ""),
        "module": row,
        "contracts": contracts,
        "tasks": tasks,
        "outputs": {"total": len(current_outputs(module_id))},
        "assets": assets,
        "open_bugs": [
            {
                "bug_id": bug.get("bug_id"),
                "severity": bug.get("severity"),
                "assigned_agent": bug.get("assigned_agent"),
                "status": bug.get("status"),
                "description": bug.get("description", ""),
            }
            for bug in bugs
        ],
        "latest_reports": reports,
        "blocking": blocking,
        "next_action": next_action,
        "checkpoint_path": rel(checkpoint_path(module_id)),
    }


def render_checkpoint(context):
    next_action = context["next_action"]
    lines = [
        f"# Checkpoint: {context['module_id']}",
        "",
        f"- module_id: {context['module_id']}",
        f"- version: {context['version']}",
        f"- current_status: {context['current_status']}",
        f"- updated_at: {now_ts()}",
        "",
        "## Summary",
        f"- contracts: {context['contracts']['done']}/{context['contracts']['total']} done",
        f"- agent_tasks: {context['tasks']['done']}/{context['tasks']['total']} done",
        f"- outputs: {context['outputs']['total']}",
        f"- open_bugs: {len(context['open_bugs'])}",
        f"- blocking: {', '.join(context['blocking']) if context['blocking'] else 'none'}",
        "",
        "## Pending Contracts",
    ]
    pending_ids = context["contracts"]["pending_ids"]
    if pending_ids:
        lines.extend([f"- {contract_id}" for contract_id in pending_ids])
    else:
        lines.append("- none")
    lines.extend(["", "## Pending Tasks"])
    pending_tasks_list = context["tasks"]["pending"]
    if pending_tasks_list:
        lines.extend(
            [
                f"- {task['agent']}:{task['task_type']} status={task['status']} contracts={','.join(task.get('contract_ids', []))}"
                for task in pending_tasks_list
            ]
        )
    else:
        lines.append("- none")
    lines.extend(["", "## Open Bugs"])
    if context["open_bugs"]:
        lines.extend(
            [
                f"- {bug['bug_id']} severity={bug['severity']} assigned={bug['assigned_agent']} status={bug['status']}: {bug['description']}"
                for bug in context["open_bugs"]
            ]
        )
    else:
        lines.append("- none")
    lines.extend(
        [
            "",
            "## Next Action",
            f"- type: {next_action['type']}",
            f"- command: {next_action['command'] or 'none'}",
            f"- need_owner_confirm: {next_action['need_owner_confirm']}",
            f"- reason: {next_action['reason']}",
            "",
            "## Resume Prompt",
            f"继续模块 {context['module_id']}，自动推进到下一个需要我确认的节点。",
            "",
        ]
    )
    return "\n".join(lines)


def update_checkpoint(module_id):
    context = resume_context(module_id)
    target = checkpoint_path(module_id)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_checkpoint(context), encoding="utf-8")
    return target


def cmd_resume(args):
    context = resume_context(args.module_id)
    if args.update_checkpoint:
        update_checkpoint(args.module_id)
    print_json(context)


def cmd_init(_args):
    init_workspace(verbose=True)
    errors = validate_all_tables()
    print_json({"ok": not errors, "errors": errors})
    raise SystemExit(1 if errors else 0)


def cmd_new_module(args):
    init_workspace(verbose=False)
    module_id = args.module_id
    draft_path = ROOT / "docs" / "draft" / f"{module_id}.md"
    if draft_path.exists() and not args.force:
        raise SystemExit(f"draft already exists: {rel(draft_path)}; use --force to overwrite")

    template = (ROOT / "docs" / "template" / "four_in_one_template.md").read_text(encoding="utf-8")
    content = (
        template.replace("{{title}}", args.title)
        .replace("{{module_id}}", module_id)
        .replace("{{demand}}", args.demand)
    )
    draft_path.write_text(content, encoding="utf-8")

    row = {
        "module_id": module_id,
        "title": args.title,
        "current_status": "drafting",
        "version": args.version,
        "priority": args.priority,
        "draft_path": rel(draft_path),
        "final_doc_path": "",
        "slice_path": "",
        "last_archived_version": "v0",
    }
    upsert_row("module_task_table", "module_id", row)
    event(module_id, "module_created", {"title": args.title, "draft_path": rel(draft_path)})
    update_checkpoint(module_id)
    print_json({"module_id": module_id, "draft_path": rel(draft_path), "status": "drafting"})


def cmd_finalize(args):
    row = require_module(args.module_id)
    draft_path = ROOT / row.get("draft_path", "")
    if args.draft:
        draft_path = ROOT / args.draft
    if not draft_path.exists():
        raise SystemExit(f"draft not found: {rel(draft_path)}")

    require_status(row, {"drafting", "finalized", "sliced"}, "finalize")
    errors = validate_doc(draft_path, expected_module_id=args.module_id)
    if errors:
        print_json({"ok": False, "errors": errors})
        raise SystemExit(1)

    version = args.version or row.get("version", "v1")
    final_path = ROOT / "docs" / "final" / f"{args.module_id}_{version}.md"
    shutil.copyfile(draft_path, final_path)
    update_module_status(args.module_id, "finalized")

    slices, slice_path = slice_doc(final_path, args.module_id)
    replace_module_row(
        args.module_id,
        {
            "current_status": "sliced",
            "version": version,
            "final_doc_path": rel(final_path),
            "slice_path": rel(slice_path),
        },
    )
    event(args.module_id, "doc_finalized_and_sliced", {"final_doc_path": rel(final_path), "slice_count": len(slices)})
    update_checkpoint(args.module_id)
    print_json(
        {
            "ok": True,
            "module_id": args.module_id,
            "final_doc_path": rel(final_path),
            "slice_path": rel(slice_path),
            "slice_count": len(slices),
            "status": "sliced",
        }
    )


def cmd_read_slice(args):
    print(render_slices(args.module_id, args.agent), end="")


def cmd_review(args):
    require_module(args.module_id)
    if args.agent not in REVIEW_AGENTS:
        raise SystemExit(f"review agent must be one of: {', '.join(sorted(REVIEW_AGENTS))}")
    if args.status not in REVIEW_STATUS:
        raise SystemExit(f"review status must be one of: {', '.join(sorted(REVIEW_STATUS))}")

    rows = load_table("review_table")
    rows = [row for row in rows if not (row.get("module_id") == args.module_id and row.get("agent") == args.agent)]
    rows.append(
        {
            "review_id": str(uuid.uuid4())[:8],
            "module_id": args.module_id,
            "agent": args.agent,
            "review_status": args.status,
            "comment": args.comment,
            "created_at": now_ts(),
            "updated_at": now_ts(),
        }
    )
    save_table("review_table", rows)
    result = check_review_result(args.module_id)
    result["legacy_manual_review"] = True
    result["note"] = "review is an optional high-risk manual review path; continue default development with contract-extract and agent-task-create"
    if result["status"] == "通过":
        update_module_status(args.module_id, "review_passed")
    elif result["status"] == "部分通过":
        update_module_status(args.module_id, "review_conditional")
    elif result["status"] == "驳回":
        update_module_status(args.module_id, "blocked")
    else:
        update_module_status(args.module_id, "reviewing")
    update_checkpoint(args.module_id)
    print_json(result)


def cmd_review_check(args):
    require_module(args.module_id)
    result = check_review_result(args.module_id)
    result["legacy_manual_review"] = True
    result["note"] = "review-check is informational for optional high-risk manual review; it is not required by the default workflow"
    print_json(result)


def current_contracts(module_id):
    row = require_module(module_id)
    return [
        item
        for item in load_table("contract_table")
        if item.get("module_id") == module_id and item.get("version") == row.get("version")
    ]


def current_outputs(module_id):
    row = require_module(module_id)
    return [
        item
        for item in load_table("agent_output_table")
        if item.get("module_id") == module_id and item.get("version") == row.get("version")
    ]


def current_tasks(module_id, agent=None):
    row = require_module(module_id)
    tasks = [
        item
        for item in load_table("agent_sub_task")
        if item.get("module_id") == module_id and item.get("version") == row.get("version")
    ]
    if agent:
        tasks = [item for item in tasks if item.get("agent") == agent]
    return tasks


def cmd_contract_extract(args):
    row = require_module(args.module_id)
    require_status(row, {"sliced", "contracted", "review_passed", "review_conditional"}, "contract-extract")
    slice_path = row.get("slice_path")
    if not slice_path:
        raise SystemExit(f"module has no slice_path: {args.module_id}")
    extracted = extract_contracts(args.module_id, row.get("version", "v1"), slice_path)
    if not extracted:
        print_json({"ok": False, "reason": "no contracts extracted"})
        raise SystemExit(1)
    now = now_ts()
    for item in extracted:
        item["created_at"] = now
        item["updated_at"] = now

    rows = [
        item
        for item in load_table("contract_table")
        if not (item.get("module_id") == args.module_id and item.get("version") == row.get("version"))
    ]
    rows.extend(extracted)
    save_table("contract_table", rows)
    update_module_status(args.module_id, "contracted")
    event(args.module_id, "contracts_extracted", {"count": len(extracted)})
    update_checkpoint(args.module_id)
    print_json({"ok": True, "module_id": args.module_id, "contract_count": len(extracted), "status": "contracted"})


def cmd_contract_list(args):
    require_module(args.module_id)
    contracts = current_contracts(args.module_id)
    print_json({"module_id": args.module_id, "contracts": contracts})


def task_slice_ids(module_id, agent):
    try:
        return [item.get("slice_id") for item in read_slices(module_id, agent)]
    except (FileNotFoundError, ValueError):
        return []


def contract_ids_for_agent(contracts, agent):
    result = []
    for item in contracts:
        contract_type = item.get("contract_type")
        owner = item.get("owner_agent")
        if owner == agent:
            result.append(item.get("contract_id"))
        elif agent == "client" and contract_type == "proto_message":
            result.append(item.get("contract_id"))
        elif agent == "compat" and contract_type == "proto_message":
            result.append(item.get("contract_id"))
    return sorted(set(result))


def cmd_agent_task_create(args):
    row = require_module(args.module_id)
    require_status(row, {"contracted", "developing", "review_passed", "review_conditional"}, "agent-task-create")
    contracts = current_contracts(args.module_id)
    if not contracts:
        print_json({"ok": False, "reason": "contracts not extracted"})
        raise SystemExit(1)
    locks = [item for item in load_table("module_lock") if item.get("module_id") == args.module_id]
    already_owned = any(item.get("locked") and item.get("owner") == "scheduler" for item in locks)
    locked = already_owned or lock_module(args.module_id, owner="scheduler", task_id=f"agent:{args.module_id}")
    if not locked:
        raise SystemExit(f"module is locked: {args.module_id}")

    existing = load_table("agent_sub_task")
    active_key = {(item.get("module_id"), item.get("agent"), item.get("task_type"), item.get("version")) for item in existing}
    created = []
    for agent, task_type in [
        ("client", "client_2d_business_dev"),
        ("art", "art_2d_asset_produce"),
        ("server", "server_proto_dev"),
        ("qa", "test_case_prepare"),
        ("compat", "compat_check_prepare"),
    ]:
        assigned_contracts = contract_ids_for_agent(contracts, agent)
        if not assigned_contracts:
            continue
        key = (args.module_id, agent, task_type, row.get("version"))
        if key in active_key:
            continue
        task = {
            "task_id": str(uuid.uuid4())[:8],
            "module_id": args.module_id,
            "agent": agent,
            "task_type": task_type,
            "status": "pending",
            "priority": args.priority or row.get("priority", "P1"),
            "version": row.get("version", "v1"),
            "slice_ids": task_slice_ids(args.module_id, agent),
            "contract_ids": assigned_contracts,
            "created_at": now_ts(),
            "updated_at": now_ts(),
        }
        existing.append(task)
        created.append(task)
    save_table("agent_sub_task", existing)
    update_module_status(args.module_id, "developing")
    update_checkpoint(args.module_id)
    print_json({"ok": True, "module_id": args.module_id, "created_tasks": created, "status": "developing"})


def find_contract(contract_id, contracts):
    for item in contracts:
        if item.get("contract_id") == contract_id:
            return item
    return None


def authorized_task_scope(module_id, agent):
    tasks = current_tasks(module_id, agent)
    contract_ids = set()
    slice_ids = set()
    for task in tasks:
        if task.get("status") in {"stale", "cancelled"}:
            continue
        contract_ids.update(task.get("contract_ids", []))
        slice_ids.update(task.get("slice_ids", []))
    return {"tasks": tasks, "contract_ids": contract_ids, "slice_ids": slice_ids}


def validate_agent_scope(module_id, agent, contract_ids, used_slice_ids):
    scope = authorized_task_scope(module_id, agent)
    if not scope["tasks"]:
        print_json({"ok": False, "reason": "agent has no active task", "agent": agent})
        raise SystemExit(1)
    unauthorized_contracts = sorted(set(contract_ids) - scope["contract_ids"])
    unauthorized_slices = sorted(set(used_slice_ids) - scope["slice_ids"])
    if unauthorized_contracts or unauthorized_slices:
        print_json(
            {
                "ok": False,
                "reason": "agent output exceeds authorized task scope",
                "agent": agent,
                "unauthorized_contracts": unauthorized_contracts,
                "unauthorized_slices": unauthorized_slices,
            }
        )
        raise SystemExit(1)


def pick_art_output_for_contract(contract, output_files):
    asset_id = contract.get("item_id", "")
    matches = [path for path in output_files if Path(path).stem == asset_id]
    if matches:
        return matches[0]
    if len(output_files) == 1:
        return output_files[0]
    raise SystemExit(f"art contract {contract.get('contract_id')} requires an output file named {asset_id}.*")


def validate_art_outputs(contracts, contract_ids, output_files, allow_missing=False):
    art_contracts = [
        contract
        for contract in contracts
        if contract.get("contract_id") in contract_ids and contract.get("contract_type") == "art_asset"
    ]
    if not art_contracts:
        return
    if not output_files:
        print_json({"ok": False, "reason": "art output requires at least one output file"})
        raise SystemExit(1)
    for contract in art_contracts:
        output_path = pick_art_output_for_contract(contract, output_files)
        if allow_missing:
            continue
        passed, message = check_asset_spec(resolve_workspace_path(output_path))
        if not passed:
            print_json(
                {
                    "ok": False,
                    "reason": "art asset check failed",
                    "contract_id": contract.get("contract_id"),
                    "output": output_path,
                    "message": message,
                }
            )
            raise SystemExit(1)


def sync_agent_task_status(module_id, agent):
    row = require_module(module_id)
    outputs = [
        item
        for item in load_table("agent_output_table")
        if item.get("module_id") == module_id
        and item.get("version") == row.get("version")
        and item.get("agent") == agent
        and item.get("status") in ACTIVE_OUTPUT_STATUS
    ]
    done_contracts = set()
    for output in outputs:
        done_contracts.update(output.get("contract_ids", []))

    tasks = load_table("agent_sub_task")
    changed = False
    for task in tasks:
        if task.get("module_id") != module_id or task.get("version") != row.get("version") or task.get("agent") != agent:
            continue
        required = set(task.get("contract_ids", []))
        if required and required.issubset(done_contracts) and task.get("status") != "done":
            task["status"] = "done"
            task["updated_at"] = now_ts()
            changed = True
    if changed:
        save_table("agent_sub_task", tasks)


def mark_agent_tasks(module_id, agent, status):
    row = require_module(module_id)
    tasks = load_table("agent_sub_task")
    changed = False
    for task in tasks:
        if task.get("module_id") == module_id and task.get("version") == row.get("version") and task.get("agent") == agent:
            task["status"] = status
            task["updated_at"] = now_ts()
            changed = True
    if changed:
        save_table("agent_sub_task", tasks)


def upsert_asset_from_art_output(module_id, agent, contract, output_files):
    if not contract or contract.get("contract_type") != "art_asset" or agent != "art":
        return
    spec = contract.get("spec", {})
    asset_id = contract.get("item_id")
    dependency = spec.get("dependency_level", "soft")
    asset_path = pick_art_output_for_contract(contract, output_files) if output_files else ""
    if not asset_id or not asset_path:
        return
    rows = [
        row
        for row in load_table("asset_status_table")
        if not (row.get("module_id") == module_id and row.get("asset_id") == asset_id)
    ]
    rows.append(
        {
            "asset_id": asset_id,
            "module_id": module_id,
            "asset_path": asset_path,
            "dependency_level": dependency,
            "status": "已交付",
            "owner": "art",
            "created_at": now_ts(),
            "updated_at": now_ts(),
        }
    )
    save_table("asset_status_table", rows)


def cmd_agent_output_submit(args):
    row = require_module(args.module_id)
    require_status(row, {"developing", "linkage_ready"}, "agent-output-submit")
    contracts = current_contracts(args.module_id)
    contract_ids = args.contract_id or []
    if not contract_ids:
        print_json({"ok": False, "reason": "at least one --contract-id is required"})
        raise SystemExit(1)
    missing = [cid for cid in contract_ids if not find_contract(cid, contracts)]
    if missing:
        print_json({"ok": False, "reason": "unknown contract_id", "missing": missing})
        raise SystemExit(1)

    output_files = args.output or []
    if not output_files:
        print_json({"ok": False, "reason": "at least one --output is required"})
        raise SystemExit(1)
    used_slice_ids = args.used_slice_id or task_slice_ids(args.module_id, args.agent)
    validate_agent_scope(args.module_id, args.agent, contract_ids, used_slice_ids)
    validate_output_files(output_files, allow_missing=args.allow_missing_output)
    validate_art_outputs(contracts, contract_ids, output_files, allow_missing=args.allow_missing_output)
    output = {
        "output_id": str(uuid.uuid4())[:8],
        "module_id": args.module_id,
        "agent": args.agent,
        "version": row.get("version", "v1"),
        "status": args.status,
        "used_slice_ids": used_slice_ids,
        "contract_ids": contract_ids,
        "output_files": output_files,
        "note": args.note,
        "created_at": now_ts(),
        "updated_at": now_ts(),
    }
    rows = load_table("agent_output_table")
    rows.append(output)
    save_table("agent_output_table", rows)

    contract_rows = load_table("contract_table")
    for item in contract_rows:
        if item.get("module_id") == args.module_id and item.get("version") == row.get("version") and item.get("contract_id") in contract_ids:
            item["status"] = "done"
            item["updated_at"] = now_ts()
            upsert_asset_from_art_output(args.module_id, args.agent, item, output_files)
    save_table("contract_table", contract_rows)
    sync_agent_task_status(args.module_id, args.agent)
    event(args.module_id, "agent_output_submitted", output)
    update_checkpoint(args.module_id)
    print_json({"ok": True, "output": output})


def cmd_art_generate(args):
    row = require_module(args.module_id)
    require_status(row, {"developing", "linkage_ready"}, "art-generate")
    contracts = [
        contract
        for contract in current_contracts(args.module_id)
        if contract.get("contract_type") == "art_asset"
    ]
    if args.contract_id:
        wanted = set(args.contract_id)
        contracts = [contract for contract in contracts if contract.get("contract_id") in wanted]
        missing = sorted(wanted - {contract.get("contract_id") for contract in contracts})
        if missing:
            print_json({"ok": False, "reason": "unknown art contract_id", "missing": missing})
            raise SystemExit(1)
    if not contracts:
        print_json({"ok": False, "reason": "no art contracts to generate"})
        raise SystemExit(1)

    contract_ids = [contract.get("contract_id") for contract in contracts]
    used_slice_ids = task_slice_ids(args.module_id, "art")
    validate_agent_scope(args.module_id, "art", contract_ids, used_slice_ids)

    output_dir = resolve_workspace_path(args.output_dir)
    output_files = []
    for contract in contracts:
        output_path = generate_art_asset(contract, output_dir)
        output_files.append(rel(output_path))

    validate_output_files(output_files, allow_missing=False)
    validate_art_outputs(current_contracts(args.module_id), contract_ids, output_files, allow_missing=False)

    output = {
        "output_id": str(uuid.uuid4())[:8],
        "module_id": args.module_id,
        "agent": "art",
        "version": row.get("version", "v1"),
        "status": "done",
        "used_slice_ids": used_slice_ids,
        "contract_ids": contract_ids,
        "output_files": output_files,
        "note": args.note or "generated by NexusLite procedural 2D art generator",
        "created_at": now_ts(),
        "updated_at": now_ts(),
    }
    rows = load_table("agent_output_table")
    rows.append(output)
    save_table("agent_output_table", rows)

    contract_rows = load_table("contract_table")
    for item in contract_rows:
        if item.get("module_id") == args.module_id and item.get("version") == row.get("version") and item.get("contract_id") in contract_ids:
            item["status"] = "done"
            item["updated_at"] = now_ts()
            upsert_asset_from_art_output(args.module_id, "art", item, output_files)
    save_table("contract_table", contract_rows)
    sync_agent_task_status(args.module_id, "art")
    event(args.module_id, "art_assets_generated", output)
    update_checkpoint(args.module_id)
    print_json({"ok": True, "generated": output_files, "output": output})


def output_has(outputs, agent, contract_id):
    for item in outputs:
        if item.get("agent") == agent and contract_id in item.get("contract_ids", []) and item.get("status") in {"done", "submitted"}:
            return True
    return False


def consistency_result(module_id):
    contracts = current_contracts(module_id)
    outputs = current_outputs(module_id)
    assets = check_asset_with_dependency(module_id)
    missing = []
    warnings = []

    for contract in contracts:
        cid = contract.get("contract_id")
        ctype = contract.get("contract_type")
        required = contract.get("required", True)
        if ctype == "logic_item" and not output_has(outputs, "client", cid):
            missing.append(f"client_output:{cid}")
        elif ctype == "proto_message":
            if not output_has(outputs, "server", cid):
                missing.append(f"server_proto_output:{cid}")
            if not output_has(outputs, "client", cid):
                missing.append(f"client_proto_output:{cid}")
        elif ctype == "test_case" and not output_has(outputs, "qa", cid):
            missing.append(f"qa_test_output:{cid}")
        elif ctype == "art_asset":
            has_art_output = output_has(outputs, "art", cid)
            if required and not has_art_output:
                missing.append(f"hard_art_output:{cid}")
            elif not required and not has_art_output:
                warnings.append(f"soft_art_pending:{cid}")

    if not assets["can_linkage"]:
        missing.append("hard_assets_not_delivered")

    return {
        "ok": not missing,
        "missing": sorted(set(missing)),
        "warnings": sorted(set(warnings)),
        "asset": assets,
        "contract_count": len(contracts),
        "output_count": len(outputs),
    }


def cmd_consistency_check(args):
    row = require_module(args.module_id)
    require_status(row, {"developing", "linkage_ready"}, "consistency-check")
    result = consistency_result(args.module_id)
    if result["ok"]:
        update_module_status(args.module_id, "linkage_ready")
        event(args.module_id, "consistency_passed", result)
    else:
        event(args.module_id, "consistency_failed", result)
    update_checkpoint(args.module_id)
    print_json(result)
    raise SystemExit(0 if result["ok"] else 1)


def cmd_create_dev(args):
    require_module(args.module_id)
    print_json(
        {
            "ok": False,
            "deprecated": True,
            "command": "create-dev",
            "reason": "create-dev belongs to the legacy review-driven path and creates tasks without version/slice/contract bindings",
            "use_instead": [
                "python3 tools/workflow_runner.py contract-extract --module-id <module_id>",
                "python3 tools/workflow_runner.py agent-task-create --module-id <module_id> --priority <P0|P1|P2>",
            ],
        }
    )
    raise SystemExit(1)


def cmd_asset_submit(args):
    row = require_module(args.module_id)
    require_status(row, {"developing", "linkage_ready"}, "asset-submit")
    if args.dependency_level not in {"hard", "soft"}:
        raise SystemExit("--dependency-level must be hard or soft")
    validate_output_files([args.path], allow_missing=False)
    passed, message = check_asset_spec(resolve_workspace_path(args.path))
    if not passed:
        print_json({"ok": False, "reason": "asset check failed", "path": args.path, "message": message})
        raise SystemExit(1)
    rows = load_table("asset_status_table")
    rows = [
        row
        for row in rows
        if not (row.get("module_id") == args.module_id and row.get("asset_id") == args.asset_id)
    ]
    rows.append(
        {
            "asset_id": args.asset_id,
            "module_id": args.module_id,
            "asset_path": args.path,
            "dependency_level": args.dependency_level,
            "status": args.status,
            "owner": args.owner,
            "created_at": now_ts(),
            "updated_at": now_ts(),
        }
    )
    save_table("asset_status_table", rows)
    update_checkpoint(args.module_id)
    print_json(check_asset_with_dependency(args.module_id))


def cmd_asset_check(args):
    require_module(args.module_id)
    print_json(check_asset_with_dependency(args.module_id))


def cmd_linkage(args):
    row = require_module(args.module_id)
    passed = args.pass_result
    if passed:
        require_status(row, {"linkage_ready"}, "linkage")
        asset = check_asset_with_dependency(args.module_id)
        if not asset["can_linkage"]:
            print_json({"ok": False, "reason": "hard assets not delivered", "asset": asset})
            raise SystemExit(1)
        update_module_status(args.module_id, "linked")
        update_checkpoint(args.module_id)
        print_json({"ok": True, "status": "linked", "asset": asset})
    else:
        require_status(row, {"linkage_ready", "linked", "linkage_failed"}, "linkage")
        bug_id = create_bug(args.module_id, args.error or "联调失败", args.assigned_agent, "serious")
        update_module_status(args.module_id, "linkage_failed")
        update_checkpoint(args.module_id)
        print_json({"ok": False, "status": "linkage_failed", "bug_id": bug_id})


def cmd_bug_create(args):
    require_module(args.module_id)
    if args.severity not in BUG_SEVERITY:
        raise SystemExit(f"--severity must be one of: {', '.join(sorted(BUG_SEVERITY))}")
    bug_id = create_bug(args.module_id, args.desc, args.assigned_agent, args.severity)
    update_checkpoint(args.module_id)
    print_json({"bug_id": bug_id})


def cmd_bug_fix(args):
    rows = load_table("bug_table")
    changed = False
    module_id = ""
    for row in rows:
        if row.get("bug_id") == args.bug_id:
            row["status"] = "fixed"
            row["updated_at"] = now_ts()
            module_id = row.get("module_id", "")
            changed = True
            break
    if not changed:
        raise SystemExit(f"bug not found: {args.bug_id}")
    save_table("bug_table", rows)
    event(module_id, "bug_fixed", {"bug_id": args.bug_id})
    if module_id:
        update_checkpoint(module_id)
    print_json({"ok": True, "bug_id": args.bug_id, "status": "fixed"})


def bug_summary(module_id):
    summary = {key: 0 for key in ["fatal", "serious", "normal", "tiny"]}
    open_bug_ids = []
    for row in load_table("bug_table"):
        if row.get("module_id") != module_id or row.get("status") in {"fixed", "closed"}:
            continue
        severity = row.get("severity", "normal")
        summary[severity] = summary.get(severity, 0) + 1
        open_bug_ids.append(row.get("bug_id"))
    return {"summary": summary, "open_bug_ids": open_bug_ids}


def cmd_bug_summary(args):
    require_module(args.module_id)
    print_json(bug_summary(args.module_id))


def cmd_qa(args):
    row = require_module(args.module_id)
    require_status(row, {"linked", "qa_failed"}, "self-test/qa")
    if args.pass_result:
        bugs = bug_summary(args.module_id)
        if bugs["summary"].get("fatal", 0) or bugs["summary"].get("serious", 0):
            update_module_status(args.module_id, "qa_failed")
            update_checkpoint(args.module_id)
            print_json({"ok": False, "reason": "fatal/serious bugs still open", "bugs": bugs})
            raise SystemExit(1)
        update_module_status(args.module_id, "qa_passed")
        update_checkpoint(args.module_id)
        print_json({"ok": True, "status": "qa_passed", "comment": args.comment})
    else:
        update_module_status(args.module_id, "qa_failed")
        if args.comment:
            create_bug(args.module_id, args.comment, "client", "normal")
        update_checkpoint(args.module_id)
        print_json({"ok": False, "status": "qa_failed"})


def cmd_compat(args):
    row = require_module(args.module_id)
    require_status(row, {"qa_passed", "compat_failed"}, "compat")
    compatible = args.compatible
    break_changes = args.break_change or []
    warnings = []
    if args.old_proto or args.new_proto:
        if not args.old_proto or not args.new_proto:
            raise SystemExit("--old-proto and --new-proto must be provided together")
        old_path = resolve_workspace_path(args.old_proto)
        new_path = resolve_workspace_path(args.new_proto)
        if not old_path.exists() or not new_path.exists():
            raise SystemExit("proto compatibility files must exist")
        result = analyze_proto_compat(
            old_path.read_text(encoding="utf-8").splitlines(),
            new_path.read_text(encoding="utf-8").splitlines(),
        )
        compatible = result["compatible"]
        break_changes = result["break_changes"]
        warnings = result["warnings"]
    rows = load_table("compat_check_table")
    item = {
        "check_id": str(uuid.uuid4())[:8],
        "module_id": args.module_id,
        "compatible": compatible,
        "break_changes": break_changes,
        "warnings": warnings,
        "need_hotfix": args.need_hotfix,
        "created_at": now_ts(),
    }
    rows.append(item)
    save_table("compat_check_table", rows)
    mark_agent_tasks(args.module_id, "compat", "done" if compatible else "failed")
    update_module_status(args.module_id, "compat_passed" if compatible else "compat_failed")
    update_checkpoint(args.module_id)
    print_json(item)


def latest_compat(module_id):
    rows = [row for row in load_table("compat_check_table") if row.get("module_id") == module_id]
    if not rows:
        return None
    return sorted(rows, key=lambda row: row.get("created_at", 0))[-1]


def latest_stage_reports(module_id, limit=8):
    rows = [
        row
        for row in load_table("stage_report_table")
        if row.get("module_id") in {module_id, ""}
    ]
    return sorted(rows, key=lambda row: row.get("created_at", 0), reverse=True)[:limit]


def cmd_archive(args):
    row = require_module(args.module_id)
    require_status(row, {"compat_passed", "archived"}, "archive")
    missing = []
    optional_review = check_review_result(args.module_id)
    assets = check_asset_with_dependency(args.module_id)
    if not assets["can_archive"]:
        missing.append("all_assets_delivered")
    bugs = bug_summary(args.module_id)
    if bugs["summary"].get("fatal", 0) or bugs["summary"].get("serious", 0):
        missing.append("fatal_serious_bug_zero")
    compat = latest_compat(args.module_id)
    if not compat or not compat.get("compatible"):
        missing.append("compat_passed")
    consistency = consistency_result(args.module_id)
    if not consistency["ok"]:
        missing.append("consistency_passed")
    if any(item.startswith("soft_art_pending:") for item in consistency.get("warnings", [])):
        missing.append("soft_assets_delivered")
    if row.get("current_status") not in {"qa_passed", "compat_passed", "archived"}:
        missing.append(f"status_ready(current={row.get('current_status')})")

    if missing:
        print_json(
            {
                "ok": False,
                "missing": missing,
                "optional_review": optional_review,
                "assets": assets,
                "bugs": bugs,
                "compat": compat,
                "consistency": consistency,
            }
        )
        raise SystemExit(1)

    set_module_archived_version(args.module_id, args.version)
    unlock_module(args.module_id)
    update_checkpoint(args.module_id)
    print_json({"ok": True, "module_id": args.module_id, "version": args.version, "last_version": get_last_archived_version(args.module_id)})


def cmd_status(args):
    row = require_module(args.module_id)
    locks = [item for item in load_table("module_lock") if item.get("module_id") == args.module_id]
    contracts = current_contracts(args.module_id)
    outputs = current_outputs(args.module_id)
    result = {
        "module": row,
        "optional_review": check_review_result(args.module_id),
        "contracts": {
            "total": len(contracts),
            "pending": len([item for item in contracts if item.get("status") != "done"]),
        },
        "outputs": {"total": len(outputs)},
        "consistency": consistency_result(args.module_id) if contracts else None,
        "assets": check_asset_with_dependency(args.module_id),
        "bugs": bug_summary(args.module_id),
        "compat": latest_compat(args.module_id),
        "stage_reports": latest_stage_reports(args.module_id),
        "locks": locks,
    }
    print_json(result)


def cmd_validate(_args):
    errors = validate_all_tables()
    print_json({"ok": not errors, "errors": errors})
    raise SystemExit(1 if errors else 0)


def cmd_unity_sync(args):
    require_module(args.module_id)
    result = sync_unity_module(args.module_id, config_path=args.config)
    event(args.module_id, "unity_sync_finished", result)
    update_checkpoint(args.module_id)
    print_json(result)
    raise SystemExit(0 if result.get("ok") else 1)


def cmd_unity_test(args):
    require_module(args.module_id)
    result = run_unity_check(
        args.module_id,
        mode=args.mode,
        config_path=args.config,
        execute_method=args.execute_method,
    )
    event(args.module_id, "unity_check_finished", result)
    update_checkpoint(args.module_id)
    print_json(result)
    raise SystemExit(0 if result.get("ok") else 1)


def cmd_unity_project_verify(args):
    result = verify_unity_project(project_path=args.project_path, config_path=args.config)
    event("unity_project", "unity_project_verified", result)
    print_json(result)
    raise SystemExit(0 if result.get("ok") else 1)


def cmd_unity_project_ensure(args):
    result = ensure_unity_project(project_path=args.project_path, project_name=args.project_name, config_path=args.config, force=args.force)
    event("unity_project", "unity_project_ensured", result)
    print_json(result)
    raise SystemExit(0 if result.get("ok") else 1)


def cmd_unity_prefab_build(args):
    require_module(args.module_id)
    result = build_prefabs(args.module_id, config_path=args.config)
    event(args.module_id, "unity_prefab_build_finished", result)
    update_checkpoint(args.module_id)
    print_json(result)
    raise SystemExit(0 if result.get("ok") else 1)


def cmd_unity_prefab_check(args):
    require_module(args.module_id)
    result = check_prefabs(args.module_id, config_path=args.config)
    event(args.module_id, "unity_prefab_check_finished", result)
    update_checkpoint(args.module_id)
    print_json(result)
    raise SystemExit(0 if result.get("ok") else 1)


def cmd_unity_bootstrap_build(args):
    require_module(args.module_id)
    result = build_bootstrap_scene(args.module_id, config_path=args.config)
    event(args.module_id, "unity_bootstrap_build_finished", result)
    update_checkpoint(args.module_id)
    print_json(result)
    raise SystemExit(0 if result.get("ok") else 1)


def cmd_unity_game_entry_build(args):
    require_module(args.module_id)
    result = build_game_entry(args.module_id, config_path=args.config)
    event(args.module_id, "unity_game_entry_build_finished", result)
    update_checkpoint(args.module_id)
    print_json(result)
    raise SystemExit(0 if result.get("ok") else 1)


def cmd_unity_launch_profile_build(args):
    require_module(args.module_id)
    result = build_launch_profile(args.module_id, config_path=args.config)
    event(args.module_id, "unity_launch_profile_build_finished", result)
    update_checkpoint(args.module_id)
    print_json(result)
    raise SystemExit(0 if result.get("ok") else 1)


def cmd_unity_spec_validate(args):
    require_module(args.module_id)
    result = validate_unity_specs(args.module_id)
    event(args.module_id, "unity_spec_validate_finished", result)
    update_checkpoint(args.module_id)
    print_json(result)
    raise SystemExit(0 if result.get("ok") else 1)


def cmd_unity_qa(args):
    require_module(args.module_id)
    result = run_unity_qa(args.module_id, config_path=args.config)
    event(args.module_id, "unity_qa_finished", result)
    update_checkpoint(args.module_id)
    print_json(result)
    raise SystemExit(0 if result.get("ok") else 1)


def cmd_unity_project_create(args):
    result = create_project_from_template(
        args.project_path,
        template_path=args.template,
        package_path=args.package,
        force=args.force,
        update_config=not args.no_update_config,
        config_path=args.config,
    )
    event("unity_project", "unity_project_created", result)
    print_json(result)


def cmd_unity_pipeline(args):
    require_module(args.module_id)
    result = unity_pipeline(args.module_id, config_path=args.config)
    event(args.module_id, "unity_pipeline_finished", result)
    update_checkpoint(args.module_id)
    print_json(result)
    raise SystemExit(0 if result.get("ok") else 1)


def cmd_unity_flow_package_link(args):
    result = link_flow_package(args.project_path, package_path=args.package)
    event("unity_project", "unity_flow_package_linked", result)
    print_json(result)


def clear_directory_files(directory):
    target = resolve_workspace_path(directory)
    target.mkdir(parents=True, exist_ok=True)
    removed = []
    for path in sorted(target.rglob("*"), reverse=True):
        if path.is_file() or path.is_symlink():
            path.unlink()
            removed.append(rel(path))
        elif path.is_dir():
            try:
                path.rmdir()
            except OSError:
                pass
    return removed


def clear_lock_files():
    removed = []
    for path in ROOT.glob("tasks/*.lock"):
        path.unlink()
        removed.append(rel(path))
    return removed


def clear_pycache():
    removed = []
    for path in sorted(ROOT.rglob("__pycache__"), reverse=True):
        shutil.rmtree(path)
        removed.append(rel(path))
    for path in ROOT.rglob("*.pyc"):
        path.unlink()
        removed.append(rel(path))
    return removed


def clear_unity_project_binding():
    config_path = ROOT / "config" / "unity_project.json"
    if not config_path.exists():
        return False
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if config.get("unity_project_path", "") == "":
        return False
    config["unity_project_path"] = ""
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True


def cmd_reset(args):
    removed = []
    init_workspace(verbose=False)
    for table_name in RESET_TABLES:
        save_table(table_name, [])
    for directory in RUNTIME_DIRS:
        removed.extend(clear_directory_files(directory))
    if args.with_outputs:
        for directory in OUTPUT_DIRS:
            removed.extend(clear_directory_files(directory))
    removed.extend(clear_lock_files())
    if args.clean_cache:
        removed.extend(clear_pycache())
    unity_project_path_cleared = clear_unity_project_binding()
    errors = validate_all_tables()
    removed.extend(clear_lock_files())
    result = {
        "ok": not errors,
        "reset": "workspace",
        "tables_cleared": RESET_TABLES,
        "runtime_dirs_cleared": RUNTIME_DIRS,
        "output_dirs_cleared": OUTPUT_DIRS if args.with_outputs else [],
        "unity_project_path_cleared": unity_project_path_cleared,
        "removed_count": len(removed),
        "errors": errors,
    }
    print_json(result)
    raise SystemExit(1 if errors else 0)


def build_parser():
    parser = argparse.ArgumentParser(description="Executable local workflow runner.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    init_cmd = sub.add_parser("init")
    init_cmd.set_defaults(func=cmd_init)

    new_module = sub.add_parser("new-module")
    new_module.add_argument("--module-id", required=True)
    new_module.add_argument("--title", required=True)
    new_module.add_argument("--demand", required=True)
    new_module.add_argument("--version", default="v1")
    new_module.add_argument("--priority", default="P1", choices=["P0", "P1", "P2"])
    new_module.add_argument("--force", action="store_true")
    new_module.set_defaults(func=cmd_new_module)

    finalize = sub.add_parser("finalize")
    finalize.add_argument("--module-id", required=True)
    finalize.add_argument("--draft", default="")
    finalize.add_argument("--version", default="")
    finalize.set_defaults(func=cmd_finalize)

    read_slice = sub.add_parser("read-slice")
    read_slice.add_argument("--module-id", required=True)
    read_slice.add_argument("--agent", required=True)
    read_slice.set_defaults(func=cmd_read_slice)

    review = sub.add_parser("review", help="optional high-risk manual review path; not required by the default workflow")
    review.add_argument("--module-id", required=True)
    review.add_argument("--agent", required=True)
    review.add_argument("--status", required=True)
    review.add_argument("--comment", default="")
    review.set_defaults(func=cmd_review)

    review_check = sub.add_parser("review-check", help="inspect optional high-risk manual review status")
    review_check.add_argument("--module-id", required=True)
    review_check.set_defaults(func=cmd_review_check)

    contract_extract = sub.add_parser("contract-extract")
    contract_extract.add_argument("--module-id", required=True)
    contract_extract.set_defaults(func=cmd_contract_extract)

    contract_list = sub.add_parser("contract-list")
    contract_list.add_argument("--module-id", required=True)
    contract_list.set_defaults(func=cmd_contract_list)

    agent_task_create = sub.add_parser("agent-task-create")
    agent_task_create.add_argument("--module-id", required=True)
    agent_task_create.add_argument("--priority", default="P1", choices=["P0", "P1", "P2"])
    agent_task_create.set_defaults(func=cmd_agent_task_create)

    agent_output = sub.add_parser("agent-output-submit")
    agent_output.add_argument("--module-id", required=True)
    agent_output.add_argument("--agent", required=True)
    agent_output.add_argument("--contract-id", action="append")
    agent_output.add_argument("--output", action="append")
    agent_output.add_argument("--used-slice-id", action="append")
    agent_output.add_argument("--status", default="done", choices=["done", "submitted", "stale", "failed"])
    agent_output.add_argument("--allow-missing-output", action="store_true")
    agent_output.add_argument("--note", default="")
    agent_output.set_defaults(func=cmd_agent_output_submit)

    art_generate = sub.add_parser("art-generate")
    art_generate.add_argument("--module-id", required=True)
    art_generate.add_argument("--contract-id", action="append")
    art_generate.add_argument("--output-dir", default="assets")
    art_generate.add_argument("--note", default="")
    art_generate.set_defaults(func=cmd_art_generate)

    consistency = sub.add_parser("consistency-check")
    consistency.add_argument("--module-id", required=True)
    consistency.set_defaults(func=cmd_consistency_check)

    create_dev = sub.add_parser("create-dev", help="deprecated legacy entry; use agent-task-create")
    create_dev.add_argument("--module-id", required=True)
    create_dev.add_argument("--priority", default="P1", choices=["P0", "P1", "P2"])
    create_dev.set_defaults(func=cmd_create_dev)

    asset_submit = sub.add_parser("asset-submit")
    asset_submit.add_argument("--module-id", required=True)
    asset_submit.add_argument("--asset-id", required=True)
    asset_submit.add_argument("--path", required=True)
    asset_submit.add_argument("--dependency-level", required=True)
    asset_submit.add_argument("--status", default="已交付")
    asset_submit.add_argument("--owner", default="art")
    asset_submit.set_defaults(func=cmd_asset_submit)

    asset_check = sub.add_parser("asset-check")
    asset_check.add_argument("--module-id", required=True)
    asset_check.set_defaults(func=cmd_asset_check)

    linkage = sub.add_parser("linkage")
    linkage.add_argument("--module-id", required=True)
    linkage.add_argument("--pass-result", required=True, type=parse_bool)
    linkage.add_argument("--error", default="")
    linkage.add_argument("--assigned-agent", default="server")
    linkage.set_defaults(func=cmd_linkage)

    bug_create = sub.add_parser("bug-create")
    bug_create.add_argument("--module-id", required=True)
    bug_create.add_argument("--desc", required=True)
    bug_create.add_argument("--assigned-agent", required=True)
    bug_create.add_argument("--severity", default="normal")
    bug_create.set_defaults(func=cmd_bug_create)

    bug_fix = sub.add_parser("bug-fix")
    bug_fix.add_argument("--bug-id", required=True)
    bug_fix.set_defaults(func=cmd_bug_fix)

    bug_summary_cmd = sub.add_parser("bug-summary")
    bug_summary_cmd.add_argument("--module-id", required=True)
    bug_summary_cmd.set_defaults(func=cmd_bug_summary)

    qa = sub.add_parser("qa")
    qa.add_argument("--module-id", required=True)
    qa.add_argument("--pass-result", required=True, type=parse_bool)
    qa.add_argument("--comment", default="")
    qa.set_defaults(func=cmd_qa)

    self_test = sub.add_parser("self-test")
    self_test.add_argument("--module-id", required=True)
    self_test.add_argument("--pass-result", required=True, type=parse_bool)
    self_test.add_argument("--comment", default="")
    self_test.set_defaults(func=cmd_qa)

    compat = sub.add_parser("compat")
    compat.add_argument("--module-id", required=True)
    compat.add_argument("--compatible", default="true", type=parse_bool)
    compat.add_argument("--break-change", action="append")
    compat.add_argument("--old-proto", default="")
    compat.add_argument("--new-proto", default="")
    compat.add_argument("--need-hotfix", action="store_true")
    compat.set_defaults(func=cmd_compat)

    archive = sub.add_parser("archive")
    archive.add_argument("--module-id", required=True)
    archive.add_argument("--version", required=True)
    archive.set_defaults(func=cmd_archive)

    status = sub.add_parser("status")
    status.add_argument("--module-id", required=True)
    status.set_defaults(func=cmd_status)

    resume = sub.add_parser("resume", help="recover compact module context and recommended next action")
    resume.add_argument("--module-id", required=True)
    resume.add_argument("--update-checkpoint", action="store_true")
    resume.set_defaults(func=cmd_resume)

    validate = sub.add_parser("validate")
    validate.set_defaults(func=cmd_validate)

    unity_sync = sub.add_parser("unity-sync")
    unity_sync.add_argument("--module-id", required=True)
    unity_sync.add_argument("--config", default="")
    unity_sync.set_defaults(func=cmd_unity_sync)

    unity_test = sub.add_parser("unity-test")
    unity_test.add_argument("--module-id", required=True)
    unity_test.add_argument("--mode", default="compile", choices=["compile", "editmode", "playmode"])
    unity_test.add_argument("--config", default="")
    unity_test.add_argument("--execute-method", default="")
    unity_test.set_defaults(func=cmd_unity_test)

    unity_project_verify = sub.add_parser("unity-project-verify")
    unity_project_verify.add_argument("--project-path", default="")
    unity_project_verify.add_argument("--config", default="")
    unity_project_verify.set_defaults(func=cmd_unity_project_verify)

    unity_project_ensure = sub.add_parser("unity-project-ensure")
    unity_project_ensure.add_argument("--project-path", default="")
    unity_project_ensure.add_argument("--project-name", default="")
    unity_project_ensure.add_argument("--config", default="")
    unity_project_ensure.add_argument("--force", action="store_true")
    unity_project_ensure.set_defaults(func=cmd_unity_project_ensure)

    unity_prefab_build = sub.add_parser("unity-prefab-build")
    unity_prefab_build.add_argument("--module-id", required=True)
    unity_prefab_build.add_argument("--config", default="")
    unity_prefab_build.set_defaults(func=cmd_unity_prefab_build)

    unity_prefab_check = sub.add_parser("unity-prefab-check")
    unity_prefab_check.add_argument("--module-id", required=True)
    unity_prefab_check.add_argument("--config", default="")
    unity_prefab_check.set_defaults(func=cmd_unity_prefab_check)

    unity_bootstrap_build = sub.add_parser("unity-bootstrap-build")
    unity_bootstrap_build.add_argument("--module-id", required=True)
    unity_bootstrap_build.add_argument("--config", default="")
    unity_bootstrap_build.set_defaults(func=cmd_unity_bootstrap_build)

    unity_game_entry_build = sub.add_parser("unity-game-entry-build")
    unity_game_entry_build.add_argument("--module-id", required=True)
    unity_game_entry_build.add_argument("--config", default="")
    unity_game_entry_build.set_defaults(func=cmd_unity_game_entry_build)

    unity_launch_profile_build = sub.add_parser("unity-launch-profile-build")
    unity_launch_profile_build.add_argument("--module-id", required=True)
    unity_launch_profile_build.add_argument("--config", default="")
    unity_launch_profile_build.set_defaults(func=cmd_unity_launch_profile_build)

    unity_spec_validate = sub.add_parser("unity-spec-validate")
    unity_spec_validate.add_argument("--module-id", required=True)
    unity_spec_validate.set_defaults(func=cmd_unity_spec_validate)

    unity_qa = sub.add_parser("unity-qa")
    unity_qa.add_argument("--module-id", required=True)
    unity_qa.add_argument("--config", default="")
    unity_qa.set_defaults(func=cmd_unity_qa)

    unity_pipeline_cmd = sub.add_parser("unity-pipeline")
    unity_pipeline_cmd.add_argument("--module-id", required=True)
    unity_pipeline_cmd.add_argument("--config", default="")
    unity_pipeline_cmd.set_defaults(func=cmd_unity_pipeline)

    unity_project_create = sub.add_parser("unity-project-create")
    unity_project_create.add_argument("--project-path", required=True)
    unity_project_create.add_argument("--template", default="")
    unity_project_create.add_argument("--package", default="")
    unity_project_create.add_argument("--config", default="")
    unity_project_create.add_argument("--force", action="store_true")
    unity_project_create.add_argument("--no-update-config", action="store_true")
    unity_project_create.set_defaults(func=cmd_unity_project_create)

    unity_flow_link = sub.add_parser("unity-flow-package-link")
    unity_flow_link.add_argument("--project-path", required=True)
    unity_flow_link.add_argument("--package", default="")
    unity_flow_link.set_defaults(func=cmd_unity_flow_package_link)

    reset = sub.add_parser("reset")
    reset.add_argument("--with-outputs", action="store_true", help="also clear src/server/proto/assets/config output files")
    reset.add_argument("--clean-cache", action="store_true", help="also remove Python cache files")
    reset.set_defaults(func=cmd_reset)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
