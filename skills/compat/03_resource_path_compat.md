# resource_path_compat

agent: compat
format: stage_skill

## 3. resource_path_compat
触发时机：资源路径、AssetBundle key、Addressables key 或资源清单发生变化时。

入参：
- `module_id:string optional`
- `old_manifest:string optional`
- `new_manifest:string optional`
- `build_report:string optional`

出参：
- `compatible:bool`
- `break_changes:array`
- `warnings:array`
- `missing_assets:array`
- `report_path:string optional`

阶段目标：
1. 检查资源路径、AB key、Addressables key 是否发生破坏性变化。
2. 检查 hard 资源是否仍可解析。
3. 检查构建报告中的资源缺失、重复和路径漂移。

后续可执行命令：
- `python3 tools/workflow_runner.py resource-compat --module-id <module_id>`

边界：
- 不重新构建资源包。
- 不修改资源路径。
- 不替 Build Agent 产出构建报告。

