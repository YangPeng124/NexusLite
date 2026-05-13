# agent_output_submit

agent: scheduler
format: single_skill

## 7. agent_output_submit
触发时机：Agent 产出完成  
入参：module_id:string, agent:string, contract_ids:array, output_files:array, used_slice_ids:array  
出参：output_id:string  
作用：登记 Agent 产出，声明依据版本、切片和已完成契约。
