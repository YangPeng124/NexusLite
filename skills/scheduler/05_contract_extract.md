# contract_extract

agent: scheduler
format: single_skill

## 5. contract_extract
触发时机：切片完成  
入参：module_id:string, slice_list:array  
出参：contract_list:array[contract_obj]  
作用：从四合一文档切片抽取 logic / art / test / network_proto 契约。
