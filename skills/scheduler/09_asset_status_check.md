# asset_status_check

agent: scheduler
format: single_skill

## 9. asset_status_check
触发时机：开发阶段轮询  
入参：module_id:string  
出参：all_finish:bool, can_linkage:bool, can_archive:bool, hard_delay:bool, soft_delay:bool  
作用：校验美术资产是否全部交付，区分强 / 弱依赖。
