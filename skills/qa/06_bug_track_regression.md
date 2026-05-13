# bug_track_regression

agent: qa
format: single_skill

## 6. bug_track_regression
触发时机：Bug 修复完成  
入参：fixed_bug_list:array  
出参：regression_pass:bool, remain_bug:array  
作用：回归复测，未通过禁止归档。
