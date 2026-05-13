# NexusLite Agent Skills

技能按 Agent 分目录维护，每个技能一个独立 Markdown 文件。

目录约定：
- `scheduler/`：调度中枢 Agent 技能
- `planner/`：策划 Agent 技能
- `client/`：客户端 Agent 技能
- `art/`：美术 Agent 技能
- `qa/`：QA Agent 技能
- `server/`：后端 Agent 技能
- `unity/`：Unity 工程执行 Agent 技能
- `build/`：Unity 资源包和安装包构建 Agent 技能
- `compat/`：协议、配置、存档和资源路径兼容 Agent 技能

文件命名约定：
- `<序号>_<skill_name>.md`
- 每个 Agent 目录内保留 `README.md` 作为技能索引。

维护规则：
- 新增技能时，只在对应 Agent 目录新增单技能文件。
- 调整技能职责时，优先修改单技能文件和对应目录索引。
- 不再使用 `*_skills.md` 聚合文件。
