# asset_prompt_build

agent: art
format: single_skill

## 3. asset_prompt_build
触发时机：读取资产契约后  
入参：asset_contract:object  
出参：image_prompt:string, export_spec:object  
作用：为 UI、图标、背景、占位序列帧生成可复用提示词和导出规格。
