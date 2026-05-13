# resource_build

agent: build
format: stage_skill

## 1. resource_build
触发时机：模块归档后、安装包构建前、资源热更包生成前。

入参：
- `version:string`
- `build_profile:string optional`
- `target:string optional`
- `module_ids:array optional`

出参：
- `ok:bool`
- `version:string`
- `resource_manifest_path:string`
- `ab_output_path:string optional`
- `report_path:string`

阶段目标：
1. 构建 AssetBundle / Addressables 资源包。
2. 生成资源清单、hash、大小统计和依赖摘要。
3. 输出资源构建报告，交由 scheduler 和 compat Agent 做门禁判断。

后续可执行命令：
- `python3 tools/workflow_runner.py unity-ab-build --version <version>`
- `python3 tools/workflow_runner.py unity-addressables-build --version <version>`

边界：
- 不修改业务代码。
- 不决定资源包是否可发布。
- 不处理安装包导出。

