# unity_project_sync

agent: scheduler
format: single_skill

## 21. unity_project_sync
触发时机：`consistency-check` 通过后，进入 Unity 联调前

入参：
- `module_id:string`
- `config_path:string optional`
- `mode:string optional`

出参：
- `ok:bool`
- `report_path:string`
- `copied_count:number`
- `log_path:string optional`

作用：
1. 调用 `unity-sync` 将 NexusLite 中的模块产物同步到 Unity 工程。
2. 调用 `unity-test` 执行 Unity batchmode 编译检查或测试。
3. 将同步和检查报告写入 `tasks/unity_sync_reports` 与 `tasks/unity_check_reports`。

默认产物来源：
- `src/unity_client/<module_id>/Business`
- `src/unity_client/<module_id>/Scripts`
- `src/unity_client/<module_id>/UI`
- `src/unity_client/<module_id>/Generated/Proto`
- `src/unity_client/<module_id>/Config`
- `assets/<module_id>`
- `proto/generated/csharp/<module_id>`

默认 Unity 落点由 `config/unity_project.json` 决定。
