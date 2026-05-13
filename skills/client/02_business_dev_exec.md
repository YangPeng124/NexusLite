# business_dev_exec

agent: client
format: single_skill

## 2. business_dev_exec
触发时机：读取文档完成  
入参：task_obj:dev_task, priority:Enum  
出参：dev_progress:int, block_info:string  
约束：严禁修改底层框架，仅开发业务逻辑。
