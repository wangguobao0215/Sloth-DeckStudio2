# 阶段隔离协议（v3.1 · Token 成本优化）

> 核心问题：前序阶段的中间产物（研究原文、搜索日志、骨架模板）在对话上下文中持续累积，
> 导致后续阶段 Token 消耗指数膨胀。3 轮会话撑满 ≈ 400K input tokens，其中 60% 是已消化的中间产物。

## 原则：落盘清仓

每个阶段的产出落盘为文件后，**后续阶段只从文件读取所需内容**，主对话不再保留上游原文。

```
DeepScout 完成 → research-memo.md 落盘
  → Architect 读取 research-memo.md（结构化摘要），不保留搜索原文
  → DeepScout 阶段的 WebSearch/WebFetch 结果从上下文中清除

Architect 完成 → ghost-deck.md 落盘
  → Visual Director 读取 ghost-deck.md，不需要 research-memo.md 原文
  → Architect 阶段的论证推演过程从上下文中清除

Visual Director 完成 → visual-strategy.md 落盘
  → SlideWright 读取 ghost-deck.md + visual-strategy.md
  → Visual Director 阶段的审计过程从上下文中清除
```

## 实施规则

| 阶段 | 落盘产物 | 下游需要读取的 | 可从上下文清除的 |
|------|---------|--------------|---------------|
| DeepScout | research-memo.md | 核心发现 + 数据清单（D##表） | WebSearch/WebFetch 原文、搜索路由日志 |
| Architect | ghost-deck.md | Slide Cards + 灵魂句 | 论证推演过程、候选灵魂句讨论 |
| Visual Director | visual-strategy.md | 逐页方案单 + 主题 token | 审计计算过程、图表分布讨论 |
| SlideWright | SVG 文件集 | 文件路径列表 | SVG 源代码文本（除非 Compass 需要） |

## Task Agent 骨架预摘要（v3.1）

SlideWright 启动并行 Task Agent 渲染 SVG 前，主对话先执行**骨架预摘要**：

```
1. 读取 ghost-deck.md 的布局分配表（每页的 Recommended Layout）
2. 统计本 deck 实际使用的布局系别（如仅用 I/S/E/T/SPC 五种）
3. 为每个 Task Agent 仅提取它负责的系别骨架模板：
   - Agent A（slide 1-6）→ 仅加载 SPC + I 系骨架（~16KB vs 全量 ~60KB）
   - Agent B（slide 7-12）→ 仅加载 S + E 系骨架
   - Agent C（slide 13-18）→ 仅加载 E + S 系骨架
   - Agent D（slide 19-24）→ 仅加载 V + S + T + I 系骨架
4. 每个 Agent 的 prompt 中只包含它需要的骨架模板文本，不传全量参考文件
```

**效果：** 每个 Agent 的输入上下文减少 60-70%，整体 SlideWright 阶段 Token 降低约 40%。

## 研究精准化（v3.1）

DeepScout 采用两轮制搜索，减少无效 WebFetch：

```
第一轮（广度发现）：
  - 每个维度执行 1 次 WebSearch，识别 3-5 个高价值源
  - 不执行 WebFetch，仅从搜索摘要中提取方向

第二轮（定向深潜）：
  - 仅对第一轮识别的高价值源执行 WebFetch
  - 每个维度最多 3 次 WebFetch
  - 总 WebFetch 次数上限：维度数 × 3（如 4 维度 ≤ 12 次）

研究备忘录体积控制：≤ 10KB（超出时精简冗余数据点，保留高价值内容）
```
