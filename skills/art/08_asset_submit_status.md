# asset_submit_status

agent: art
format: single_skill

## 8. asset_submit_status
触发时机：自检通过  
入参：module_id:string, asset_list:array  
出参：asset_status_update:bool  
作用：提交 Agent 输出声明并更新资产状态为待审核 / 已交付。
