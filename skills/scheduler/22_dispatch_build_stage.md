# dispatch_build_stage

agent: scheduler
format: stage_dispatch_skill

## 22. dispatch_build_stage
触发时机：模块归档后，需要构建资源包、安装包或整理构建报告时。

入参：
- `stage:string`，可选 `resource_build`、`player_build`、`build_report`
- `version:string`
- `platform:string optional`
- `build_profile:string optional`
- `module_ids:array optional`

出参：
- `ok:bool`
- `build_task:string`
- `report_path:string optional`
- `artifact_path:string optional`
- `next_status:string optional`

职责：
1. 检查归档、兼容、Bug 和资源门禁是否满足构建前置条件。
2. 将具体构建执行分发给 Build Agent。
3. 回收 Build Agent 的资源包、安装包和构建报告。
4. 根据构建报告决定是否进入 QA 安装包冒烟或发布准备。

分发映射：
- `resource_build` → `skills/build/01_resource_build.md`
- `player_build` → `skills/build/02_player_build.md`
- `build_report` → `skills/build/03_build_report.md`

调度规则：
- scheduler 只做构建门禁、任务分发和状态更新。
- Build Agent 只执行构建和报告整理，不决定是否发布。
- 构建失败时由 scheduler 创建 Bug 或阻塞项。

后续底层命令：
- `python3 tools/workflow_runner.py unity-ab-build --version <version>`
- `python3 tools/workflow_runner.py unity-player-build --platform <platform> --version <version>`
- `python3 tools/workflow_runner.py build-report-check --report <path>`

