# agent_task_create

agent: scheduler
format: single_skill

## 6. agent_task_create
触发时机：契约抽取完成  
入参：module_id:string, priority:Enum<P0/P1/P2>  
出参：task_list:array[agent_task]  
作用：按 Agent 权限和契约创建任务，绑定 version / slice_ids / contract_ids。
