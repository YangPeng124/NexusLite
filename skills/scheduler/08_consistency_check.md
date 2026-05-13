# consistency_check

agent: scheduler
format: single_skill

## 8. consistency_check
触发时机：联调前  
入参：module_id:string  
出参：ok:bool, missing:array, warnings:array  
作用：检查版本一致、切片授权、契约覆盖、hard 美术资源、客户端/后端协议产出和 QA 测试契约。
