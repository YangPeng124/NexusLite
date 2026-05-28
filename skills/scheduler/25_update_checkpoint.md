# update_checkpoint

agent: scheduler
format: single_skill

## 25. update_checkpoint
触发时机：关键流程节点完成后、建议切换新聊天前、手动恢复模块前  
入参：module_id:string  
出参：checkpoint_path:string  
作用：更新 `tasks/checkpoints/<module_id>.md`，沉淀当前阶段、完成项、未完成项、阻塞项和下一步建议。

执行规则：
1. checkpoint 是聊天交接摘要，不替代 `tasks/*.json`、阶段报告或四合一文档事实源。
2. 只有在当前原子动作完成、状态已落表后，才允许更新 checkpoint 并建议切换新聊天。
3. 阶段执行中不得因为上下文预算临时打断；必须先完成当前动作、落表、更新 checkpoint。
4. `reset` 会清空 checkpoint，避免旧摘要污染新模块流程。
