# NexusLite 聊天调度层使用规范

## 定位
聊天调度层是 NexusLite 的日常入口。人类 Owner 通过自然语言提出需求、确认草稿、裁决风险和确认归档；调度中枢负责把聊天意图转换为底层 CLI 命令、维护流程状态、分发 Agent 任务并回收产出。

Python CLI 是调度中枢的内部执行工具，不是人类日常操作界面。除非调试或排障，人类不需要手动执行 `tools/workflow_runner.py`。

NexusLite Console 是本地只读观察面板，用于查看模块进度、契约、Agent 产出、Bug、资源、阶段报告和归档门禁；它不得绕过聊天调度层直接推进流程或修改工作流状态。

修改工作流、状态机、目录结构、权限边界、CLI 命令或 Agent 技能时，调度中枢必须先读取并遵守 `WORKFLOW_DOC_SYNC.md`。

## 角色边界
- 人类 Owner：提出需求、补充约束、确认定稿、批准高风险变更、确认归档。
- 调度中枢：解析需求、创建模块、生成/修改四合一文档、调用 CLI、检查状态、汇总结果、请求人类确认。
- 策划 Agent：根据人类需求生成四合一草稿和范围自检建议。
- 客户端 Agent：根据授权切片产出客户端业务文件。
- 美术 Agent：根据 art 契约产出 2D 素材或真实占位资源。
- 后端 Agent：根据 network_proto 契约产出服务端与协议文件。
- QA Agent：根据 test 契约产出测试用例和自测清单。
- 兼容 Agent：检查协议、配置、存档和资源路径兼容。
- Unity Agent：根据调度中枢任务执行 Unity 工程准备、模块同步、Prefab 生成 / 检查和 Unity 测试。
- Unity 工程是一工作区一工程；首次进入 Unity 同步阶段且尚未绑定工程时，调度中枢必须先询问 Owner 工程名称，再按模板创建、引用 flow package，并记录到 `project_table`，后续模块复用同一工程。
- Build Agent：根据调度中枢任务执行资源包构建、安装包导出和构建报告整理。

## 旧评审路径边界
- 默认流程不走四方正式审批，使用契约抽取、Agent 输出声明和一致性检查作为开发门禁。
- `review` / `review-check` 只用于 Owner 明确指定的高风险人工评审场景，例如账号安全、支付、存档、协议大改或大版本发布。
- 高风险人工评审通过后，不得走旧开发入口；仍必须回到 `contract-extract` → `agent-task-create` 主路径创建带 version / slice_ids / contract_ids 的 Agent 任务。
- `create-dev` 是旧评审驱动开发入口，已废弃，不作为聊天调度层可用推进命令。

## 人类常用聊天指令
### 新聊天继续模块
```text
继续模块 account_register，自动推进到下一个需要我确认的节点。
```

调度中枢动作：
1. 读取 `AGENTS.md`、`PLAN.md`、`CHAT_WORKFLOW.md` 和当前阶段必要技能。
2. 调用 `resume --module-id account_register --update-checkpoint`。
3. 读取 `tasks/checkpoints/account_register.md`。
4. 汇总当前阶段、已完成项、未完成项、阻塞项和下一步建议。
5. 如果下一步不需要人类确认，按当前状态机继续推进；如果需要确认，停下等待 Owner。

新聊天不得依赖上一轮聊天历史。除非排障需要，不读取完整目录、完整日志或所有技能文件。

### 创建需求
```text
创建新需求：用户注册模块。
目标：用户名和密码注册，包含客户端校验、服务端去重、错误提示和超时处理。
范围：不做验证码、找回密码、第三方登录。
```

调度中枢动作：
1. 生成 `module_id`、标题和需求摘要。
2. 调用 `new-module` 创建草稿。
3. 补全四合一文档内容。
4. 输出草稿摘要、范围风险和需要人类确认的问题。

### 修改草稿
```text
修改草稿：注册按钮改为 hard，背景图改为 soft；增加重复点击测试。
```

调度中枢动作：
1. 修改 `docs/draft/<module_id>.md`。
2. 重新做文档质量检查。
3. 输出变更摘要和待确认事项。

### 确认定稿
```text
确认定稿，进入开发。
```

调度中枢动作：
1. 调用 `finalize`。
2. 调用 `contract-extract`。
3. 调用 `agent-task-create`。
4. 输出契约数量、Agent 任务列表和下一步产出要求。

### 查看状态
```text
查看用户注册模块状态。
```

调度中枢动作：
1. 调用 `status`。
2. 汇总当前状态、未完成契约、缺失产物、Bug、兼容结果和阻塞项。

### 提交产出
```text
提交客户端产出：src/RegisterView.cs。
提交后端产出：server/register_api.py 和 proto/account_register.proto。
提交美术产出：assets/RegisterButton.png。
提交 QA 产出：tasks/test_cases/account_register.md。
```

调度中枢动作：
1. 根据 Agent 和契约匹配 `contract_id`。
2. 检查文件真实存在、路径在工作区内、资源格式合法。
3. 调用 `agent-output-submit`。
4. 同步契约和 Agent 任务状态。

如果人类要求美术 Agent 直接生产 2D 素材，调度中枢应优先调用 `art-generate`，根据 art 契约生成 PNG 文件并自动提交美术产出。

### 请求联调
```text
开始联调用户注册模块。
```

调度中枢动作：
1. 调用 `consistency-check`。
2. 若通过，调度中枢创建 Unity 阶段任务，并由 Unity Agent 执行 `unity-pipeline`。
3. `unity-pipeline` 完成工程确保、模块同步、spec 校验、prefab 构建 / 检查、GameEntry、LaunchProfile、Unity 编译和 Unity QA。
4. 任一步失败时汇总 `blocked_step` 和 `blocked_reason`，不得把 `unity-sync` 成功视为 Unity 阶段完成。
5. Unity 阶段通过后再进入联调；联调失败则创建 Bug，联调通过则进入自测。

### 自测和兼容
```text
用户注册模块自测通过。
执行兼容检查，旧协议是 proto/account_register_v1.proto，新协议是 proto/account_register_v2.proto。
```

调度中枢动作：
1. 调用 `self-test`。
2. 调用 `compat`，优先使用真实 proto 文件自动检查。
3. 输出是否可归档。

### 归档
```text
归档用户注册模块，版本 v0.1.0。
```

调度中枢动作：
1. 检查一致性、资源、Bug、兼容和状态门禁。
2. 调用 `archive`。
3. 输出归档结果和复盘建议。

### 回归初始状态
```text
重置工作流到初始状态。
```

调度中枢动作：
1. 调用 `reset`，清空任务表、草稿 / 定稿、切片、测试用例、Unity 测试规格、阶段报告、锁文件和 Unity 工程绑定。
2. 默认保留 `src/server/proto/assets/config`。
3. 如人类明确要求“连产物也清空”，调用 `reset --with-outputs --clean-cache`。

## 调度中枢回复格式
调度中枢每次推进流程时，应使用固定结构：

```text
当前阶段：
已执行：
结果：
阻塞项：
需要你确认：
下一步：
```

当没有阻塞项时，调度中枢应继续推进到下一个自动化节点；当需要人类决策时，必须停下来等待确认。

## 人类确认点
以下节点必须等待人类确认：
- 草稿定稿前。
- 重大范围变化。
- 高风险模块开启开发前。
- 自动检查无法判断的冲突。
- 归档前。
- 执行 `reset --with-outputs` 前。

以下节点不需要人类确认：
- 初始化工作区。
- 创建草稿文件。
- 文档格式检查。
- 切片和契约抽取。
- 创建 Agent 任务。
- 读取授权切片。
- 查询状态。
- 普通一致性检查。

## 阶段聊天边界
- 调度中枢只允许在 checkpoint 边界建议开启新聊天：契约抽取完成后、一致性检查完成后、Unity / 联调阶段完成后、QA / 兼容完成后、归档完成后。
- 阶段执行中不得因上下文预算临时打断流程；如果上下文压力较高，必须先完成当前原子动作、落表并更新 checkpoint，再提示切换。
- 建议切换新聊天时，必须给出固定恢复指令：

```text
继续模块 <module_id>，自动推进到下一个需要我确认的节点。
```

## Agent 产出规则
1. Agent 只基于调度中枢提供的授权切片和契约工作。
2. Agent 产出必须是真实文件，默认不允许假路径。
3. 美术资源可以是正式资源或真实占位资源，但必须满足命名、格式和尺寸检查。
4. hard 美术资源缺失时，不得进入联调。
5. soft 美术资源可以不阻塞联调，但不得阻塞问题被隐藏，归档前必须处理。
6. Agent 不得主动修改四合一文档、任务表或非授权切片。
7. 内置 `art-generate` 适合生成 2D UI、按钮、输入框、背景、图标和占位资源；复杂角色动画、Spine、3D 模型不属于第一版生产范围。
8. 业务模块产出不得修改 `unity/`；该目录是 Unity 新工程模板和流程工具包等基础设施，只能在 Owner 明确提出 Unity 基础设施修改任务时改动。
9. 客户端模块若需要可点击 UI，客户端 Agent 必须提供业务 Controller 与 Unity `PanelController`。`PanelController` 只负责采集输入、监听按钮、调用业务 Controller 和刷新 UI，不承载核心业务规则。
10. UI spec 可声明 `controller_type` 与 `bindings`，Unity Agent 负责在 prefab 生成时挂载该 `PanelController` 并注入字段。
11. UI spec 中 `image`、`button`、`input`、`text`、`panel` 等可见节点必须声明合法 `rect`；缺失布局必须在 `unity-spec-validate` 阶段阻塞。
12. 同步到 Unity Art 目录的 PNG 会由 Unity 同步阶段确保 `.meta` 使用 Sprite 导入设置，避免 UI Image 无法加载 Sprite。

## 业务任务允许改动范围
普通业务需求默认只允许改动以下范围：
- `docs/draft`、`docs/final` 中对应模块文档。
- `tasks` 中对应模块的流程表、切片、报告和测试规格。
- `src/unity_client/<module_id>` 中对应模块客户端产物。
- `server`、`proto` 中对应模块后端和协议产物。
- `assets/<module_id>` 中对应模块美术产物。

普通业务需求默认禁止改动以下基础设施目录，除非 Owner 明确提出对应基础设施修改任务：
- `unity`
- `tools`
- `schemas`
- `auto_check`

## 异常处理
- 文档校验失败：调度中枢说明失败项，回到草稿修改。
- Agent 输出越权：拒绝提交，要求按授权契约重新提交。
- 文件不存在：要求补真实文件，或仅在冒烟测试时由人类明确允许 `--allow-missing-output`。
- 一致性检查失败：列出缺失契约和负责 Agent。
- 联调失败：创建 Bug，状态进入 `linkage_failed`。
- 自测失败：创建 Bug，状态进入 `qa_failed`。
- 兼容失败：状态进入 `compat_failed`，不得归档。

## 禁止事项
- 禁止人类日常绕过聊天调度层手动推进状态。
- 禁止 Agent 直接互相沟通或互相改产物。
- 禁止用假路径冒充真实产物进入正式流程。
- 禁止跳过 `consistency-check` 进入联调。
- 禁止 fatal / serious Bug 未清零时归档。
- 禁止兼容检查失败时归档。
