# dispatch_unity_stage

agent: scheduler
format: stage_dispatch_skill

## 21. dispatch_unity_stage
触发时机：Unity 工程准备、模块集成、运行验证等 Unity 阶段需要执行时。

入参：
- `stage:string`，可选 `project_prepare`、`module_integrate`、`runtime_verify`
- `module_id:string optional`
- `project_path:string optional`
- `version:string optional`
- `mode:string optional`

出参：
- `ok:bool`
- `unity_task:string`
- `report_path:string optional`
- `next_status:string optional`

职责：
1. 检查当前流程阶段是否允许执行 Unity 阶段任务。
2. 将 Unity 具体执行分发给 Unity Agent。
3. 回收 Unity Agent 输出报告。
4. 根据报告决定是否继续推进状态机或创建 Bug。

分发映射：
- `project_prepare` → `skills/unity/01_project_prepare.md`
- `module_integrate` → `skills/unity/02_module_integrate.md`
- `runtime_verify` → `skills/unity/03_runtime_verify.md`

调度规则：
- scheduler 只做阶段门禁、任务分发和状态更新。
- Unity 工程同步、prefab 生成、Unity 测试执行由 Unity Agent 负责。
- Unity Agent 输出必须回到 scheduler，不得直接修改任务表状态。

可用底层命令：
- `python3 tools/workflow_runner.py unity-project-ensure --project-name <name>`
- `python3 tools/workflow_runner.py unity-project-create --project-path <path>`
- `python3 tools/workflow_runner.py unity-flow-package-link --project-path <path>`
- `python3 tools/workflow_runner.py unity-project-verify`
- `python3 tools/workflow_runner.py unity-sync --module-id <module_id>`
- `python3 tools/workflow_runner.py unity-spec-validate --module-id <module_id>`
- `python3 tools/workflow_runner.py unity-prefab-build --module-id <module_id>`
- `python3 tools/workflow_runner.py unity-prefab-check --module-id <module_id>`
- `python3 tools/workflow_runner.py unity-bootstrap-build --module-id <module_id>`
- `python3 tools/workflow_runner.py unity-test --module-id <module_id> --mode <mode>`
- `python3 tools/workflow_runner.py unity-qa --module-id <module_id>`

工程准备规则：
- 一个 NexusLite 工作区只绑定一个 Unity 工程。
- `unity-sync` 前会自动执行 `unity-project-ensure`。
- 首次进入 Unity 阶段时，若工作区尚未绑定工程，必须先询问 Owner 工程名称；未获得工程名称前不得自动创建工程。
- 获得工程名称后，按 `unity/template_project` 创建工程、引用 `unity/flow_package`、创建必需输出目录，并写入 `tasks/project_table.json`。
- 后续模块若工程存在且验证通过，不重复创建。
