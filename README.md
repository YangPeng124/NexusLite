# NexusLite：一人调度的轻量多 Agent 工作流

这是一个可复制的本地多 Agent 工作流骨架，面向“一人 Owner/Scheduler + 多个 AI Agent”开发小型 2D 联网游戏。它保留四合一文档、权限切片、角色分工、联调、测试、兼容和归档门禁；弱化四方审批，改用契约抽取、版本绑定、Agent 输出声明和一致性检查来保证多 Agent 产出一致。

默认开发路径不使用旧四方评审入口。`review` / `review-check` 仅作为高风险人工评审辅助命令保留；旧的 `create-dev` 入口已废弃，正式 Agent 任务必须使用 `agent-task-create` 创建。

## 快速启动

日常使用优先阅读 [CHAT_WORKFLOW.md](CHAT_WORKFLOW.md)。人类通过聊天提出需求、确认定稿和裁决风险；Python CLI 是调度中枢内部执行工具。

```bash
python3 init_db.py
python3 tools/workflow_runner.py init
python3 tools/workflow_runner.py new-module --module-id account_register --title 用户注册 --demand "实现用户名和密码注册，包含客户端校验、服务端去重、错误提示和超时处理"
python3 tools/workflow_runner.py finalize --module-id account_register
python3 tools/workflow_runner.py contract-extract --module-id account_register
python3 tools/workflow_runner.py agent-task-create --module-id account_register --priority P1
python3 tools/workflow_runner.py read-slice --module-id account_register --agent client
```

`finalize` 会执行强文档校验：四个板块必须完整，不能包含 `TBD` 或 `待补充`，美术表、测试用例和协议表必须可抽取契约。

## 常用命令

```bash
# 回归初始状态：清空任务表、草稿/定稿、切片、测试用例、Unity 测试规格、阶段报告、锁文件和 Unity 工程绑定，不删除 src/server/proto/assets/config
python3 tools/workflow_runner.py reset

# 回归初始状态并清空开发产物目录与 Python 缓存
python3 tools/workflow_runner.py reset --with-outputs --clean-cache

# 查看模块状态
python3 tools/workflow_runner.py status --module-id account_register
python3 tools/workflow_runner.py resume --module-id account_register --update-checkpoint

# 契约抽取与多 Agent 任务
python3 tools/workflow_runner.py contract-list --module-id account_register
python3 tools/workflow_runner.py agent-task-create --module-id account_register --priority P1

# Agent 输出提交，--output 指向的文件必须真实存在且在工作区内
python3 tools/workflow_runner.py art-generate --module-id account_register
python3 tools/workflow_runner.py agent-output-submit --module-id account_register --agent art --contract-id account_register_art_RegisterButton --output assets/RegisterButton.png
python3 tools/workflow_runner.py agent-output-submit --module-id account_register --agent server --contract-id account_register_proto_C2S_RegisterReq --output server/register_api.py
python3 tools/workflow_runner.py agent-output-submit --module-id account_register --agent client --contract-id account_register_proto_C2S_RegisterReq --output src/RegisterView.cs
python3 tools/workflow_runner.py consistency-check --module-id account_register

# 提交资产状态
python3 tools/workflow_runner.py asset-submit --module-id account_register --asset-id RegisterButton --path assets/RegisterButton.png --dependency-level hard --status 已交付
python3 tools/workflow_runner.py asset-check --module-id account_register

# 联调、QA、兼容、归档
python3 tools/workflow_runner.py linkage --module-id account_register --pass-result true
python3 tools/workflow_runner.py self-test --module-id account_register --pass-result true --comment "自测通过"
python3 tools/workflow_runner.py compat --module-id account_register --old-proto proto/account_register_v1.proto --new-proto proto/account_register_v2.proto
python3 tools/workflow_runner.py archive --module-id account_register --version v0.1.0

# Unity 工程同步与检查
python3 tools/workflow_runner.py unity-project-ensure --project-name MyUnityProject
python3 tools/workflow_runner.py unity-project-create --project-path /Users/camera/WorkSpace/MyUnityProject
python3 tools/workflow_runner.py unity-flow-package-link --project-path /Users/camera/WorkSpace/MyUnityProject
python3 tools/workflow_runner.py unity-project-verify
python3 tools/workflow_runner.py unity-sync --module-id account_register
python3 tools/workflow_runner.py unity-spec-validate --module-id account_register
python3 tools/workflow_runner.py unity-prefab-build --module-id account_register
python3 tools/workflow_runner.py unity-prefab-check --module-id account_register
python3 tools/workflow_runner.py unity-bootstrap-build --module-id account_register
python3 tools/workflow_runner.py unity-game-entry-build --module-id account_register
python3 tools/workflow_runner.py unity-launch-profile-build --module-id account_register
python3 tools/workflow_runner.py unity-test --module-id account_register --mode compile
python3 tools/workflow_runner.py unity-qa --module-id account_register
python3 tools/workflow_runner.py unity-pipeline --module-id account_register
```

高风险模块如需人工评审，可使用 `review` / `review-check` 记录评审意见；评审通过后仍回到 `contract-extract` 和 `agent-task-create`。不要使用 `create-dev` 创建开发任务。

真实开发默认不允许假产物路径。仅做纯流程冒烟时，可以在 `agent-output-submit` 使用 `--allow-missing-output`，但这不应用于实际模块归档。

`unity-sync` 会在同步模块前自动执行 `unity-project-ensure`。若工作区尚未绑定 Unity 工程，调度中枢必须先询问 Owner 工程名称，再用 `unity-project-ensure --project-name <name>` 按 `unity/template_project` 创建工程、引用 `unity/flow_package`、创建必需输出目录，并在 `tasks/project_table.json`、`tasks/unity_project_reports` 和 `tasks/stage_report_table.json` 中记录结果。

进入 Unity 集成时优先使用 `unity-pipeline`，由 Unity Agent 串行执行工程确保、模块同步、UI/QA spec 校验、prefab 生成和检查、`GameEntry.unity` 构建、LaunchProfile 生成、Unity 编译和 Unity QA。若任一步失败，pipeline 报告会记录阻塞步骤，不会把 `unity-sync` 成功当作 Unity 阶段完成。UI spec 的可见节点必须声明合法 `rect`；同步到 Unity Art 目录的 PNG 会自动确保按 Sprite 导入。

## NexusLite Console

Console 是本地只读工作流看板，用于查看模块进度、契约完成度、Agent 产出、Bug、美术资源、阶段报告和归档门禁。它不推进流程，也不直接修改 `tasks/*.json`。

```bash
python3 console/server/app.py
```

## 新聊天继续模块

新聊天不依赖上一轮聊天历史。继续模块时使用：

```text
继续模块 account_register，自动推进到下一个需要我确认的节点。
```

调度中枢会调用：

```bash
python3 tools/workflow_runner.py resume --module-id account_register --update-checkpoint
```

`resume` 会输出当前状态、契约完成度、Agent 任务、未关闭 Bug、最新阶段报告和下一步建议，并更新 `tasks/checkpoints/<module_id>.md`。checkpoint 是人类可读交接摘要，`reset` 会清空它。

然后打开：

```text
http://localhost:8765/
```

## 本地密钥配置

需要调用外部模型能力时，使用本地 `.env` 保存密钥，不把真实密钥提交到仓库。

```bash
cp .env.example .env
```

然后在 `.env` 中填写：

```text
OPENAI_API_KEY=你的_key
NEXUSLITE_IMAGE_PROVIDER=openai
NEXUSLITE_IMAGE_MODEL=图片模型名称
```

`.env` 已加入 `.gitignore`，只提交 `.env.example` 模板。

## 硬门禁

- 文档定稿禁止占位内容，`module_id` 必须匹配命令参数。
- Agent 只能提交任务绑定的 `contract_id` 和授权 `slice_id`。
- 所有输出文件默认必须存在，并且必须位于工作区内。
- 美术 Agent 提交的资源会校验文件存在、扩展名、命名和图片尺寸。
- 美术 Agent 可用 `art-generate` 根据 art 契约生成 2D PNG 素材，适合 UI、按钮、输入框、背景、图标和占位资源。
- `linkage` 必须先通过 `consistency-check`。
- `self-test` / `qa` 必须先通过联调。
- `compat` 必须先通过自测；传入 proto 文件时会自动执行兼容检查。
- `archive` 必须在 `compat_passed` 后执行，且 fatal / serious Bug 清零。

## 目录说明

- `docs/template`：四合一需求模板
- `docs/draft`：草稿文档
- `docs/final`：定稿文档
- `tasks`：本地流程数据表，包含契约、Agent 输出、Bug、资产和兼容记录
- `tasks/stage_report_table.json`：Unity、Build、Compat 等阶段报告索引
- `tasks/slices`：权限切片结果
- `schemas`：JSON 表结构约束
- `tools`：流程执行器、切片器、权限读取器、表校验器
- `auto_check`：协议兼容、资源规范、依赖扫描工具
- `skills`：各 Agent 技能接口定义，Unity 工程执行能力由 `skills/unity` 维护
- `config/unity_project.json`：Unity 工程路径、同步目录和 batchmode 配置
- `tools/unity_adapter.py`：Unity 工程同步和检查适配器，包含 UI 布局 spec 校验和 Art PNG Sprite 导入保障
- `unity/template_project`：轻量 Unity 模板工程骨架
- `unity/flow_package`：Unity 流程工具包，包含 Editor 工具、测试基座、运行时公共组件、GameEntry / LaunchProfile 和 prefab controller 绑定能力

## 设计边界

本仓库提供的是本地可执行工作流，不直接替代 Unity 工程。真正接入 Unity 时，需要把业务目录、Proto 生成路径、资源导入路径、自动测试和构建命令映射到具体项目结构。
