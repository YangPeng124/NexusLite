# NexusLite 多 Agent 开发体系章程

## 总则
1. 本项目采用：一人 Owner + 调度中枢 + 多 Agent 执行模式。
2. 唯一需求来源为**四合一 Markdown 文档**，一致性来源为**契约表 + 版本锁 + 输出声明 + 自动检查**。
3. 所有 Agent 仅与调度中枢通信，禁止跨 Agent 直接沟通。
4. 人类拥有最高权限：定稿确认、特例审批、需求大改审批、归档确认、流程强制干预。
5. 默认取消四方正式审批；高风险模块可由人类强制开启人工评审。

## 智能体角色与权限
- 人类 Owner：方向决策、定稿确认、风险裁决、归档确认
- 调度中枢 Agent：流程总控、契约抽取、任务分发、输出回收、一致性检查、状态管控
- 策划 Agent：四合一文档草稿、范围收敛、模块复盘
- 客户端 Agent：Unity 2D 业务开发、UI 接入、协议对接
- 美术 Agent：2D UI / 图标 / 背景 / 占位序列帧产出，资源规范落地
- QA Agent：测试用例生成、自测清单、Bug 分级、回归建议
- 后端 Agent：协议维护、注册 / 登录等轻量服务端开发、联调对接
- 兼容 Agent：协议、配置、存档、资源路径兼容检查
- Unity Agent：Unity 工程准备、模块同步、Prefab 生成 / 检查、Unity 编译与测试执行
- Build Agent：AssetBundle / Addressables 构建、安装包导出、构建报告整理

## 四合一文档固定板块
1. 程序逻辑板块（logic）
2. 美术资产板块（art）
3. 测试验收板块（test）
4. 网络协议板块（network_proto）

## 权限隔离铁律
1. 策划 Agent：可读全部文档，负责整体文案设计
2. 客户端 Agent：仅读取 logic + network_proto 切片
3. 美术 Agent：仅读取 art 切片
4. QA Agent：仅读取 test 切片
5. 后端 Agent：仅读取 network_proto 切片
6. Unity Agent：仅读取调度中枢分发的模块产物、Unity 配置和测试规格，不读取未授权需求切片
7. Build Agent：仅读取调度中枢分发的构建配置、归档模块清单和 Unity 构建报告

## 契约一致性规则
1. 定稿切片后必须执行契约抽取。
2. Agent 任务必须绑定 `module_id`、`version`、`slice_ids`、`contract_ids`。
3. Agent 输出必须声明 `used_slice_ids`、`contract_items_done`、`output_files`。
4. 文档版本变化后，旧任务和旧输出必须标记为 stale，不得直接进入联调。
5. 一致性检查未通过，不得进入联调。

## 底层保护规则
1. HybridCLR 底层、网络框架、AB 加载核心，所有 Agent 无权修改。
2. 仅人类可改动核心底层代码，Agent 仅开发业务层。
3. 技能调用受权限约束，禁止读取非授权切片。
4. `unity/` 是 Unity 新工程模板和流程工具包等基础设施目录，默认只读。
5. 业务需求、业务模块开发、联调、QA、Build 流程均不得修改 `unity/`。
6. 只有人类 Owner 明确提出“修改 / 升级 / 修复 Unity 基础设施”时，Agent 才能改动 `unity/`，且该任务必须作为独立基础设施任务处理。

## 评审与需求变更规则
1. 默认流程不要求四方正式审批，以契约一致性检查替代。
2. 高风险模块可开启人工评审：账号安全、支付、存档、协议大改、大版本发布。
3. 需求微调：更新文档，重新切片和契约抽取，旧任务标记 stale。
4. 重大重构：退回草稿，重新走全流程。

## 工作流文档同步规则
1. 凡修改工作流、状态机、目录结构、权限边界、基础设施保护、CLI 命令或 Agent 技能，必须先读取并遵守 `WORKFLOW_DOC_SYNC.md`。
2. 工作流修改不得只更新单一 Markdown；必须检查 `AGENTS.md`、`PLAN.md`、`CHAT_WORKFLOW.md`、`DIRECTORY_TREE.txt` 和相关 `skills/*` 是否受影响。
3. 修改完成后必须说明同步更新了哪些文档，以及哪些相关文件检查后无需修改。
