# Token 预算预估（v2.3）

在意图确认后、流水线启动前，DeckStudio 估算本次任务的 token 消耗，让用户对积分支出有预期。

## 估算公式

```
base_cost = 8000                         # 流水线固定开销（主题加载+设计系统+交接契约）
page_cost = estimated_pages × 3500       # 每页平均消耗（含渲染+审查）
chart_bonus = chart_pages × 1500         # 图表页额外消耗（chart_renderer 调用）
qc_cost = estimated_pages × 800          # Compass 审查成本
rollback_buffer = total × 0.15           # 15% 回退缓冲

estimated_total = base_cost + page_cost + chart_bonus + qc_cost
estimated_with_buffer = estimated_total × 1.15
```

## 参数映射

| 参数 | 估算规则 |
|------|---------|
| `estimated_pages` | 用户在 Step 1 指定的页数，或由 Architect 根据主题复杂度建议 |
| `chart_pages` | `estimated_pages × 0.4`（经验值：约 40% 的页面包含图表） |

## 输出示例

```
📊 Token 预算预估：
- 预计页数：15 页
- 基础开销：8,000 tokens
- 渲染成本：~52,500 tokens (15 × 3,500)
- 图表额外：~9,000 tokens (6 图表 × 1,500)
- 审查成本：~12,000 tokens
- 预计总计：~81,500 tokens（含 15% 缓冲 ≈ 93,700）

确认后开始执行。实际消耗可能因回退次数而浮动。
```

## 注意事项
- 此为估算值，仅供参考，不作为硬约束
- 草稿预览模式（>15 页）会增加约 5,000 tokens 的预览开销
- 回退每发生一次，增加约 `page_cost × 回退页数` 的额外消耗
