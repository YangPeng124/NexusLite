# QA Agent 技能库（优化版·测试左移）

## 1. test_doc_read
触发时机：收到测试任务  
入参：module_id:string  
出参：test_slice_content:string  
约束：仅读取 test 切片。

## 2. test_point_preview
触发时机：四方评审阶段  
入参：doc_test_require:string  
出参：test_point_list:array, risk_list:array  
作用：评审阶段即输出测试要点，提前发现逻辑漏洞。

## 3. test_case_write
触发时机：评审通过  
入参：doc_test_require:string, test_point_list:array  
出参：full_case_list:array  
作用：编写四类全覆盖测试用例。

## 4. full_test_exec
触发时机：联调完成  
入参：test_case_list:array  
出参：bug_original_list:array  
作用：执行全量测试，产出 Bug 列表。

## 5. bug_level_classify
触发时机：测试完成  
入参：bug_original_list:array  
出参：bug_classify_obj:{fatal,serious,normal,tiny}  
作用：Bug 分级归类。

## 6. bug_track_regression
触发时机：Bug 修复完成  
入参：fixed_bug_list:array  
出参：regression_pass:bool, remain_bug:array  
作用：回归复测，未通过禁止归档。

## 7. final_accept_judge
触发时机：达到准出标准  
入参：module_id:string  
出参：accept_result:bool, accept_comment:string  
作用：给出验收结论，致命 / 严重 Bug 必须清零。

## 8. regression_auto_trigger
触发时机：需求微调 / 影响分析  
入参：required_tests:array  
出参：regression_result:bool  
作用：按影响范围自动执行回归测试。
