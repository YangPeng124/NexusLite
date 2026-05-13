# asset_generate_2d

agent: art
format: single_skill

## 5. asset_generate_2d
触发时机：美术 Agent 获得 art_asset 契约  
入参：module_id:string, contract_ids:array, output_dir:string  
出参：generated_asset_file_list:array, agent_output_id:string  
作用：调用 `art-generate` 根据契约生成 PNG 资源，并自动登记美术 Agent 输出。
