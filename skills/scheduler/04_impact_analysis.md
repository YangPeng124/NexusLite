# impact_analysis

agent: scheduler
format: single_skill

## 4. impact_analysis
触发时机：需求微调 / 协议修改 / 文档更新  
入参：changed_section:string, module_id:string  
出参：affected_modules:array, required_tests:array, risk_level:string, manual_required:bool  
作用：自动分析影响范围，列出必须回归的用例与模块。
