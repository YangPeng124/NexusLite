# Unity演示面板

module_id: unity_demo_panel  
version: v1  
status: drafting

## 程序逻辑板块（logic）

### 功能目标
生成一个可在 Unity 中打开查看的演示面板，包含标题、输入框、按钮和状态文本

### 主流程
- 玩家进入本模块界面。
- 客户端完成本地输入校验。
- 客户端提交请求并展示处理中状态。
- 服务端返回结果后，客户端展示成功或失败反馈。

### 边界与异常
- 空输入、非法输入和重复提交必须被拦截。
- 网络超时、断线和服务端错误必须给出可恢复提示。

### 客户端实现约束
- 仅允许修改业务层代码。
- 不允许修改网络框架核心、资源加载核心、项目底层框架。

## 美术资产板块（art）

### 资产清单
| asset_id | asset_type | size | format | dependency_level | 资产描述 | 交付标准 |
| --- | --- | --- | --- | --- | --- | --- |
| RegisterButton | ui_button | 280x72 | png | hard | 主操作按钮 | 大驼峰命名，透明背景，状态清晰 |
| RegisterBg | background | 1920x1080 | png | soft | 注册界面背景 | 风格统一，可先占位 |

### 风格与规格
- 2D 清晰扁平 UI 风格，按钮和输入区域优先保证可读性。
- PNG 图片默认不超过 2048x2048，文件名使用大驼峰。

## 测试验收板块（test）

### 测试用例
- 正常流程通过。
- 输入为空时给出错误提示。
- 网络超时时给出可恢复提示。
- 重复点击不会发送重复请求。

### 准出标准
- 致命 / 严重 Bug 清零。
- 主流程、异常流程和协议异常测试通过。

## 网络协议板块（network_proto）

### 协议列表
| proto | direction | fields | 说明 |
| --- | --- | --- | --- |
| C2S_RegisterReq | C2S | username,password | 注册请求 |
| S2C_RegisterResp | S2C | result_code,message | 注册响应 |

### 错误码
| code | name | 说明 |
| --- | --- | --- |
| 0 | OK | 成功 |
| 1001 | USER_EXISTS | 用户名已存在 |
| 1002 | INVALID_FORMAT | 输入格式错误 |
| 1500 | SERVER_ERROR | 服务器错误 |

### 兼容性要求
- 只增字段，不删除字段编号。
- 废弃字段必须注释并保留编号或 reserved。
