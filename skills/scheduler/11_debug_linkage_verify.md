# debug_linkage_verify

agent: scheduler
format: single_skill

## 11. debug_linkage_verify
触发时机：前后端开发完成  
入参：module_id:string  
出参：linkage_result:bool, error_list:array  
作用：执行前后端联调校验，不通过自动建 Bug。
