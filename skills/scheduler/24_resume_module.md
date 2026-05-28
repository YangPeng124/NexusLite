# resume_module

agent: scheduler
format: single_skill

## 24. resume_module
触发时机：新聊天收到“继续模块 <module_id>”或需要恢复模块上下文  
入参：module_id:string  
出参：resume_context:object, next_action:object  
作用：通过 `workflow_runner.py resume --module-id <module_id> --update-checkpoint` 恢复模块当前状态、阻塞项和下一步建议。

执行规则：
1. 先读取工作流入口文档和当前阶段必要技能，不读取完整目录。
2. 调用 `resume` 获取当前状态、契约完成度、Agent 任务、未关闭 Bug、最新阶段报告和下一步建议。
3. 读取 `tasks/checkpoints/<module_id>.md` 作为人类可读交接摘要。
4. 如果下一步不需要 Owner 确认，按状态机继续推进；如果需要确认，停止并请求 Owner 裁决。
5. 不得依赖上一轮聊天历史作为唯一事实来源。
