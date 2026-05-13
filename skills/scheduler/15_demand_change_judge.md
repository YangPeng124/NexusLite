# demand_change_judge

agent: scheduler
format: single_skill

## 15. demand_change_judge
触发时机：人类发起需求变更  
入参：change_type:Enum<微调/重大重构>, module_id:string  
出参：workflow_cmd:string, impact_needed:bool  
作用：判定流程分支，微调自动走影响分析。
