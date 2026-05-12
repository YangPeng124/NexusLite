# NexusLite 调度中枢 Agent 技能库

## 1. init_workspace
触发时机：项目首次启动  
入参：无  
出参：code:int, msg:string  
作用：创建项目目录，初始化数据表。

## 2. doc_final_move
触发时机：人类指令【发起定稿评审】  
入参：draft_path:string, module_id:string  
出参：success:bool, new_doc_path:string  
作用：迁移草稿至 final 目录，格式校验，生成版本日志。

## 3. doc_slice_split
触发时机：文档定稿完成  
入参：final_doc_path:string, module_id:string  
出参：slice_list:array[slice_obj]  
作用：按三级标题切片，打权限标签，存入 slices 库。

## 4. impact_analysis
触发时机：需求微调 / 协议修改 / 文档更新  
入参：changed_section:string, module_id:string  
出参：affected_modules:array, required_tests:array, risk_level:string, manual_required:bool  
作用：自动分析影响范围，列出必须回归的用例与模块。

## 5. contract_extract
触发时机：切片完成  
入参：module_id:string, slice_list:array  
出参：contract_list:array[contract_obj]  
作用：从四合一文档切片抽取 logic / art / test / network_proto 契约。

## 6. agent_task_create
触发时机：契约抽取完成  
入参：module_id:string, priority:Enum<P0/P1/P2>  
出参：task_list:array[agent_task]  
作用：按 Agent 权限和契约创建任务，绑定 version / slice_ids / contract_ids。

## 7. agent_output_submit
触发时机：Agent 产出完成  
入参：module_id:string, agent:string, contract_ids:array, output_files:array, used_slice_ids:array  
出参：output_id:string  
作用：登记 Agent 产出，声明依据版本、切片和已完成契约。

## 8. consistency_check
触发时机：联调前  
入参：module_id:string  
出参：ok:bool, missing:array, warnings:array  
作用：检查版本一致、切片授权、契约覆盖、hard 美术资源、客户端/后端协议产出和 QA 测试契约。

## 9. asset_status_check
触发时机：开发阶段轮询  
入参：module_id:string  
出参：all_finish:bool, can_linkage:bool, can_archive:bool, hard_delay:bool, soft_delay:bool  
作用：校验美术资产是否全部交付，区分强 / 弱依赖。

## 10. art_generate_2d
触发时机：美术 Agent 需要生产 2D 素材  
入参：module_id:string, contract_ids:array, output_dir:string  
出参：generated_files:array, output_id:string  
作用：根据 art 契约生成真实 PNG 素材，执行资源规范检查，并提交美术 Agent 输出。

## 11. debug_linkage_verify
触发时机：前后端开发完成  
入参：module_id:string  
出参：linkage_result:bool, error_list:array  
作用：执行前后端联调校验，不通过自动建 Bug。

## 12. bug_loop_track
触发时机：QA 测试阶段  
入参：module_id:string  
出参：bug_level_summary:obj  
作用：跟踪 Bug 修复进度。

## 13. backward_compat_check
触发时机：验收通过，归档前  
入参：old_version:string, module_id:string  
出参：compatible:bool, break_changes:array, need_hotfix:bool  
作用：校验协议 / AB / 配置是否兼容旧版本。

## 14. delivery_check_archive
触发时机：测试准出 + 兼容检查完成  
入参：module_id:string  
出参：archive_result:bool, missing_list:array  
作用：校验交付物，执行模块归档，解锁模块。

## 15. demand_change_judge
触发时机：人类发起需求变更  
入参：change_type:Enum<微调/重大重构>, module_id:string  
出参：workflow_cmd:string, impact_needed:bool  
作用：判定流程分支，微调自动走影响分析。

## 16. exception_handler
触发时机：任意技能执行失败  
入参：module_id:string, skill_name:string, error_info:string  
出参：handle_strategy:Enum<挂起/降级/重试/回退/终止>, next_step:string  
作用：统一异常处理，避免流程卡死。

## 17. create_follow_up
触发时机：一致性检查失败 / 人工评审要求整改  
入参：module_id:string, desc:string, owner:string, deadline:timestamp  
出参：follow_id:string  
作用：创建整改追踪项。

## 18. confirm_fix
触发时机：整改完成  
入参：follow_id:string, confirmed_by:string  
出参：success:bool  
作用：确认整改完成。

## 19. create_bug
触发时机：联调 / 异常  
入参：module_id:string, desc:string, assigned_agent:string, severity:string  
出参：bug_id:string  
作用：自动创建 Bug 单。

## 20. get_last_archived_version
触发时机：兼容检查  
入参：module_id:string  
出参：version:string  
作用：获取上一归档版本号。
