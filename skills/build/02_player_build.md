# player_build

agent: build
format: stage_skill

## 2. player_build
触发时机：资源构建和发布前门禁通过后，需要导出平台安装包时。

入参：
- `platform:string`，例如 `android`、`ios`、`windows`、`macos`
- `version:string`
- `build_profile:string optional`
- `channel:string optional`

出参：
- `ok:bool`
- `platform:string`
- `version:string`
- `package_path:string`
- `log_path:string`
- `report_path:string`

阶段目标：
1. 执行 Unity Player 构建。
2. 输出安装包、构建日志、包体大小和版本信息。
3. 将构建结果交给 scheduler 做状态推进，交给 QA 做安装包冒烟测试。

后续可执行命令：
- `python3 tools/workflow_runner.py unity-player-build --platform <platform> --version <version>`

边界：
- 不执行商店上传。
- 不改渠道发布配置，除非 scheduler 明确分发授权配置。
- 不决定安装包是否可发布。

