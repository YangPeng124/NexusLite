# proto_compat

agent: compat
format: stage_skill

## 1. proto_compat
触发时机：QA 通过后、模块归档前、协议文件发生变化时。

入参：
- `module_id:string`
- `old_proto:string optional`
- `new_proto:string optional`
- `version:string optional`

出参：
- `compatible:bool`
- `break_changes:array`
- `warnings:array`
- `need_hotfix:bool`
- `report_path:string optional`

阶段目标：
1. 检查协议消息、字段编号、字段类型和删除字段风险。
2. 识别破坏性变更。
3. 输出兼容检查结果到 `compat_check_table`。

可执行命令：
- `python3 tools/workflow_runner.py compat --module-id <module_id> --old-proto <old> --new-proto <new>`

边界：
- 不修改 proto 文件。
- 不生成服务端或客户端代码。
- 不决定是否归档，只提交兼容结果给 scheduler。

