import json
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parent

DIR_LIST = [
    "docs/draft",
    "docs/final",
    "docs/template",
    "tasks",
    "tasks/slices",
    "tasks/checkpoints",
    "tasks/unity_test_specs",
    "tasks/unity_project_reports",
    "tasks/unity_sync_reports",
    "tasks/unity_spec_reports",
    "tasks/unity_check_reports",
    "skills",
    "art_standard",
    "src",
    "server",
    "proto",
    "assets",
    "config/excel_src",
    "config/csv_export",
    "七大全局强制规范",
    "auto_check",
    "tools",
    "schemas",
]

TABLE_LIST = [
    "tasks/project_table.json",
    "tasks/module_task_table.json",
    "tasks/agent_sub_task.json",
    "tasks/asset_status_table.json",
    "tasks/review_table.json",
    "tasks/contract_table.json",
    "tasks/agent_output_table.json",
    "tasks/retrospective_table.json",
    "tasks/module_lock.json",
    "tasks/exception_log.json",
    "tasks/bug_table.json",
    "tasks/follow_up_table.json",
    "tasks/compat_check_table.json",
    "tasks/stage_report_table.json",
    "tasks/workflow_event_log.json",
]


def init_workspace(verbose=True):
    for path in DIR_LIST:
        (ROOT / path).mkdir(parents=True, exist_ok=True)

    for json_path in TABLE_LIST:
        target = ROOT / json_path
        if not target.exists():
            target.write_text(json.dumps([], ensure_ascii=False, indent=2), encoding="utf-8")

    if verbose:
        print("项目目录与数据表初始化完成")


if __name__ == "__main__":
    init_workspace()
