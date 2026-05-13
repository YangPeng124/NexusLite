# final_accept_judge

agent: qa
format: single_skill

## 7. final_accept_judge
触发时机：达到准出标准  
入参：module_id:string  
出参：accept_result:bool, accept_comment:string  
作用：给出验收结论，致命 / 严重 Bug 必须清零。
