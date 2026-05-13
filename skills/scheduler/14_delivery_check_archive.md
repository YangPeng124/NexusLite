# delivery_check_archive

agent: scheduler
format: single_skill

## 14. delivery_check_archive
触发时机：测试准出 + 兼容检查完成  
入参：module_id:string  
出参：archive_result:bool, missing_list:array  
作用：校验交付物，执行模块归档，解锁模块。
