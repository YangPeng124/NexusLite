# config_save_compat

agent: compat
format: stage_skill

## 2. config_save_compat
触发时机：配置表、存档字段、客户端本地数据结构发生变化时。

入参：
- `module_id:string`
- `old_config:string optional`
- `new_config:string optional`
- `old_save_schema:string optional`
- `new_save_schema:string optional`

出参：
- `compatible:bool`
- `break_changes:array`
- `warnings:array`
- `migration_required:bool`
- `report_path:string optional`

阶段目标：
1. 检查配置字段删除、改名、类型变化和默认值缺失。
2. 检查存档字段兼容、迁移需求和降级风险。
3. 输出配置 / 存档兼容性摘要。

后续可执行命令：
- `python3 tools/workflow_runner.py config-compat --module-id <module_id>`
- `python3 tools/workflow_runner.py save-compat --module-id <module_id>`

边界：
- 不修改配置源文件。
- 不实现迁移代码。
- 不替 QA 执行回归测试。

