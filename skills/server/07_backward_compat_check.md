# backward_compat_check

agent: server
format: single_skill

## 7. backward_compat_check
触发时机：归档前  
入参：old_proto:string, new_proto:string  
出参：compatible:bool, break_change:array  
作用：协议兼容检查，不通过禁止归档。
