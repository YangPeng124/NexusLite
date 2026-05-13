# backward_compat_check

agent: scheduler
format: single_skill

## 13. backward_compat_check
触发时机：验收通过，归档前  
入参：old_version:string, module_id:string  
出参：compatible:bool, break_changes:array, need_hotfix:bool  
作用：校验协议 / AB / 配置是否兼容旧版本。
