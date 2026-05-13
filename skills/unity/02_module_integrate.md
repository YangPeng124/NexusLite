# module_integrate

agent: unity
format: stage_skill

## 2. module_integrate
触发时机：模块通过 `consistency-check` 后，进入 Unity 联调前。

入参：
- `module_id:string`
- `version:string`
- `config_path:string optional`
- `stage:string optional`

出参：
- `ok:bool`
- `sync_report_path:string`
- `prefab_build_report_path:string optional`
- `prefab_check_report_path:string optional`

阶段目标：
1. 将 NexusLite 模块产物同步到 Unity 工程。
2. 生成或更新模块 UI prefab。
3. 检查 prefab 可加载、基础结构完整。
4. 输出同步和 prefab 报告。

可执行命令：
- `python3 tools/workflow_runner.py unity-sync --module-id <module_id>`
- 后续扩展：`unity-prefab-build`
- 后续扩展：`unity-prefab-check`

允许单步：
- `stage=sync`：只同步模块产物。
- `stage=prefab-build`：只生成 prefab。
- `stage=prefab-check`：只检查 prefab。
- `stage=all`：执行完整模块集成。

边界：
- 不改写四合一文档。
- 不直接修复客户端代码。
- 不决定模块是否可以联调，只向调度中枢提交报告。

