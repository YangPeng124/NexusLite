# demand_first_check

agent: planner
format: single_skill

## 5. demand_first_check
触发时机：开发与资源完成  
入参：final_doc_path:string, runtime_product:obj, smoke_test_result:bool  
出参：check_result:bool, minor_problem:array  
作用：执行需求初验，必须冒烟测试通过才可初验。
