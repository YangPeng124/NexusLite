# 2D 美术 Agent 技能库

## 1. art_doc_read
触发时机：收到开发任务  
入参：module_id:string  
出参：art_slice_content:string  
约束：仅读取 art 切片。

## 2. art_contract_read
触发时机：读取 art 切片后  
入参：module_id:string, contract_ids:array  
出参：asset_contract_list:array  
作用：读取绑定给美术 Agent 的 2D 资产契约。

## 3. asset_prompt_build
触发时机：读取资产契约后  
入参：asset_contract:object  
出参：image_prompt:string, export_spec:object  
作用：为 UI、图标、背景、占位序列帧生成可复用提示词和导出规格。

## 4. asset_produce_exec
触发时机：读取美术文档  
入参：demand_obj:art_demand  
出参：temp_asset_file_list:array  
作用：按规范制作 2D 美术资源，区分 hard / soft 依赖。

## 5. asset_generate_2d
触发时机：美术 Agent 获得 art_asset 契约  
入参：module_id:string, contract_ids:array, output_dir:string  
出参：generated_asset_file_list:array, agent_output_id:string  
作用：调用 `art-generate` 根据契约生成 PNG 资源，并自动登记美术 Agent 输出。

## 6. asset_standard_auto_check
触发时机：资源制作完成  
入参：asset_file_list:array  
出参：auto_check_pass:bool, error_list:array  
作用：自动化规范校验：尺寸、命名、格式、图集。

## 7. asset_self_check
触发时机：自动化检查通过  
入参：asset_file_list:array  
出参：self_check_result:bool, fail_reason:array  
作用：风格、清晰度、透明背景和 UI 可读性自检。

## 8. asset_submit_status
触发时机：自检通过  
入参：module_id:string, asset_list:array  
出参：asset_status_update:bool  
作用：提交 Agent 输出声明并更新资产状态为待审核 / 已交付。

## 9. asset_rework_fix
触发时机：评审驳回 / 检查不通过  
入参：reject_info:array, auto_error:array  
出参：reworked_asset_list:array  
作用：整改资源重新提交。

## 产出边界
- 推荐产出：UI 面板、按钮、输入框、图标、背景、道具、简单特效序列帧、占位动画帧。
- 不推荐第一版依赖：复杂骨骼动画、高一致性多动作角色、3D 模型、复杂 Spine 动画。
