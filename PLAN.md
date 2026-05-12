# NexusLite 轻量多 Agent 工作流

## 流程总顺序
人类发起需求 → 策划草稿 → 范围自检 → 人类确认 → 定稿 → 切片 → 契约抽取 → 多 Agent 任务创建 → Agent 输出提交 → 一致性检查 → 联调 → 自测 / QA → Bug 闭环 → 兼容性检查 → 模块归档 → 复盘沉淀

## 模块状态机
固定状态枚举：

```text
drafting
finalized
sliced
contracted
developing
consistent
linkage_ready
linkage_failed
linked
qa_testing
qa_failed
qa_passed
compat_failed
compat_passed
archived
blocked
```

## 1. 草稿迭代阶段
- 人类提需求，策划 Agent 生成四合一草稿至 `docs/draft`。
- 草稿必须覆盖 logic / art / test / network_proto。
- 一人项目必须做范围自检：模块是否可在 1-3 天内完成，是否包含复杂动画、复杂 3D 或过多未知风险。

## 2. 定稿处理阶段
- 调度中枢迁移文档至 `docs/final`，执行格式校验。
- 按三级标题切片，打权限标签，生成版本号。

## 3. 契约抽取
- 调度中枢从定稿切片抽取契约项。
- 契约类型包括：`logic_item`、`art_asset`、`test_case`、`proto_message`。
- 每个 Agent 的任务必须绑定 `module_id`、`version`、`slice_ids` 和 `contract_ids`。

## 4. 多 Agent 产出阶段
- 调度中枢按契约创建 Agent 任务。
- Agent 只读取授权切片，输出必须声明使用的切片、版本、完成的契约和产物路径。
- 默认不走四方正式审批；高风险模块可人工开启评审。

## 5. 一致性检查
- 进入联调前必须通过一致性检查。
- 检查项：文档版本一致、切片授权一致、契约覆盖、hard 美术资源交付、客户端与后端协议产出齐全、QA 测试契约覆盖。
- Agent 输出必须绑定已有任务，禁止提交未授权契约、未授权切片或工作区外路径。
- 输出文件默认必须真实存在；美术输出必须通过命名、格式和图片尺寸检查。

## 6. 美术依赖分级校验
- hard 强依赖：必须交付才能联调。
- soft 弱依赖：允许占位资源，不阻塞联调。
- 归档前 soft 必须替换为正式资源。

## 7. 验收与 Bug 闭环
- 一人项目默认走 self-test；多人或高风险模块可走 QA 全测。
- 致命 / 严重 Bug 未修复，不准进入归档。

## 8. 向后兼容性检查
- 归档前自动检查：协议、配置、存档、资源路径兼容性。
- 破坏性变更必须标记，禁止静默上线。
- 若提供旧版 / 新版 proto 文件，调度中枢必须自动执行协议兼容检查，检查结果覆盖人工标记。

## 9. 模块归档
- 调度中枢执行交付物校验，全部齐全则冻结版本。
- 解锁模块，流程闭环。

## 10. 复盘沉淀
- 每个模块归档后记录 Agent 输出质量、失败提示词、缺失契约、过重步骤和需要自动化的检查。
