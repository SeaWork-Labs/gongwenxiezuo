# 交付门禁（Delivery Gate）

本目录提供**本地**交付门禁：在正式交付（生成 Word / 红头文件 / 输出正文）之前，
对草稿做五类检查，未通过则拦截交付并给出修改建议。不调用任何外部接口，不需要账号。

## 何时启用

- 普通起草、改稿、压缩和复核**不自动启用**本门禁。
- 仅当用户所处宿主支持钩子（hook），且用户明确要求“处理交付门禁 / 开启交付检查”时，
  由宿主在交付时刻调用 `core/gate_stop_hook.py`。

## 五大能力（capabilities/）

| 能力 | 文件 | 作用 |
| --- | --- | --- |
| 交付清洁度 | `delivery_cleanliness.py` | 检查正文是否混入 AI 身份、提示词、思考泄露、写作边界自述等非正文内容 |
| 重复清理 | `repetition_cleanup.py` | 检查同一事实多节重复、标题漂移、项目卡片式摘要 |
| 超长 | `over_length.py` | 检查是否超出用户要求的篇幅上限（如有） |
| 欠长 | `under_length.py` | 检查是否低于用户明确要求的字数下限（如有） |
| 扩写防护 | `protective_expansion.py` | 检查是否补写了材料没有的责任、时限、下一步、整改等 |

## 核心

- `core/gate_stop_hook.py`：读取 `host-capabilities.json`（各能力开关与阈值），依次运行启用的能力，
  汇总结果；任一能力判定不通过即返回 `block=true` 与问题清单。
- `shared/hard_anchors.py`：硬锚点定义（必须保留的要素、禁止出现的非正文内容），供清洁度与扩写防护复用。
- `adapters/host_gate_adapter.py`：宿主适配器示例，演示宿主如何把交付内容传入核心门禁并读取结果。

## 宿主接入

宿主在“交付前”事件调用：

```bash
python3 hooks/core/gate_stop_hook.py --input 草稿文件
```

返回 JSON：`{"block": false, "issues": []}` 表示可交付；`block=true` 时按 issues 修改后再交付。

不同宿主（如 SeaWork、claude-code、codex、kimi-code、qwen-code、zcode）可在 `adapters/`
下提供同名适配脚本，统一调用 `core/gate_stop_hook.py`。
