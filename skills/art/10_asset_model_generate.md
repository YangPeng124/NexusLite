# asset_model_generate

agent: art
format: single_skill
status: inactive

## 10. asset_model_generate
触发时机：美术 Agent 获得 art_asset 契约，且需要调用图片大模型生成正式或半正式 2D 素材  
入参：module_id:string, contract_ids:array, output_dir:string, provider:string, model:string, style_ref:string  
出参：generated_asset_file_list:array, agent_output_id:string, prompt_record_list:array  
作用：根据 art 切片和 art_asset 契约生成图片提示词，调用图片大模型产出 PNG 素材，保存到模块资产目录，并自动执行资源规范检查和 Agent 输出登记。

## 执行规则
- 当前状态为 inactive，未得到人类 Owner 明确启用前，不得由调度中枢分发为可执行任务。
- 仅读取 art 切片和绑定给美术 Agent 的 art_asset 契约。
- 每个输出文件名必须匹配 `asset_id`，推荐路径为 `assets/{module_id}/{asset_id}.png`。
- 生成素材必须满足契约中的 `size`、`format`、`asset_type`、`dependency_level` 和资产描述。
- 生成后必须执行资源规范检查，检查项至少包含文件存在、扩展名、命名、尺寸上限和 PNG 有效性。
- hard 依赖资源生成失败时必须阻断联调；soft 依赖资源失败时可降级为占位图并记录 warning。
- 每次模型调用必须保留 prompt 摘要、provider、model、contract_id 和输出路径，便于复盘和重生成。

## 提示词要求
- 必须包含资产用途、视觉风格、尺寸、透明背景要求、UI 可读性要求和禁止元素。
- 对按钮、输入框、图标等 UI 资源，优先明确状态清晰、边缘干净、无文字烘焙。
- 对背景资源，优先明确可承载 UI、低干扰、主体不遮挡交互区域。
- 不得在 prompt 中加入与 art 切片无关的玩法、剧情或品牌设定。

## 降级策略
- 未配置模型 provider 或密钥时，返回明确错误，不静默生成假素材。
- 模型生成失败但资源为 soft 依赖时，可回退到 `asset_generate_2d` 生成占位图。
- 模型生成失败且资源为 hard 依赖时，必须提交失败状态并等待重试或人工处理。

## 禁止事项
- 禁止读取 logic、test、network_proto 切片。
- 禁止修改 HybridCLR、网络框架、AB 加载核心和其他底层代码。
- 禁止把模型输出保存到工作区外。
- 禁止跳过契约绑定直接提交未授权资源。
