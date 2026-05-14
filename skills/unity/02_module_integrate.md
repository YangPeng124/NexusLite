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
1. 同步前自动确保工作区 Unity 工程存在、已引用 flow package 且必需目录齐全；若尚未绑定工程，返回需要工程名称的阻塞结果，由调度中枢询问 Owner。
2. 将 NexusLite 模块产物同步到 Unity 工程。
3. 校验 UI 描述和 QA 测试 spec。
4. 生成或更新模块 UI prefab。
5. 检查 prefab 可加载、基础结构完整。
6. 生成 Bootstrap 场景用于打开查看面板。
7. 输出同步、spec、prefab 和场景报告。

可执行命令：
- `python3 tools/workflow_runner.py unity-sync --module-id <module_id>`
- `python3 tools/workflow_runner.py unity-spec-validate --module-id <module_id>`
- `python3 tools/workflow_runner.py unity-prefab-build --module-id <module_id>`
- `python3 tools/workflow_runner.py unity-prefab-check --module-id <module_id>`
- `python3 tools/workflow_runner.py unity-bootstrap-build --module-id <module_id>`

允许单步：
- `stage=sync`：只同步模块产物。
- `stage=prefab-build`：只生成 prefab。
- `stage=prefab-check`：只检查 prefab。
- `stage=all`：执行完整模块集成。

边界：
- 不改写四合一文档。
- 不直接修复客户端代码。
- 不决定模块是否可以联调，只向调度中枢提交报告。
- 不修改 `unity/`。该目录是 Unity 新工程模板和流程工具包等基础设施，模块集成阶段只能调用其中已有能力。
- 如果现有 Unity 基础设施能力不足，Unity Agent 必须向调度中枢报告阻塞项，等待人类 Owner 明确批准“Unity 基础设施修改 / 升级 / 修复”任务后才能改动。
