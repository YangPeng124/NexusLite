# exception_handler

agent: scheduler
format: single_skill

## 16. exception_handler
触发时机：任意技能执行失败  
入参：module_id:string, skill_name:string, error_info:string  
出参：handle_strategy:Enum<挂起/降级/重试/回退/终止>, next_step:string  
作用：统一异常处理，避免流程卡死。
