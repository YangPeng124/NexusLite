# NexusLite 工作流文档同步规则

## 目标
工作流规则分散在章程、流程说明、聊天规范、目录说明、技能文件和 CLI 中。任何修改工作流相关内容时，必须同步检查受影响文档，避免 `PLAN.md`、`CHAT_WORKFLOW.md`、`DIRECTORY_TREE.txt`、`skills/*` 与实际流程不一致。

## 单一职责
- `AGENTS.md`：最高优先级章程，维护角色、权限、禁止事项和基础设施保护规则。
- `PLAN.md`：流程事实源，维护阶段顺序、状态机、门禁、当前已落地 / 未落地能力。
- `CHAT_WORKFLOW.md`：聊天调度入口，维护人类常用指令、调度中枢动作、确认点、回复格式和业务任务边界。
- `DIRECTORY_TREE.txt`：目录事实源，维护目录用途、产物目录和基础设施目录说明。
- `skills/*`：阶段执行细则，维护各 Agent / 阶段的输入、输出、命令和边界。
- `tools/workflow_runner.py`：当前可执行 CLI 命令和状态转换事实源。

## 必须同步检查的场景

### 1. 修改角色、权限、禁止目录或基础设施保护
必须检查并按需更新：
- `AGENTS.md`
- `CHAT_WORKFLOW.md`
- `PLAN.md`
- `DIRECTORY_TREE.txt`
- 相关 `skills/*`

### 2. 修改流程阶段、状态机或门禁
必须检查并按需更新：
- `PLAN.md`
- `CHAT_WORKFLOW.md`
- `skills/scheduler/*`
- 相关 Agent 技能文件
- `README.md`
- `tools/workflow_runner.py`

### 3. 修改目录结构、产物路径或同步路径
必须检查并按需更新：
- `DIRECTORY_TREE.txt`
- `CHAT_WORKFLOW.md`
- `PLAN.md`
- `config/*`
- `tools/*`
- 相关 `skills/*`

### 4. 修改 Unity 流程
必须检查并按需更新：
- `PLAN.md`
- `CHAT_WORKFLOW.md`
- `DIRECTORY_TREE.txt`
- `skills/scheduler/21_dispatch_unity_stage.md`
- `skills/unity/*`
- `config/unity_project.json`
- `tools/unity_adapter.py`

### 5. 修改 CLI 命令或命令参数
必须检查并按需更新：
- `README.md`
- `CHAT_WORKFLOW.md`
- `PLAN.md`
- `skills/scheduler/*`
- 相关 Agent 技能文件
- `DIRECTORY_TREE.txt`

### 5.1 修改新聊天恢复、checkpoint 或上下文交接规则
必须检查并按需更新：
- `AGENTS.md`
- `PLAN.md`
- `CHAT_WORKFLOW.md`
- `DIRECTORY_TREE.txt`
- `README.md`
- `tools/workflow_runner.py`
- `init_db.py`
- `skills/scheduler/*`

### 6. 新增或删除 Agent 技能目录
必须检查并按需更新：
- `AGENTS.md`
- `CHAT_WORKFLOW.md`
- `DIRECTORY_TREE.txt`
- `skills/README.md`
- 对应角色目录下的 `README.md`
- `PLAN.md`

## 修改工作流时的固定动作
1. 先判断本次修改属于哪些场景。
2. 按上面的清单读取受影响文件。
3. 更新所有受影响文档。
4. 最后检查 `git diff --stat`，确认没有遗漏明显相关文件。
5. 在最终回复中说明同步更新了哪些文档，以及哪些文件检查后无需修改。

## 禁止事项
- 禁止只改 `AGENTS.md` 而不检查 `PLAN.md`、`CHAT_WORKFLOW.md` 和 `DIRECTORY_TREE.txt`。
- 禁止只改 `workflow_runner.py` 而不检查用户文档和相关技能文件。
- 禁止只改某个 Agent 技能而不检查调度中枢分发说明。
- 禁止把普通业务需求的规则改动混入基础设施规则修改，除非人类 Owner 明确批准。
