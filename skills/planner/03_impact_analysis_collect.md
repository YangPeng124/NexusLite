# impact_analysis_collect

agent: planner
format: single_skill

## 3. impact_analysis_collect
触发时机：需求变更 / 微调  
入参：module_id:string, changed_content:string  
出参：affected_modules:array, risk_level:string  
作用：协助调度中枢完成变更影响范围评估。
