const state = { modules: [], selected: null };

const statusTone = (status) => {
  if (!status) return "";
  if (status.includes("failed") || status === "blocked") return "bad";
  if (["linkage_ready", "linked", "qa_passed", "compat_passed", "archived"].includes(status)) return "good";
  if (["developing", "contracted", "sliced", "drafting"].includes(status)) return "info";
  return "warn";
};

const escapeHtml = (value) =>
  String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");

async function getJson(url) {
  const res = await fetch(url, { cache: "no-store" });
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json();
}

function metric(label, value) {
  return `<div class="metric"><span class="muted">${label}</span><strong>${value}</strong></div>`;
}

function renderSummary() {
  const modules = state.modules;
  const openBugs = modules.reduce((sum, row) => sum + row.open_bug_total, 0);
  const severe = modules.reduce((sum, row) => sum + row.fatal_serious_open, 0);
  const ready = modules.filter((row) => row.archive_readiness?.ok).length;
  document.querySelector("#summary").innerHTML = [
    metric("模块总数", modules.length),
    metric("开放 Bug", openBugs),
    metric("严重 Bug", severe),
    metric("可归档", ready),
  ].join("");
}

function renderModules() {
  const box = document.querySelector("#modules");
  if (!state.modules.length) {
    box.innerHTML = `<div class="empty">暂无模块。创建需求并执行流程后，这里会显示进度。</div>`;
    return;
  }
  box.innerHTML = state.modules.map((row) => {
    const mod = row.module;
    const active = state.selected === mod.module_id ? "active" : "";
    return `
      <button class="module-item ${active}" data-module="${escapeHtml(mod.module_id)}">
        <div class="module-title">
          <strong>${escapeHtml(mod.title || mod.module_id)}</strong>
          <span class="pill ${statusTone(mod.current_status)}">${escapeHtml(mod.current_status)}</span>
        </div>
        <div class="muted"><code>${escapeHtml(mod.module_id)}</code> · ${escapeHtml(mod.version || "-")}</div>
      </button>`;
  }).join("");
  box.querySelectorAll("[data-module]").forEach((button) => {
    button.addEventListener("click", () => selectModule(button.dataset.module));
  });
}

async function selectModule(moduleId) {
  state.selected = moduleId;
  renderModules();
  const detail = document.querySelector("#detail");
  detail.innerHTML = `<div class="empty">正在读取 ${escapeHtml(moduleId)}...</div>`;
  try {
    renderDetail(await getJson(`/api/modules/${encodeURIComponent(moduleId)}`));
  } catch (err) {
    detail.innerHTML = `<div class="empty">读取失败：${escapeHtml(err.message)}</div>`;
  }
}

function renderDetail(data) {
  const mod = data.module;
  const summary = data.summary;
  document.querySelector("#detail").innerHTML = `
    <section class="section">
      <div class="module-title">
        <div>
          <h2>${escapeHtml(mod.title || mod.module_id)}</h2>
          <p class="muted"><code>${escapeHtml(mod.module_id)}</code> · version ${escapeHtml(mod.version || "-")}</p>
        </div>
        <span class="pill ${statusTone(mod.current_status)}">${escapeHtml(mod.current_status)}</span>
      </div>
    </section>
    <section class="section cards">
      ${smallCard("契约完成", `${summary.contract_done} / ${summary.contract_total}`)}
      ${smallCard("产出文件", summary.output_total)}
      ${smallCard("hard 缺失", summary.hard_missing, summary.hard_missing ? "bad" : "good")}
      ${smallCard("开放 Bug", summary.open_bug_total, summary.open_bug_total ? "warn" : "good")}
      ${smallCard("严重 Bug", summary.fatal_serious_open, summary.fatal_serious_open ? "bad" : "good")}
      ${smallCard("阶段报告", summary.report_total)}
    </section>
    <section class="section">
      <h2>归档门禁</h2>
      <div class="checklist">${data.archive_readiness.items.map(checkItem).join("")}</div>
    </section>
    <section class="section"><h2>Agent 产出</h2>${tableView(data.outputs, ["agent", "contract_id", "version", "status", "output_files"])}</section>
    <section class="section"><h2>Bug 清单</h2>${tableView(data.bugs, ["bug_id", "severity", "status", "assigned_agent", "description"])}</section>
    <section class="section"><h2>美术资源</h2>${tableView(data.assets, ["asset_id", "dependency_level", "status", "path"])}</section>
    <section class="section"><h2>契约</h2>${tableView(data.contracts, ["contract_id", "type", "status", "owner_agent"])}</section>
    <section class="section"><h2>阶段报告</h2>${tableView(data.reports, ["stage", "status", "report_path", "updated_at"])}</section>`;
}

function smallCard(label, value, tone = "") {
  return `<div class="small-card"><span class="muted">${label}</span><strong class="${tone}">${escapeHtml(value)}</strong></div>`;
}

function checkItem(item) {
  return `<div class="check ${item.ok ? "ok" : ""}"><span class="mark">${item.ok ? "✓" : "!"}</span>${escapeHtml(item.label)}</div>`;
}

function tableView(rows, columns) {
  if (!rows || !rows.length) return `<div class="empty">暂无记录</div>`;
  return `
    <table>
      <thead><tr>${columns.map((col) => `<th>${escapeHtml(col)}</th>`).join("")}</tr></thead>
      <tbody>${rows.map((row) => `<tr>${columns.map((col) => `<td>${formatCell(row[col])}</td>`).join("")}</tr>`).join("")}</tbody>
    </table>`;
}

function formatCell(value) {
  if (Array.isArray(value)) return value.map((item) => `<code>${escapeHtml(item)}</code>`).join("<br>");
  if (value && typeof value === "object") return `<code>${escapeHtml(JSON.stringify(value))}</code>`;
  if (String(value ?? "").includes("/") || String(value ?? "").includes("_")) return `<code>${escapeHtml(value)}</code>`;
  return escapeHtml(value ?? "-");
}

async function load() {
  const detail = document.querySelector("#detail");
  try {
    const data = await getJson("/api/modules");
    state.modules = data.modules;
    if (!state.selected && state.modules.length) state.selected = state.modules[0].module.module_id;
    renderSummary();
    renderModules();
    if (state.selected) await selectModule(state.selected);
    else detail.innerHTML = `<div class="empty">暂无模块。先通过聊天调度层创建需求并推进流程。</div>`;
  } catch (err) {
    detail.innerHTML = `<div class="empty">Console API 不可用：${escapeHtml(err.message)}</div>`;
  }
}

document.querySelector("#refresh").addEventListener("click", load);
load();
setInterval(load, 5000);
