# build_report

agent: build
format: stage_skill

## 3. build_report
触发时机：资源构建或安装包构建完成后。

入参：
- `report_path:string`
- `log_path:string optional`
- `artifact_path:string optional`

出参：
- `ok:bool`
- `summary:string`
- `errors:array`
- `warnings:array`
- `artifact_info:object`

阶段目标：
1. 解析构建日志。
2. 汇总构建产物路径、大小、hash、版本和平台信息。
3. 标记 fatal / serious / warning 类问题。
4. 生成给 scheduler、QA、compat 使用的统一构建摘要。

后续可执行命令：
- `python3 tools/workflow_runner.py build-report-check --report <path>`

边界：
- 不重新执行构建。
- 不修改构建产物。
- 不替 QA 做安装包冒烟测试。

