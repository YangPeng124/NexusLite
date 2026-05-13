# asset_rework_fix

agent: art
format: single_skill

## 9. asset_rework_fix
触发时机：评审驳回 / 检查不通过  
入参：reject_info:array, auto_error:array  
出参：reworked_asset_list:array  
作用：整改资源重新提交。

## 产出边界
- 推荐产出：UI 面板、按钮、输入框、图标、背景、道具、简单特效序列帧、占位动画帧。
- 不推荐第一版依赖：复杂骨骼动画、高一致性多动作角色、3D 模型、复杂 Spine 动画。
