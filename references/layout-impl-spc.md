<!--
  layout-impl-spc.md · SPC系 (Special) 版式实现
  依赖: design-system-core.md, layout-impl-common.md, svg-skeleton-spc.md
  版式: SPC-01 封面, SPC-02 封底
  加载时机: 当前页版式 ID 以 "SPC-" 开头时加载
-->
# SPC系版式实现参考 · Special 特殊页（封面/封底）

> 适用场景：PPT封面、封底（结尾页）
> Chrome类型：无Chrome（无页眉、无Action Title、无标准页脚）
> 信息密度：25-35%（极简品牌视觉）
> **v2.1 简化设计**：移除双模式（formal/impact），仅保留单一模式
> 品牌素材（Logo、QR码）仅限 SPC 页面使用，其他系页面不得出现
> 完整骨架见 `references/svg-skeleton-spc.md`，本文件提供像素级实现指导。

---

## 跨主题色彩说明

Brand-Navy 是 SPC 页面的核心背景色，通过 CSS 变量 `--c-navy` 引用，其具体色值随主题变化：

| 主题 | --c-navy 色值 | 说明 |
|------|-------------|------|
| consulting-classic | `#0A2E5A` | 经典咨询深蓝 |
| corporate-clean | `#1B3A5C` | 企业清爽蓝 |
| data-story | `#1A2332` | 数据叙事深灰蓝 |
| tech-venture | `#0D1B2A` | 科技深蓝 |
| minimal-light | `#2C3E50` | 极简深灰 |

**核心规则：**
- 所有 SVG 元素**必须**使用 CSS 变量（`var(--c-navy)`、`var(--c-primary)`、`var(--c-white)`、`var(--c-primary-lt)`），**禁止**硬编码 hex 值
- Brand-Navy 是主题派生色，不是固定值，硬编码会破坏主题切换能力
- 半透明效果通过 `fill-opacity` / `stroke-opacity` 属性实现，**禁止**使用 `rgba()` 格式

---

## SPC-01 封面页

### 布局结构

```
┌──────────────────────────────────────────────────┐
│  ┌────┐  树懒老K AI 研习社                        │
│  │Logo│  (16px, 与Logo中线对齐)                    │
│  │60px│  x=60,y=30                               │
│  └────┘                                          │
│  x=60                                             │
│  y=30                                             │
│                                                   │
│                                                   │
│         报告主题标题（54px 居中）                    │
│            x=640, y=350                            │
│            ───── 装饰线 ─────                      │
│            x=540→740, y=390                        │
│         副标题（28px 居中）                         │
│            x=640, y=440                            │
│                                                   │
│                                                   │
│       报告人：树懒老K · 2026-06-05                  │
│          （14px 居中, y=650）                       │
│                                                   │
└──────────────────────────────────────────────────┘
```

### 坐标规范

**全画布品牌深蓝底：**
```svg
<rect width="1280" height="720" fill="var(--c-navy)"/>
```

**Logo（左上角，60×60）+ 品牌名（16px，中线对齐）：**
```svg
<!-- Logo 左上角 -->
<image x="60" y="30" width="60" height="60"
       href="data:image/png;base64,[logo_base64_data]"
       preserveAspectRatio="xMidYMid meet"/>

<!-- 品牌名（与Logo中线对齐：Logo y=30~90, 中线y=60, 文字baseline≈y=67） -->
<text x="132" y="67" font-family="var(--font-body)"
      font-size="16" fill="var(--c-white)" fill-opacity="0.85">树懒老K AI 研习社</text>
```

**封面标题（54px 宋体 Bold，白色，居中）：**
```svg
<text x="640" y="350" text-anchor="middle" font-family="var(--font-title)"
      font-size="54" font-weight="bold" fill="var(--c-white)">[title]</text>
```

**装饰线（白色30%透明，标题与副标题之间）：**
```svg
<line x1="540" y1="390" x2="740" y2="390"
      stroke="var(--c-white)" stroke-width="1.5" stroke-opacity="0.3"/>
```

**副标题（28px 黑体，品牌浅蓝，居中）：**
```svg
<text x="640" y="440" text-anchor="middle" font-family="var(--font-body)"
      font-size="28" fill="var(--c-primary-lt)">[subtitle]</text>
```

**报告人 · 日期（14px 黑体，白色半透，底部区域）：**
```svg
<text x="640" y="650" text-anchor="middle" font-family="var(--font-body)"
      font-size="14" fill="var(--c-white)" fill-opacity="0.7">[author_name] · [date_info]</text>
```

### 标题换行处理

**超过16字时双行排列：**
```svg
<text x="640" y="318" text-anchor="middle" font-family="var(--font-title)"
      font-size="46" font-weight="bold" fill="var(--c-white)">[title_line_1]</text>
<text x="640" y="374" text-anchor="middle" font-family="var(--font-title)"
      font-size="46" font-weight="bold" fill="var(--c-white)">[title_line_2]</text>
<!-- 装饰线下移 -->
<line x1="540" y1="406" x2="740" y2="406"
      stroke="var(--c-white)" stroke-width="1.5" stroke-opacity="0.3"/>
<!-- 副标题下移 -->
<text x="640" y="456" text-anchor="middle" font-family="var(--font-body)"
      font-size="28" fill="var(--c-primary-lt)">[subtitle]</text>
<!-- 作者·日期不变 y=650 -->
```

双行模式下标题字号从 54px 缩小至 46px，两行以 y=346 为基准上下对称分布（y=318 / y=374，间距 56px）。装饰线和副标题相应下移约 16px。

### 信息密度

- **目标密度**：30-40%
- **元素总计**：7 个元素（背景 + Logo + 品牌名 + 标题 + 装饰线 + 副标题 + 作者/日期）
- **留白策略**：Brand-Navy 底色占 60-70%，标题区居中偏上
- **视觉重心**：左上角 Logo+品牌名 与 居中标题区 形成 L 型视觉引导
- **品牌名文字**：仅在封面左上角出现一次（与Logo并排），不在其他位置重复

### 常见错误

- 背景色使用硬编码 hex 值而非 `var(--c-navy)` — 破坏主题切换
- Logo 放在居中位置（v2.1 旧布局）— 已改为左上角
- 缺少品牌名文字 — 必须在 Logo 右侧显示"树懒老K AI 研习社"
- 品牌名与 Logo 未中线对齐 — 文字 baseline 应为 Logo y + Logo高度/2 + 字号×0.35
- 缺少装饰线 — 标题与副标题之间必须有装饰分隔线
- 标题字号错误（应为 54px，双行 46px）
- 副标题字号错误（应为 28px）
- 副标题颜色使用白色（应使用 `var(--c-primary-lt)`，与标题形成层级）
- Logo 尺寸不正确（应为 60×60 正方形）
- Logo 使用外部路径（必须 base64 内嵌）
- 元素未居中对齐（标题/副标题/作者日期 x=640, text-anchor="middle"）
- 日期格式不规范（应使用"2026-06-05"完整日期格式）
- 添加渐变、毛玻璃、emoji图标等 AI Slop 元素

---

## SPC-02 封底页

### 布局结构

```
┌──────────────────────────────────────────┐
│                                          │
│          Brand-Navy 全画布底色             │
│                                          │
│                                          │
│      ┌─────┐   ┌─────┐   ┌─────┐        │
│      │ QR1 │   │ QR2 │   │ QR3 │        │
│      │公众号│   │个人微信│   │ 网站 │        │
│      │140px│   │140px│   │140px│        │
│      └─────┘   └─────┘   └─────┘        │
│     x=340      x=570      x=800         │
│      y=300      y=300      y=300        │
│                                          │
│        "慢一点，深一度"（20px 居中）       │
│           x=640, y=520                   │
│                                          │
└──────────────────────────────────────────┘
```

### 坐标规范

**全画布品牌深蓝底：**
```svg
<rect width="1280" height="720" fill="var(--c-navy)"/>
```

**QR码 1 — 公众号（左侧）：**
```svg
<image x="340" y="300" width="140" height="140"
       href="data:image/png;base64,[wechat_official_qr_base64]"
       preserveAspectRatio="xMidYMid meet"/>
<text x="410" y="465" text-anchor="middle" font-family="var(--font-body)"
      font-size="12" fill="var(--c-white)" fill-opacity="0.6">公众号</text>
```

**QR码 2 — 个人微信（中间）：**
```svg
<image x="570" y="300" width="140" height="140"
       href="data:image/png;base64,[wechat_personal_qr_base64]"
       preserveAspectRatio="xMidYMid meet"/>
<text x="640" y="465" text-anchor="middle" font-family="var(--font-body)"
      font-size="12" fill="var(--c-white)" fill-opacity="0.6">个人微信</text>
```

**QR码 3 — 网站（右侧）：**
```svg
<image x="800" y="300" width="140" height="140"
       href="data:image/png;base64,[website_qr_base64]"
       preserveAspectRatio="xMidYMid meet"/>
<text x="870" y="465" text-anchor="middle" font-family="var(--font-body)"
      font-size="12" fill="var(--c-white)" fill-opacity="0.6">网站</text>
```

**品牌标语（居中）：**
```svg
<text x="640" y="520" text-anchor="middle" font-family="var(--font-title)"
      font-size="20" fill="var(--c-white)" fill-opacity="0.8">慢一点，深一度</text>
```

### 信息密度

- **目标密度**：25-35%
- **元素总计**：仅 6 个元素（背景 + 3 个 QR 码 + 标注文字 + 标语）
- **留白策略**：Brand-Navy 底色占 65-75%，QR 码水平均匀分布
- **视觉重心**：三个 QR 码水平排列形成视觉带，标语锚定下方
- **禁止添加**：closing_headline、联系信息行、品牌名文字、装饰线、页脚、来源/页码、任何额外元素

### 常见错误

- 背景色使用硬编码 hex 值而非 `var(--c-navy)`
- QR 码尺寸不正确（应为 140×140）
- QR 码使用外部路径（必须 base64 内嵌）
- 三个 QR 码间距不对称（x=340 / 570 / 800，相邻间距 230px）
- 标语文字被遗漏或替换（固定为"慢一点，深一度"）
- 添加 v2.0 遗留元素（closing_headline、灵魂句、装饰线、页脚等）
- 使用 rgba() 格式实现半透明（违反色彩规则）
- 添加渐变、毛玻璃、emoji图标等 AI Slop 元素

---

## SPC系与其他系的区别

| 特征 | SPC系（特殊页） | T系（过渡） | I/S/E/V系（内容） |
|------|---------------|-----------|-----------------|
| Chrome类型 | 无Chrome | 极简Chrome | 标准/极简Chrome |
| 信息密度 | 25-35% | 20-35% | 20-85% |
| 核心目的 | 封面/封底 | 章节切换 | 信息传达 |
| 背景色 | var(--c-navy) | 深色/白色 | 白色/深色 |
| 页眉/页脚 | 无 | 仅section路径 | 完整Chrome |
| 使用频率 | 各1页（首尾） | 每8-10页1页 | 根据内容 |
| 品牌素材 | 仅SPC页使用base64嵌入 | 无 | 无 |
| 模式切换 | 无（单一模式） | 无 | 无 |

**SPC系使用场景：**
- PPT第一页：封面（SPC-01）
- PPT最后一页：封底（SPC-02）

**品牌素材隔离规则：**
- Logo、QR码等品牌资产**仅**出现在 SPC-01 和 SPC-02 页面
- 品牌名文字**仅**出现在 SPC-01 封面左上角（与Logo并排），其他任何页面不得出现
- 其他所有系（T/I/S/E/V）的页面**禁止**包含任何品牌素材

**视觉节奏约束：**
- 每份PPT固定1页SPC-01（封面）+1页SPC-02（封底）
- SPC页不参与"连续3页不同系别"的节奏计算
- SPC页的信息密度不计入整体密度统计

---

## 渲染检查清单

- [ ] Chrome为无Chrome（无页眉、无Action Title、无标准页脚）
- [ ] 背景使用 `var(--c-navy)` CSS 变量，非硬编码 hex 值
- [ ] 所有色值使用 CSS 变量（`var(--c-navy)`、`var(--c-white)`、`var(--c-primary)`、`var(--c-primary-lt)`），无硬编码 hex
- [ ] 半透明效果使用 `fill-opacity` / `stroke-opacity` 属性，无 `rgba()` 格式
- [ ] SPC-01 仅包含 7 个元素：背景 + Logo + 品牌名 + 标题 + 装饰线 + 副标题 + 作者/日期
- [ ] SPC-02 仅包含 6 个元素：背景 + 3 个 QR 码 + 标注 + 标语
- [ ] Logo 为 60×60 正方形，左上角放置（x=60, y=30）；品牌名（16px）在 Logo 右侧（x=132, y=67）
- [ ] QR 码为 140×140，水平均匀分布（x=340/570/800, y=300）
- [ ] 所有品牌素材使用 base64 嵌入（非外部路径）
- [ ] 品牌名文字仅出现在 SPC-01 封面左上角（与Logo并排），其他SPC页面不出现
- [ ] 无 v2.0 遗留元素（无顶部色线、无closing_headline、无灵魂句、无页脚）；SPC-01 必须包含装饰线和副标题
- [ ] 无 dual-mode / formal / impact 相关逻辑或条件渲染
- [ ] SPC-01 标题/副标题/装饰线/作者日期居中对齐（x=640, text-anchor="middle"）；Logo+品牌名在左上角（x=60/132）
- [ ] SPC-01 标题 ≤16 字单行（54px），>16 字双行（46px, y=318/374）
- [ ] SPC-02 标语为固定文本"慢一点，深一度"（20px, y=520）
- [ ] 无 AI Slop 视觉模式（渐变、emoji图标、彩色图标网格、毛玻璃）
- [ ] 仅包含规定元素，无额外装饰

---

*Layout Implementation · SPC系 v2.2 · Sloth-DeckStudio-Den · 2026-06*
