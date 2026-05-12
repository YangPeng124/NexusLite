# 策划 Agent 技能库（优化版）

## 1. draft_doc_create
触发时机：人类提交原始需求  
入参：demand_text:string, module_id:string  
出参：draft_file_path:string  
作用：生成四合一草稿文档。

## 2. draft_doc_iter_edit
触发时机：人类提出修改意见  
入参：draft_path:string, edit_opinion:string  
出参：new_draft_content:string  
作用：迭代修改草稿文档。

## 3. impact_analysis_collect
触发时机：需求变更 / 微调  
入参：module_id:string, changed_content:string  
出参：affected_modules:array, risk_level:string  
作用：协助调度中枢完成变更影响范围评估。

## 4. review_fix_response
触发时机：评审驳回 / 部分通过  
入参：final_doc_path:string, reject_comments:array, conditional_list:array  
出参：fixed_doc_path:string, reply_list:array  
作用：按评审意见整改，支持部分整改无需重走全流程。

## 5. demand_first_check
触发时机：开发与资源完成  
入参：final_doc_path:string, runtime_product:obj, smoke_test_result:bool  
出参：check_result:bool, minor_problem:array  
作用：执行需求初验，必须冒烟测试通过才可初验。

## 6. doc_spec_apply
触发时机：需突破全局规范  
入参：special_demand:string, reason_text:string  
出参：apply_content:string  
作用：撰写特例申请，等待人类审批。

## 7. asset_dependency_mark
触发时机：美术文档编写  
入参：module_id:string, asset_list:array  
出参：marked_asset_list:array  
作用：给每个美术资源标记 hard / soft 依赖等级。

## 8. confirm_fix_response
触发时机：整改完成  
入参：follow_id:string  
出参：confirm_result:bool  
作用：确认整改完成并回调调度中枢。
