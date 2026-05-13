# art_generate_2d

agent: scheduler
format: single_skill

## 10. art_generate_2d
触发时机：美术 Agent 需要生产 2D 素材  
入参：module_id:string, contract_ids:array, output_dir:string  
出参：generated_files:array, output_id:string  
作用：根据 art 契约生成真实 PNG 素材，执行资源规范检查，并提交美术 Agent 输出。
