#!/usr/bin/env python3
import json
import mimetypes
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "tasks"
WEB = ROOT / "console" / "web"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765

TABLES = {
    "modules": "module_task_table.json",
    "contracts": "contract_table.json",
    "agent_tasks": "agent_sub_task.json",
    "outputs": "agent_output_table.json",
    "assets": "asset_status_table.json",
    "bugs": "bug_table.json",
    "compat": "compat_check_table.json",
    "reports": "stage_report_table.json",
    "events": "workflow_event_log.json",
    "locks": "module_lock.json",
}


def read_json(path, fallback):
    if not path.exists():
        return fallback
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return fallback
    return json.loads(text)


def table(name):
    return read_json(TASKS / TABLES[name], [])


def module_rows(module_id, rows):
    return [row for row in rows if row.get("module_id") == module_id]


def latest_by_time(rows):
    if not rows:
        return None
    return max(rows, key=lambda row: row.get("updated_at") or row.get("created_at") or row.get("time") or 0)


def count_by(rows, field):
    result = {}
    for row in rows:
        key = row.get(field) or "unknown"
        result[key] = result.get(key, 0) + 1
    return result


def archive_readiness(module_id, module=None, contracts=None, assets=None, bugs=None, compat=None):
    module = module or next((row for row in table("modules") if row.get("module_id") == module_id), None)
    contracts = contracts if contracts is not None else module_rows(module_id, table("contracts"))
    assets = assets if assets is not None else module_rows(module_id, table("assets"))
    bugs = bugs if bugs is not None else module_rows(module_id, table("bugs"))
    compat = compat if compat is not None else latest_by_time(module_rows(module_id, table("compat")))

    hard_missing = [
        row for row in assets
        if row.get("dependency_level") == "hard" and row.get("status") not in {"已交付", "done", "delivered"}
    ]
    soft_missing = [
        row for row in assets
        if row.get("dependency_level") == "soft" and row.get("status") not in {"已交付", "done", "delivered"}
    ]
    severe_bugs = [
        row for row in bugs
        if row.get("severity") in {"fatal", "serious"} and row.get("status") not in {"fixed", "verified", "closed"}
    ]
    checklist = [
        {"id": "contracts_done", "label": "契约已全部完成", "ok": bool(contracts) and all(row.get("status") == "done" for row in contracts)},
        {"id": "hard_assets_done", "label": "hard 美术资源已交付", "ok": not hard_missing},
        {"id": "soft_assets_done", "label": "soft 美术资源已处理", "ok": not soft_missing},
        {"id": "severe_bugs_zero", "label": "fatal / serious Bug 清零", "ok": not severe_bugs},
        {"id": "compat_passed", "label": "兼容检查通过", "ok": bool(compat and compat.get("compatible"))},
        {"id": "status_ready", "label": "当前状态允许归档", "ok": bool(module and module.get("current_status") in {"compat_passed", "archived"})},
    ]
    return {"ok": all(item["ok"] for item in checklist), "items": checklist}


def summarize_module(module):
    module_id = module.get("module_id")
    contracts = module_rows(module_id, table("contracts"))
    outputs = module_rows(module_id, table("outputs"))
    assets = module_rows(module_id, table("assets"))
    bugs = module_rows(module_id, table("bugs"))
    compat = latest_by_time(module_rows(module_id, table("compat")))
    reports = module_rows(module_id, table("reports"))
    locks = module_rows(module_id, table("locks"))
    done_contracts = [row for row in contracts if row.get("status") == "done"]
    hard_missing = [
        row for row in assets
        if row.get("dependency_level") == "hard" and row.get("status") not in {"已交付", "done", "delivered"}
    ]
    open_bugs = [row for row in bugs if row.get("status") not in {"fixed", "verified", "closed"}]
    fatal_serious = [row for row in open_bugs if row.get("severity") in {"fatal", "serious"}]
    return {
        "module": module,
        "contract_total": len(contracts),
        "contract_done": len(done_contracts),
        "output_total": len(outputs),
        "asset_total": len(assets),
        "hard_missing": len(hard_missing),
        "bug_total": len(bugs),
        "open_bug_total": len(open_bugs),
        "fatal_serious_open": len(fatal_serious),
        "compat": compat,
        "report_total": len(reports),
        "locked": bool(locks),
        "archive_readiness": archive_readiness(module_id, module, contracts, assets, bugs, compat),
    }


def module_detail(module_id):
    module = next((row for row in table("modules") if row.get("module_id") == module_id), None)
    if not module:
        return None
    contracts = module_rows(module_id, table("contracts"))
    assets = module_rows(module_id, table("assets"))
    bugs = module_rows(module_id, table("bugs"))
    compat = latest_by_time(module_rows(module_id, table("compat")))
    return {
        "module": module,
        "summary": summarize_module(module),
        "contracts": contracts,
        "agent_tasks": module_rows(module_id, table("agent_tasks")),
        "outputs": module_rows(module_id, table("outputs")),
        "assets": assets,
        "bugs": bugs,
        "bug_summary": {"severity": count_by(bugs, "severity"), "status": count_by(bugs, "status")},
        "compat": compat,
        "reports": module_rows(module_id, table("reports")),
        "events": module_rows(module_id, table("events"))[-100:],
        "locks": module_rows(module_id, table("locks")),
        "archive_readiness": archive_readiness(module_id, module, contracts, assets, bugs, compat),
    }


def api_response(path, query):
    if path == "/api/health":
        return {"ok": True, "root": str(ROOT)}
    if path == "/api/modules":
        return {"modules": [summarize_module(row) for row in table("modules")]}
    if path == "/api/bugs":
        bugs = table("bugs")
        module_id = query.get("module_id", [None])[0]
        if module_id:
            bugs = module_rows(module_id, bugs)
        return {"bugs": bugs, "summary": {"severity": count_by(bugs, "severity"), "status": count_by(bugs, "status")}}
    if path.startswith("/api/modules/"):
        parts = [part for part in path.split("/") if part]
        if len(parts) < 3:
            return None
        detail = module_detail(parts[2])
        if detail is None:
            return None
        if len(parts) == 3:
            return detail
        key = parts[3]
        if key == "archive-readiness":
            return detail["archive_readiness"]
        if key in detail:
            return {key: detail[key]}
    return None


class ConsoleHandler(BaseHTTPRequestHandler):
    server_version = "NexusLiteConsole/0.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path):
        if not path.exists() or not path.is_file():
            self.send_error(404)
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(str(path))[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            payload = api_response(parsed.path, parse_qs(parsed.query))
            body = json.dumps(payload if payload is not None else {"ok": False, "error": "not found"}, ensure_ascii=False).encode("utf-8")
            self.send_response(200 if payload is not None else 404)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return
        rel = parsed.path.lstrip("/") or "index.html"
        path = (WEB / rel).resolve()
        if not str(path).startswith(str(WEB.resolve())):
            self.send_error(403)
            return
        if not path.exists() and "." not in Path(rel).name:
            path = WEB / "index.html"
        if not path.exists() or not path.is_file():
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(str(path))[0] or "application/octet-stream")
        self.send_header("Content-Length", str(path.stat().st_size))
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            payload = api_response(parsed.path, parse_qs(parsed.query))
            self.send_json(payload if payload is not None else {"ok": False, "error": "not found"}, 200 if payload is not None else 404)
            return
        rel = parsed.path.lstrip("/") or "index.html"
        path = (WEB / rel).resolve()
        if not str(path).startswith(str(WEB.resolve())):
            self.send_error(403)
            return
        if not path.exists() and "." not in Path(rel).name:
            path = WEB / "index.html"
        self.send_file(path)


def main():
    host = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_HOST
    port = int(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_PORT
    server = ThreadingHTTPServer((host, port), ConsoleHandler)
    print(f"NexusLite Console running at http://{host}:{port}/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
