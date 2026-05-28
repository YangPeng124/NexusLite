# test_point_preview

agent: qa
format: single_skill

## 2. test_point_preview
触发时机：Owner 明确开启的高风险人工评审阶段  
入参：doc_test_require:string  
出参：test_point_list:array, risk_list:array  
作用：评审阶段即输出测试要点，提前发现逻辑漏洞。
