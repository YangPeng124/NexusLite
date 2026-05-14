# runtime_verify

agent: unity
format: stage_skill

## 3. runtime_verify
触发时机：Unity 模块集成完成后，进入联调、QA 或归档门禁前。

入参：
- `module_id:string`
- `mode:string`，可选 `compile`、`editmode`、`playmode`、`qa`
- `config_path:string optional`
- `execute_method:string optional`

出参：
- `ok:bool`
- `mode:string`
- `returncode:number`
- `log_path:string`
- `report_path:string`

阶段目标：
1. 执行 Unity 编译检查。
2. 执行 EditMode / PlayMode 测试。
3. 读取 QA UI 测试 spec，并基于 GameEntry + LaunchProfile 执行 Unity QA。
4. 收集 Unity Console / batchmode 日志，输出验证报告。

可执行命令：
- `python3 tools/workflow_runner.py unity-test --module-id <module_id> --mode compile`
- `python3 tools/workflow_runner.py unity-test --module-id <module_id> --mode editmode`
- `python3 tools/workflow_runner.py unity-test --module-id <module_id> --mode playmode`
- `python3 tools/workflow_runner.py unity-qa --module-id <module_id>`
- `python3 tools/workflow_runner.py unity-pipeline --module-id <module_id>`

允许单步：
- `mode=compile`：只做编译检查。
- `mode=editmode`：只跑 EditMode 测试。
- `mode=playmode`：只跑 PlayMode 测试。
- `mode=qa`：执行 QA UI/逻辑测试。

边界：
- 不负责生成测试用例，测试用例由 QA Agent 产出。
- 不修复失败代码，只提交失败报告和日志摘要。
