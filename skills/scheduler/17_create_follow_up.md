# create_follow_up

agent: scheduler
format: single_skill

## 17. create_follow_up
触发时机：一致性检查失败 / 人工评审要求整改  
入参：module_id:string, desc:string, owner:string, deadline:timestamp  
出参：follow_id:string  
作用：创建整改追踪项。
