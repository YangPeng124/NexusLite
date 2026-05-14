# project_prepare

agent: unity
format: stage_skill

## 1. project_prepare
触发时机：创建新 Unity 工程、接入已有 Unity 工程、更新 Unity Flow Package 引用时。

入参：
- `project_path:string optional`
- `project_name:string optional`
- `template_path:string optional`
- `flow_package_path:string optional`
- `update_config:bool`

出参：
- `ok:bool`
- `project_path:string`
- `manifest_path:string`
- `report_path:string`

阶段目标：
1. 通过 `unity-project-ensure` 幂等确保工作区 Unity 工程可用。
2. 首次进入 Unity 阶段且工作区尚未绑定工程时，等待调度中枢向 Owner 获取工程名称。
3. 获得工程名称后，使用 `unity/template_project` 创建轻量 Unity 工程骨架。
4. 将 `unity/flow_package` 写入 Unity `Packages/manifest.json`。
5. 创建模块同步所需的 Unity 输出目录。
6. 必要时更新 `config/unity_project.json` 中的 `unity_project_path`。
7. 将工程初始化事实写入 `tasks/project_table.json`。
8. 输出 Unity 项目准备报告到 `tasks/unity_project_reports`。

可执行命令：
- `python3 tools/workflow_runner.py unity-project-ensure --project-name <name>`
- `python3 tools/workflow_runner.py unity-project-create --project-path <path>`
- `python3 tools/workflow_runner.py unity-flow-package-link --project-path <path>`
- `python3 tools/workflow_runner.py unity-project-verify`

边界：
- 不负责模块业务代码实现。
- 不负责生成模块 prefab。
- 不负责执行 QA 测试。
