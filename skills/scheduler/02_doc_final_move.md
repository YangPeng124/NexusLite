# doc_final_move

agent: scheduler
format: single_skill

## 2. doc_final_move
触发时机：人类指令【发起定稿评审】  
入参：draft_path:string, module_id:string  
出参：success:bool, new_doc_path:string  
作用：迁移草稿至 final 目录，格式校验，生成版本日志。
