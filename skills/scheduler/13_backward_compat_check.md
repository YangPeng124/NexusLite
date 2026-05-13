# backward_compat_check

agent: scheduler
format: dispatch_alias_skill

## 13. backward_compat_check
触发时机：验收通过，归档前  
入参：old_version:string, module_id:string  
出参：compatible:bool, break_changes:array, need_hotfix:bool  
作用：兼容检查调度入口。具体协议、配置 / 存档、资源路径兼容检查由 `skills/compat/` 下的 Compat Agent 执行。

调度映射：
- 协议兼容 → `skills/compat/01_proto_compat.md`
- 配置 / 存档兼容 → `skills/compat/02_config_save_compat.md`
- 资源路径兼容 → `skills/compat/03_resource_path_compat.md`

优先使用 `skills/scheduler/23_dispatch_compat_stage.md` 进行阶段化分发。
