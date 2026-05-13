# project_prepare

agent: unity
format: stage_skill

## 1. project_prepare
触发时机：创建新 Unity 工程、接入已有 Unity 工程、更新 Unity Flow Package 引用时。

入参：
- `project_path:string`
- `template_path:string optional`
- `flow_package_path:string optional`
- `update_config:bool`

出参：
- `ok:bool`
- `project_path:string`
- `manifest_path:string`
- `report_path:string`

阶段目标：
1. 使用 `unity/template_project` 创建轻量 Unity 工程骨架。
2. 将 `unity/flow_package` 写入 Unity `Packages/manifest.json`。
3. 必要时更新 `config/unity_project.json` 中的 `unity_project_path`。
4. 输出 Unity 项目准备报告到 `tasks/unity_project_reports`。

可执行命令：
- `python3 tools/workflow_runner.py unity-project-create --project-path <path>`
- `python3 tools/workflow_runner.py unity-flow-package-link --project-path <path>`
- `python3 tools/workflow_runner.py unity-project-verify`

边界：
- 不负责模块业务代码实现。
- 不负责生成模块 prefab。
- 不负责执行 QA 测试。
