# smoke_test_self

agent: client
format: single_skill

## 5. smoke_test_self
触发时机：客户端开发完成  
入参：module_id:string, case_basic:array  
出参：smoke_pass:bool, fail_reason:array  
作用：开发自测门禁，必须通过才可提交联调。
