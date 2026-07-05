# 技术图表视觉风格库

> 从 fireworks-tech-graph 吸收。8 种预设视觉风格的完整参数，用于技术图表渲染。
> SlideWright 渲染技术图表页时，根据 Blueprint 的 diagram_style 字段加载对应风格。

---

## 风格索引

| # | 风格名 | 基调 | 适用场景 | PPT 兼容 |
|---|--------|------|---------|---------|
| 1 | Flat Icon | 白色清爽 | 通用默认，咨询报告 | ✅ |
| 2 | Dark Terminal | 深色终端 | 技术发布会，开发者文档 | ✅ |
| 3 | Blueprint | 蓝图 | 技术架构评审 | ✅ |
| 4 | Notion Clean | 极简 | 内部文档风格 PPT | ✅ |
| 5 | Glassmorphism | 毛玻璃 | 高端产品发布 | ⚠️ 半透明需降级 |
| 6 | Claude Official | 暖奶油 | 品牌温和感 | ✅ |
| 7 | OpenAI Official | 纯白+品牌绿 | 科技感 | ✅ |
| 8 | Dark Luxury | 深黑+金色 | 高端咨询，AI 手工生成 | ⚠️ 需 AI 手工 SVG |

---

## 风格 1: Flat Icon（默认）

| 参数 | 值 |
|------|-----|
| 背景色 | `#ffffff` |
| 节点填充 | `#ffffff` |
| 节点描边 | `#d1d5db`, stroke-width: 1.8 |
| 圆角 | rx=10 |
| 阴影 | `feDropShadow dx=0 dy=3 stdDeviation=6 flood-color=#0f172a flood-opacity=0.12` |
| 标题 | 30px, weight 700, `#111827`, 居中 |
| 副标题 | 14px, `#6b7280` |
| 正文 | primary `#111827`, secondary `#6b7280`, muted `#94a3b8` |
| 容器 | fill: none, stroke: `#dbe5f1`, dash: `6 5` |
| 容器标签 | `#2563eb`, 13px, uppercase |
| 箭头宽度 | 2.4px |
| 箭头颜色 | control `#7c3aed`, write `#10b981`, read `#2563eb`, data `#f97316`, async `#7c3aed`, feedback `#ef4444`, neutral `#6b7280` |
| 标签背景 | `#ffffff`, opacity 0.94 |
| 字体 | `'Helvetica Neue', Helvetica, Arial, 'PingFang SC', 'Microsoft YaHei', sans-serif` |

---

## 风格 2: Dark Terminal

| 参数 | 值 |
|------|-----|
| 背景色 | `#0f172a` (linearGradient `#0f0f1a` → `#1a1a2e`) |
| 节点填充 | `#111827` |
| 节点描边 | `#334155` |
| 圆角 | rx=10 |
| 阴影 | 无（使用 glow 滤镜: glowBlue/glowPurple/glowGreen/glowOrange） |
| 标题 | 30px, `#e2e8f0`, 居中 |
| 副标题 | 14px, `#94a3b8` |
| 容器 | fill: `rgba(15,23,42,0.28)`, stroke: `#334155`, dash: `7 6` |
| 容器标签 | `#94a3b8`, 13px, uppercase |
| 箭头宽度 | 2.3px |
| 箭头颜色 | control `#a855f7`, write `#22c55e`, read `#38bdf8`, data `#fb7185`, async `#f59e0b`, feedback `#f97316`, neutral `#94a3b8` |
| 字体 | `'SF Mono', 'Fira Code', Menlo, 'Microsoft YaHei', monospace` |
| 特殊 | 支持 window_controls（红黄绿三点）, glow 效果 |

---

## 风格 3: Blueprint

| 参数 | 值 |
|------|-----|
| 背景色 | `#082f49` |
| 节点填充 | `#0b3b5e` |
| 节点描边 | `#67e8f9` |
| 圆角 | rx=8 |
| 阴影 | 无 |
| 标题 | 30px, `#e0f2fe`, 居中 |
| 副标题 | 14px, `#7dd3fc` |
| 容器 | fill: none, stroke: `#0ea5e9`, dash: `6 4` |
| 容器标签 | `#67e8f9`, 13px, uppercase |
| 箭头宽度 | 2.1px |
| 箭头颜色 | control `#67e8f9`, write `#22d3ee`, read `#38bdf8`, data `#fde047`, async `#c084fc`, feedback `#fb7185`, neutral `#7dd3fc` |
| 字体 | `'SF Mono', 'Fira Code', Menlo, 'Microsoft YaHei', monospace` |
| 特殊 | blueprintGrid pattern（32×32）, blueprint_title_block（标题栏在右下角） |

---

## 风格 4: Notion Clean

| 参数 | 值 |
|------|-----|
| 背景色 | `#ffffff` |
| 节点填充 | `#f9fafb` |
| 节点描边 | `#e5e7eb` |
| 圆角 | rx=4 |
| 阴影 | 无 |
| 标题 | 18px, `#111827`, 左对齐, 带分割线 |
| 副标题 | 13px, `#6b7280` |
| 容器 | fill: none, stroke: `#e5e7eb`, 无 dash |
| 容器标签 | `#6b7280`, 12px |
| 箭头宽度 | 1.8px |
| 箭头颜色 | control/write/read/data 全部 `#3b82f6`, async/feedback `#9ca3af`, neutral `#d1d5db` |
| 字体 | `-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Microsoft YaHei', sans-serif` |
| 特殊 | 极简设计, title_divider=True, 单色箭头 |

---

## 风格 5: Glassmorphism

| 参数 | 值 |
|------|-----|
| 背景色 | `#0f172a` |
| 节点填充 | `rgba(255,255,255,0.12)` |
| 节点描边 | `rgba(255,255,255,0.28)` |
| 圆角 | rx=18（大圆角） |
| 阴影 | `shadowGlass: feDropShadow dx=0 dy=10 stdDeviation=16 flood-color=#020617 flood-opacity=0.28` |
| 标题 | 30px, `#f8fafc`, 居中 |
| 副标题 | 14px, `rgba(248,250,252,0.7)` |
| 容器 | fill: `rgba(255,255,255,0.05)`, stroke: `rgba(255,255,255,0.18)`, dash: `7 6` |
| 容器标签 | `rgba(248,250,252,0.6)`, 13px, uppercase |
| 箭头宽度 | 2.2px |
| 箭头颜色 | control `#c084fc`, write `#34d399`, read `#60a5fa`, data `#fb923c`, async `#f472b6`, feedback `#f59e0b`, neutral `rgba(248,250,252,0.5)` |
| 字体 | `'Helvetica Neue', Helvetica, Arial, 'Microsoft YaHei', sans-serif` |
| PPTX 降级 | 半透明填充→实色 `#1e293b`, 毛玻璃阴影→标准阴影 |

---

## 风格 6: Claude Official

| 参数 | 值 |
|------|-----|
| 背景色 | `#f8f6f3`（暖奶油色） |
| 节点填充 | `#fffcf7` |
| 节点描边 | `#d9d0c3` |
| 圆角 | rx=10 |
| 阴影 | 无 |
| 标题 | 24px, `#141413`, 左对齐, 带分割线 |
| 副标题 | 13px, `#8b7355` |
| 容器 | fill: none, stroke: `#ded8cf`, dash: `5 4` |
| 容器标签 | `#8b7355`（棕色系）, 12px |
| 箭头宽度 | 2.0px |
| 箭头颜色 | control `#d97757`, write `#7b8b5c`, read `#8c6f5a`, data `#b45309`, async `#9a6fb0`, feedback `#d97757`, neutral `#b8ad9e` |
| 字体 | `'Helvetica Neue', Helvetica, Arial, 'Microsoft YaHei', sans-serif` |
| 特殊 | 暖色调整体, title_divider=True |

---

## 风格 7: OpenAI Official

| 参数 | 值 |
|------|-----|
| 背景色 | `#ffffff` |
| 节点填充 | `#ffffff` |
| 节点描边 | `#dce5e3` |
| 圆角 | rx=14 |
| 阴影 | 无 |
| 标题 | 24px, `#0f172a`, 左对齐, 带分割线 |
| 副标题 | 13px, `#64748b` |
| 容器 | fill: none, stroke: `#e2e8f0`, dash: `5 4` |
| 容器标签 | `#10a37f`（OpenAI 品牌绿）, 12px |
| 箭头宽度 | 2.0px |
| 箭头颜色 | control `#10a37f`, write `#0f766e`, read `#0891b2`, data `#f59e0b`, async `#64748b`, feedback `#10a37f`, neutral `#94a3b8` |
| 字体 | `'Helvetica Neue', Helvetica, Arial, 'Microsoft YaHei', sans-serif` |

---

## 风格 8: Dark Luxury（AI 手工生成）

> 此风格不走 Python 模板生成器，需要 AI 直接阅读本文件手工生成 SVG。

| 参数 | 值 |
|------|-----|
| 背景色 | `#0a0a0a`（纯黑） |
| 节点填充 | `#111111`（Surface）, `#1a1a1a`（Elevated） |
| 节点描边 | 按语义色桶: Code `#5a9e6f`, Service `#a78bfa`, Data `#38bdf8`, Concept `#f87171`, Infra `#fbbf24`, Meta `#94a3b8` |
| 圆角 | rx=6 |
| 标题字体 | `Georgia, 'Times New Roman', serif`（仅标题/section 用 serif） |
| 标题 | 21px, `#f5f0eb` |
| 副标题 | 13px, `#a39787` |
| 容器 | stroke: `#d4a574`（金色）, stroke-width: 0.5, dash: `6,4`, opacity: 0.4 |
| 容器标签 | `#d4a574`, 11px, uppercase, letter-spacing: 2 |
| 箭头 | Primary `#d4a574`（金）, Data `#6ee7b7`（薄荷）, Control `#fdba74`（琥珀橙）, Reference `#a39787`（暖灰, 虚线）, Dependency `#a78bfa`（紫, 虚线） |
| 字体 | 正文 `'Helvetica Neue', sans-serif`; 标题 Georgia serif |

---

## 风格选择决策树

```
用户场景是什么？
├── 通用咨询报告 → Flat Icon（风格 1）
├── 技术发布会/开发者 → Dark Terminal（风格 2）
├── 架构评审 → Blueprint（风格 3）
── 内部文档风格 → Notion Clean（风格 4）
├── 高端产品发布 → Glassmorphism（风格 5）⚠️ 注意 PPTX 降级
── 品牌温和感 → Claude Official（风格 6）
├── 科技感/绿色品牌 → OpenAI Official（风格 7）
└── 高端咨询/需要手工精细 → Dark Luxury（风格 8）⚠️ AI 手工 SVG
```

---

## 风格与品牌预设的关系

- **品牌预设**（11 套 YAML）控制全局配色、字体、Logo —— 作用于所有页面。
- **图表视觉风格**（8 套）控制技术图表页的节点/箭头/容器样式 —— 仅作用于含技术图表的页面。
- 两者独立但可叠加：品牌预设定主色调，图表风格在该色调内选择最接近的箭头/节点配色。
- 如果品牌预设的主色与图表风格冲突，**品牌预设优先**。
