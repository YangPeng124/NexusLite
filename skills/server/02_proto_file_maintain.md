# proto_file_maintain

agent: server
format: single_skill

## 2. proto_file_maintain
触发时机：协议设计变更  
入参：new_proto_demand:string  
出参：update_proto_file_path:string  
规则：只增字段，不删不改，废弃加注释，保证兼容。
