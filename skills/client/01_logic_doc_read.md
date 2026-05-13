# logic_doc_read

agent: client
format: single_skill

## 1. logic_doc_read
触发时机：收到开发任务  
入参：module_id:string  
出参：logic_slice_content:string, proto_slice_content:string  
约束：仅读取 logic + network_proto 切片。
