# NexusLite 轻量多 Agent 工作流

## 定位
本文件描述 NexusLite 当前可执行工作流、状态机和门禁。新聊天会话首次处理本仓库任务时，应结合 `AGENTS.md`、`CHAT_WORKFLOW.md`、`DIRECTORY_TREE.txt` 和本次阶段所需 `skills/*` 文件一起读取。修改工作流相关内容时，必须先遵守 `WORKFLOW_DOC_SYNC.md`。

`console/` 提供本地只读 NexusLite Console，用于观察模块进度、产出、Bug、资源、阶段报告和归档门禁。Console 不属于状态机推进入口，不替代聊天调度层或 `tools/workflow_runner.py`。

新聊天承接流程使用 `resume` 和 `tasks/checkpoints/<module_id>.md`。模块生命周期仍由主状态机控制；聊天会话只是执行入口，可以在 checkpoint 边界切换。

## 流程总顺序
人类发起需求 → 策划草稿 → 范围自检 → 人类确认 → 定稿与切片 → 契约抽取 → 多 Agent 任务创建 → Agent 输出提交 → 一致性检查 → Unity 模块集成 → 联调 → 自测 / QA → Bug 闭环 → 兼容性检查 → 模块归档 → 复盘沉淀

## 当前主状态机
当前 `tools/workflow_runner.py` 主流程使用以下状态：

```text
drafting
sliced
contracted
developing
linkage_ready
linkage_failed
linked
qa_failed
qa_passed
compat_failed
compat_passed
archived
blocked
```

说明：
- `finalized` 是文档定稿过程中的短暂状态，`finalize` 命令会立即切片并最终进入 `sliced`。
- 一致性检查通过后直接进入 `linkage_ready`，当前不使用独立的 `consistent` 状态。
- 当前 `self-test` / `qa` 从 `linked` 直接进入 `qa_passed` 或 `qa_failed`，当前不使用独立的 `qa_testing` 状态。
- `reviewing`、`review_passed`、`review_conditional` 属于旧评审路径兼容状态；默认工作流不走四方正式审批，仅在高风险模块由人类强制开启人工评审时参考。
- `review` / `review-check` 只保留为高风险人工评审辅助入口，不是默认开发门禁；评审通过后仍必须回到 `contract-extract` → `agent-task-create` 主路径。
- `create-dev` 属于旧评审驱动开发入口，已废弃，不得用于创建正式 Agent 任务；正式任务必须由 `agent-task-create` 创建并绑定 version / slice_ids / contract_ids。

## 1. 草稿迭代阶段
- 人类提出需求，调度中枢生成 `module_id`、标题和需求摘要。
- 策划 Agent 生成四合一草稿至 `docs/draft/<module_id>.md`。
- 草稿必须覆盖 logic / art / test / network_proto。
- 一人项目必须做范围自检：模块是否可在 1-3 天内完成，是否包含复杂动画、复杂 3D、支付、账号安全、存档大改或过多未知风险。
- 草稿定稿前必须等待人类 Owner 确认。

## 2. 定稿与切片阶段
- 调度中枢执行 `finalize`。
- `finalize` 必须先执行四合一文档校验：板块完整、`module_id` 匹配、无 `TBD` / `待补充`、art 表和 network_proto 表可抽取。
- 校验通过后，草稿复制到 `docs/final/<module_id>_<version>.md`。
- 调度中枢按二级板块和三级标题生成权限切片到 `tasks/slices/<module_id>.json`。
- 模块状态进入 `sliced`。

## 3. 契约抽取
- 调度中枢执行 `contract-extract`。
- 契约来源为定稿切片。
- 当前契约类型包括：
  - `logic_item`
  - `art_asset`
  - `test_case`
  - `proto_message`
- 契约写入 `tasks/contract_table.json`。
- 模块状态进入 `contracted`。

## 4. 多 Agent 任务创建
- 调度中枢执行 `agent-task-create`。
- 每个 Agent 任务必须绑定：
  - `module_id`
  - `version`
  - `slice_ids`
  - `contract_ids`
- 当前默认创建的 Agent 任务包括：
  - client：客户端业务和协议接入
  - art：2D 美术资源
  - server：服务端和协议
  - qa：测试用例和验收
  - compat：兼容检查准备
- 模块状态进入 `developing`。
- 旧命令 `create-dev` 不得用于本阶段；它不满足当前契约绑定要求，仅作为 CLI 兼容提示保留。

## 5. Agent 产出提交
- Agent 只能读取调度中枢提供的授权切片。
- Agent 输出必须通过 `agent-output-submit` 或专用命令提交。
- 输出声明必须包含：
  - `used_slice_ids`
  - `contract_ids`
  - `output_files`
  - `version`
- 输出文件默认必须真实存在，且必须位于工作区内。
- 美术输出必须通过命名、格式和尺寸检查。
- 冒烟测试可以由人类明确允许 `--allow-missing-output`，但正式模块归档不得使用假产物。

## 6. 一致性检查
- 进入联调前必须执行 `consistency-check`。
- 检查项包括：
  - 文档版本一致
  - 切片授权一致
  - 契约覆盖完整
  - hard 美术资源已交付
  - 客户端与后端协议产出齐全
  - QA 测试契约覆盖
  - Agent 输出绑定已有任务
  - 禁止未授权契约、未授权切片和工作区外路径
- 一致性检查通过后，模块状态进入 `linkage_ready`。
- 一致性检查失败时，必须列出缺失契约和负责 Agent，不得进入联调。

## 7. Unity 模块集成阶段
模块通过一致性检查后，可以进入 Unity 模块集成。

当前可执行 Unity 阶段命令包括：
- `unity-project-ensure`
- `unity-project-create`
- `unity-flow-package-link`
- `unity-project-verify`
- `unity-sync`
- `unity-spec-validate`
- `unity-prefab-build`
- `unity-prefab-check`
- `unity-bootstrap-build`
- `unity-game-entry-build`
- `unity-launch-profile-build`
- `unity-test`
- `unity-qa`
- `unity-pipeline`

模块集成默认目标：
1. 首次进入 Unity 阶段且工作区尚未绑定 Unity 工程时，调度中枢必须询问 Owner 工程名称。
2. 获得工程名称后自动确保工作区绑定的 Unity 工程存在：按 `unity/template_project` 创建工程、引用 `unity/flow_package`、创建必需输出目录，并将初始化事实写入 `project_table`。
3. 后续模块复用同一个 Unity 工程；若工程存在且验证通过，不重复创建。
4. 将模块产物同步到配置的 Unity 工程；同步到 Unity `Assets/Game/Art/<module_id>` 的 PNG 必须自动确保按 Sprite 类型导入。
5. 校验 UI 描述和 QA 测试 spec；UI spec 中可见节点必须声明合法 `rect` 布局，避免 prefab 生成后控件全部落在默认中心点。
6. 调用已有 Unity 基础设施生成或检查模块 UI prefab，并按 UI spec 挂载业务 `PanelController`、注入 UI 字段绑定。
7. 生成或校验单一正式入口 `GameEntry.unity`，并为当前模块生成 `LaunchProfile`。
8. 执行 Unity 编译、EditMode / PlayMode 或 QA 检查。
9. 将报告写入 `tasks/unity_*_reports` 和 `tasks/stage_report_table.json`。

推荐由 Unity Agent 执行聚合命令：

```bash
python3 tools/workflow_runner.py unity-pipeline --module-id <module_id>
```

`unity-pipeline` 按顺序执行工程确保、模块同步、spec 校验、prefab 构建、prefab 检查、GameEntry 构建、LaunchProfile 生成、编译和 Unity QA。任一步失败时必须停止并记录 `blocked_step`、`blocked_reason` 和已完成步骤；不得把 `unity-sync` 成功视为 Unity 阶段完成。

Unity 阶段边界：
- Unity Agent 只能调用 `unity/` 中已有基础能力。
- 普通业务任务不得修改 `unity/`。
- 如果 `unity/` 现有能力不足，Unity Agent 必须报告阻塞项，等待人类 Owner 明确批准 Unity 基础设施修改任务。
- 正式运行入口采用单一 `GameEntry.unity` + `LaunchProfile`。业务模块不得生成长期独立 Bootstrap 场景；测试和 QA 通过 profile 指定待测模块、prefab、mock transport 和 QA spec。

## 8. 美术依赖分级校验
- hard 强依赖：必须交付才能进入联调。
- soft 弱依赖：允许占位资源，不阻塞联调。
- 归档前 soft 资源也必须处理完毕，不得隐藏遗留问题。

## 9. 联调
- 联调通过前，模块必须处于 `linkage_ready`。
- 联调通过后，模块状态进入 `linked`。
- 联调失败时，调度中枢创建 Bug，模块状态进入 `linkage_failed`。
- Bug 修复后，相关 Agent 重新提交产物，再回到一致性检查和联调。

## 10. 自测 / QA 与 Bug 闭环
- 一人项目默认走 `self-test`。
- 多人协作或高风险模块可走 QA 全测。
- 验收通过前必须先完成联调。
- fatal / serious Bug 未清零时，不能进入 `qa_passed`。
- 验收失败时，模块状态进入 `qa_failed`，并创建或更新 Bug。
- 验收通过后，模块状态进入 `qa_passed`。

## 11. 向后兼容性检查
- 归档前必须执行 `compat`。
- 兼容检查覆盖协议、配置、存档和资源路径兼容性。
- 若提供旧版 / 新版 proto 文件，调度中枢必须自动执行协议兼容检查，检查结果覆盖人工标记。
- 兼容通过后，模块状态进入 `compat_passed`。
- 兼容失败时，模块状态进入 `compat_failed`，不得归档。

## 12. 模块归档
- 归档前必须满足：
  - 一致性检查通过
  - hard / soft 美术资源均已交付或处理完毕
  - fatal / serious Bug 清零
  - 兼容检查通过
  - 当前状态为 `compat_passed` 或已归档状态
- 归档执行 `archive --module-id <module_id> --version <version>`。
- 归档成功后记录 `last_archived_version`，模块状态进入 `archived`，并解锁模块。

## 13. 复盘沉淀
- 每个模块归档后，应记录 Agent 输出质量、失败提示词、缺失契约、过重步骤和需要自动化的检查。
- 当前复盘是流程要求；是否自动写入 `retrospective_table` 取决于后续工具实现。

## 14. 新聊天恢复与上下文边界
- 新聊天继续模块时，推荐使用：

```bash
python3 tools/workflow_runner.py resume --module-id <module_id> --update-checkpoint
```

- `resume` 输出当前状态、契约完成度、Agent 任务、未关闭 Bug、最新阶段报告、阻塞项和下一步建议。
- checkpoint 写入 `tasks/checkpoints/<module_id>.md`，作为人类可读交接摘要。
- 调度中枢收到“继续模块 <module_id>”时，应读取入口工作流文档、执行 `resume`，再按当前阶段读取必要技能和产物。
- 只允许在阶段完成、状态已落表且 checkpoint 已更新后建议切换新聊天；不得在文档生成、产出提交、Unity pipeline、Bug 修复或归档执行中途提示切换。
- 当前版本 `resume` 只恢复上下文并给出下一步建议，不自动推进流程；自动推进必须由聊天调度层按确认点规则执行。

## 15. 基础设施保护边界
普通业务需求默认只允许改动：
- `docs/draft`、`docs/final` 中对应模块文档
- `tasks` 中对应模块流程表、切片、报告和测试规格
- `src/unity_client/<module_id>`
- `server`
- `proto`
- `assets/<module_id>`

普通业务需求默认禁止改动：
- `unity`
- `tools`
- `schemas`
- `auto_check`

只有人类 Owner 明确提出对应基础设施修改任务时，Agent 才能改动上述基础设施目录。基础设施修改任务必须独立处理，不得混入普通业务模块开发。

## 16. Build 阶段现状
- Build Agent 角色和技能目录已经存在。
- 当前 `workflow_runner.py` 尚未提供独立 build 命令。
- 因此 Build 阶段属于规划中的后续扩展，不能作为当前归档门禁的已实现自动步骤。

## 17. Reset 清理范围
- `reset` 会清空流程表、`docs/draft`、`docs/final`、`tasks/slices`、`tasks/test_cases`、Unity 测试规格、Unity 阶段报告、锁文件和 `config/unity_project.json` 中的 `unity_project_path`。
- `reset` 同时清空 `tasks/checkpoints`，避免旧聊天交接摘要误导新模块。
- `reset` 默认保留业务产物目录 `src`、`server`、`proto`、`assets`、`config/excel_src` 和 `config/csv_export`。
- `reset --with-outputs --clean-cache` 会额外清空上述业务产物目录并清理 Python 缓存。
