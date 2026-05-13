# dispatch_compat_stage

agent: scheduler
format: stage_dispatch_skill

## 23. dispatch_compat_stage
触发时机：QA 通过后、模块归档前、资源包构建后或兼容风险需要单独检查时。

入参：
- `stage:string`，可选 `proto_compat`、`config_save_compat`、`resource_path_compat`
- `module_id:string optional`
- `version:string optional`
- `old_path:string optional`
- `new_path:string optional`
- `report_path:string optional`

出参：
- `ok:bool`
- `compat_task:string`
- `compatible:bool`
- `break_changes:array`
- `warnings:array`

职责：
1. 检查当前流程是否允许执行兼容任务。
2. 将具体兼容检查分发给 Compat Agent。
3. 回收 Compat Agent 输出。
4. 根据兼容结果推进 `compat_passed` / `compat_failed` 或阻塞归档。

分发映射：
- `proto_compat` → `skills/compat/01_proto_compat.md`
- `config_save_compat` → `skills/compat/02_config_save_compat.md`
- `resource_path_compat` → `skills/compat/03_resource_path_compat.md`

调度规则：
- scheduler 只做兼容门禁、任务分发和状态更新。
- Compat Agent 只执行检查和报告，不修改协议、配置、存档或资源路径。

可用底层命令：
- `python3 tools/workflow_runner.py compat --module-id <module_id> --old-proto <old> --new-proto <new>`
- 后续扩展：`config-compat`
- 后续扩展：`save-compat`
- 后续扩展：`resource-compat`

