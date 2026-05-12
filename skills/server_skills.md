# 后端 Agent 技能库（优化版）

## 1. proto_doc_read
触发时机：收到开发任务  
入参：module_id:string  
出参：proto_slice_content:string  
约束：仅读取 network_proto 切片。

## 2. proto_file_maintain
触发时机：协议设计变更  
入参：new_proto_demand:string  
出参：update_proto_file_path:string  
规则：只增字段，不删不改，废弃加注释，保证兼容。

## 3. proto_code_generate
触发时机：proto 文件更新  
入参：proto_root_path:string  
出参：code_gen_result:bool  
作用：生成双端协议代码。

## 4. server_business_dev
触发时机：评审通过  
入参：business_demand_obj:obj  
出参：dev_progress:int  
作用：开发后端业务逻辑。

## 5. server_linkage_debug
触发时机：联调阶段  
入参：module_id:string  
出参：linkage_error_list:array  
作用：执行前后端联调，问题自动上报。

## 6. server_bug_fix
触发时机：收到服务端 Bug  
入参：server_bug_list:array  
出参：fixed_ids:array  
作用：修复 Bug 并验证。

## 7. backward_compat_check
触发时机：归档前  
入参：old_proto:string, new_proto:string  
出参：compatible:bool, break_change:array  
作用：协议兼容检查，不通过禁止归档。
