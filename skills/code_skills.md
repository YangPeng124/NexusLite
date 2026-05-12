# 客户端程序 Agent 技能库（优化版）

## 1. logic_doc_read
触发时机：收到开发任务  
入参：module_id:string  
出参：logic_slice_content:string, proto_slice_content:string  
约束：仅读取 logic + network_proto 切片。

## 2. business_dev_exec
触发时机：读取文档完成  
入参：task_obj:dev_task, priority:Enum  
出参：dev_progress:int, block_info:string  
约束：严禁修改底层框架，仅开发业务逻辑。

## 3. proto_logic_impl
触发时机：协议文档更新  
入参：proto_file_path:string  
出参：proto_code_result:bool  
作用：实现协议收发、数据解析，保证向前兼容。

## 4. review_risk_report
触发时机：评审阶段  
入参：slice_content:string  
出参：tech_risk_list:array, suggest_text:string  
作用：提交技术风险评估与兼容建议。

## 5. smoke_test_self
触发时机：客户端开发完成  
入参：module_id:string, case_basic:array  
出参：smoke_pass:bool, fail_reason:array  
作用：开发自测门禁，必须通过才可提交联调。

## 6. linkage_debug_exec
触发时机：联调阶段  
入参：module_id:string  
出参：linkage_error:array  
作用：执行前后端联调，通信问题自动上报并创建 Bug。

## 7. bug_fix_submit
触发时机：收到 Bug 列表  
入参：bug_list:array  
出参：fixed_bug_ids:array  
作用：修复 Bug 并自测，完成后触发回归。
