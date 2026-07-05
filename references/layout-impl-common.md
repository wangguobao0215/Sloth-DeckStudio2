# 通用渲染规则 · 所有版式共享

> 本文件定义所有版式系别（I/S/E/V/T/SPC）共用的渲染规则
> 各系别特殊规则见对应layout-impl-[系别].md文件
> 色彩、字体、画布等基础规范见design-system.md

---

## 1. Chrome层坐标系统

### 1.1 标准Chrome（S/E/V系使用）

**完整Chrome结构（自上而下）：**

```
y=0~3      顶部品牌色线（h=3, fill=#708FA3）
y=3~28     页眉区（Section路径左对齐，品牌标识右对齐）
y=28~30    分割线（stroke=#D1D5DB, stroke-width=0.5）
y=30~94    Action Title区（品牌蓝竖线 + 微软雅黑标题）
y=94~96    分割线（stroke=#D1D5DB, stroke-width=0.5）
y=100~680  内容区（各版式在此排布，高度580px）
y=690~692  分割线（stroke=#D1D5DB, stroke-width=0.5）
y=692~720  页脚区（来源左对齐，页码右对齐）
```

**内容区精确范围：**
- X轴：40~1240（宽1200px）
- Y轴：100~680（高580px）
- 所有版式内容必须在此范围内排布

**标准Chrome SVG骨架：**
```svg
<!-- 品牌蓝线 -->
<rect x="0" y="0" width="1280" height="3" fill="#708FA3"/>  <!-- height ← shape.accent_line_width -->

<!-- 页眉 -->
<text x="40" y="22" font-family="var(--font-body)"
      font-size="10" fill="#9CA3AF" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28"
      stroke="#D1D5DB" stroke-width="0.5"/>

<!-- Action Title -->
<rect x="40" y="36" width="3" height="52" rx="1" fill="#708FA3"/>  <!-- width ← shape.accent_line_width -->
<text x="52" y="70" font-family="var(--font-title)"
      font-size="24" font-weight="bold" fill="#1A1F24">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94"
      stroke="#D1D5DB" stroke-width="0.5"/>

<!-- 内容区（各版式填充） -->

<!-- 页脚（仅页码） -->
<line x1="40" y1="692" x2="1240" y2="692"
      stroke="#D1D5DB" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end"
      font-family="var(--font-body)" font-size="9"
      fill="#9CA3AF">[page_index]</text>
```

**造型 token 消费规则：**
> SlideWright 在生成 Chrome 元素时，须将以下硬编码值替换为当前主题的 `shape` token：
> - 品牌蓝线高度 `3` → `shape.accent_line_width`（CSS 变量 `var(--s-accent-line-width)`）
> - Action Title 侧边条宽度 `3` → `shape.accent_line_width`
> - 分割线 `stroke-width="0.5"` → `shape.card_stroke_width`（CSS 变量 `var(--s-card-stroke-width)`）
> - 卡片圆角 `rx="4"` → `shape.border_radius × 2`（CSS 变量 `calc(var(--s-border-radius) * 2)`）
> - 卡片描边 `stroke-width="0.5"` → `shape.card_stroke_width`
>
> **decoration 模式：** `shape.decoration` 取值 `none` / `geometric` / `organic` / `editorial`，控制装饰风格：
> - `none`：无额外装饰，仅品牌蓝线 + Action Title 侧条 + 分割线（consulting-classic / corporate-clean 默认）
> - `geometric`：可在 impact 页添加几何装饰（线条、点阵），须遵守 §12.1 约束（tech-keynote / data-story 默认）
> - `editorial`：可在标题区添加编辑风装饰线（粗细分明的水平线）（editorial-magazine 默认）
> - `organic`：自然曲线/有机形态装饰（当前无预制主题使用，预留扩展）

### 1.2 极简Chrome（I/T系使用）

**简化结构（仅保留section路径）：**

```
y=0~28     空白（无品牌蓝线、无页眉）
y=28       Section路径标注（可选）
y=40~680   内容区（全画布高度，无标准页脚）
```

**极简Chrome SVG骨架：**
```svg
<!-- Section路径（可选） -->
<text x="40" y="28" font-family="var(--font-body)"
      font-size="10" fill="#9CA3AF" letter-spacing="2">[section_path]</text>

<!-- 内容区（各版式填充，y=40~680） -->

<!-- 页脚（可选，位置灵活） -->
```

**极简Chrome特点：**
- 无品牌蓝线（y=0~3）
- 无完整页眉（仅section路径）
- 无Action Title区（y=30~94）
- 无标准页脚分割线
- 内容区高度更大（y=40~680，高640px）

### 1.3 无Chrome（SPC系使用）

**完全无Chrome结构：**

```
y=0~720    全画布自由排布（无页眉、无标题区、无标准页脚）
```

**无Chrome特点：**
- 无任何标准Chrome元素
- 全画布可自由排布
- 通常用于封面、结尾等特殊页
- 页脚可选，位置自由

---

## 2. 分栏坐标系

### 2.1 单栏布局

| 名称 | x | y | w | h | 适用场景 |
|------|---|---|---|---|---------|
| FULL | 40 | 100 | 1200 | 580 | 单一大内容（图表、大图） |
| FULL-NARROW | 160 | 140 | 960 | 500 | 窄幅内容（长文本） |

**FULL单栏：**
```svg
<rect x="40" y="100" width="1200" height="580" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
```

### 2.2 双栏布局

| 名称 | 左栏 x,w | 右栏 x,w | y | h | 比例 |
|------|---------|---------|---|---|------|
| TWO-EQ | x=40, w=590 | x=650, w=590 | 100 | 580 | 5:5 |
| TWO-L | x=40, w=720 | x=780, w=460 | 100 | 580 | 6:4 |
| TWO-R | x=40, w=460 | x=520, w=720 | 100 | 580 | 4:6 |

**TWO-EQ 双等栏：**
```svg
<!-- 左栏 -->
<rect x="40" y="100" width="590" height="580" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
<!-- 右栏 -->
<rect x="650" y="100" width="590" height="580" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
```

**TWO-L 左宽右窄（6:4）：**
```svg
<!-- 左栏（宽） -->
<rect x="40" y="100" width="720" height="580" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
<!-- 右栏（窄） -->
<rect x="780" y="100" width="460" height="580" rx="4"
      fill="#F3F5F7" stroke="#D1D5DB" stroke-width="0.5"/>
```

### 2.3 三栏布局

| 名称 | 栏1 x,w | 栏2 x,w | 栏3 x,w | y | h |
|------|---------|---------|---------|---|---|
| THREE-EQ | x=40, w=380 | x=440, w=380 | x=840, w=400 | 100 | 580 |

**THREE-EQ 三等栏：**
```svg
<!-- 栏1 -->
<rect x="40" y="100" width="380" height="580" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
<!-- 栏2 -->
<rect x="440" y="100" width="380" height="580" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
<!-- 栏3 -->
<rect x="840" y="100" width="400" height="580" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
```

### 2.4 四栏布局

| 名称 | 栏1 | 栏2 | 栏3 | 栏4 | y | h |
|------|-----|-----|-----|-----|---|---|
| FOUR-EQ | x=40,w=278 | x=338,w=278 | x=636,w=278 | x=934,w=306 | 100 | 580 |

**FOUR-EQ 四等栏：**
```svg
<!-- 栏1 -->
<rect x="40" y="100" width="278" height="580" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
<!-- 栏2 -->
<rect x="338" y="100" width="278" height="580" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
<!-- 栏3 -->
<rect x="636" y="100" width="278" height="580" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
<!-- 栏4 -->
<rect x="934" y="100" width="306" height="580" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
```

---

> **⚠️ 造型 token 覆盖：** 以上所有 `rx="4"` 对应 `shape.border_radius × 2`，`stroke-width="0.5"` 对应 `shape.card_stroke_width`。
> SlideWright 在生成实际 SVG 时，须从当前主题的 shape token 读取值替换。

## 3. 卡片内部排版规则

### 3.1 卡片基础样式

**白色卡片（默认）：**
```svg
<!-- rx ← shape.border_radius×2, stroke-width ← shape.card_stroke_width -->
<rect rx="4" fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
```

**强调卡片（品牌蓝底）：**
```svg
<rect rx="4" fill="#708FA3"/>
<!-- 内部所有文字 fill="#FFFFFF" -->
```

**浅底卡片（Callout/信息框）：**
```svg
<rect rx="4" fill="#EDF2F6" stroke="#708FA3" stroke-width="0.5"/>
```

### 3.2 卡片内部坐标系统

**相对于卡片左上角（card_left, card_top）：**

```
内边距：16px
标题行：y = card_top + 28, font-size=14, Bold, fill=#708FA3
品牌色竖线：x=card_left + 16, y=card_top + 16, w=3, h=14, fill=#708FA3
Bullet起始：y = card_top + 52
Bullet间距：24px
Bullet方块：x=card_left + 16, w=3, h=14, rx=1, fill=#708FA3
Bullet文字：x=card_left + 26, font-size=14, fill=#3D444B
来源标注：x=card_right - 16, y=card_bottom - 10, text-anchor=end, font-size=9, fill=#9CA3AF
```

**卡片内部SVG示例：**
```svg
<!-- 卡片容器 -->
<rect x="40" y="120" width="380" height="300" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>

<!-- 品牌色竖线 -->
<rect x="56" y="136" width="3" height="14" rx="1" fill="#708FA3"/>

<!-- 卡片标题 -->
<text x="66" y="148" font-family="var(--font-body)"
      font-size="14" font-weight="bold" fill="#708FA3">[card_title]</text>

<!-- Bullet 1 -->
<text x="66" y="184" font-family="var(--font-body)"
      font-size="14" fill="#3D444B">[bullet_1]</text>

<!-- Bullet 2 -->
<text x="66" y="208" font-family="var(--font-body)"
      font-size="14" fill="#3D444B">[bullet_2]</text>

<!-- Bullet 3 -->
<text x="66" y="232" font-family="var(--font-body)"
      font-size="14" fill="#3D444B">[bullet_3]</text>
```

### 3.3 卡片内文字换行

**使用tspan实现换行（禁止\n）：**
```svg
<text x="66" y="184" font-family="var(--font-body)"
      font-size="14" fill="#3D444B">
  [line_1]
  <tspan x="66" dy="1.4em">[line_2]</tspan>
  <tspan x="66" dy="1.4em">[line_3]</tspan>
</text>
```

**或使用独立text元素：**
```svg
<text x="66" y="184" font-family="var(--font-body)"
      font-size="14" fill="#3D444B">[line_1]</text>
<text x="66" y="202" font-family="var(--font-body)"
      font-size="14" fill="#3D444B">[line_2]</text>
```

---

## 4. 图表渲染强制规则

### 4.1 chart_renderer.py调用规范

**核心规则：所有图表必须调用chart_renderer.py渲染，禁止手绘坐标**

**调用参数：**
- chart_type: 图表类型（bar/line/horizontal_bar/waterfall/area）
- data: 数据系列（JSON格式）
- container: 容器坐标（x, y, w, h）
- colors: 系列色序（按design-system.md §1.4）

**调用示例（伪代码）：**
```python
chart_svg = chart_renderer.render(
    chart_type="bar",
    data={
        "labels": ["Q1", "Q2", "Q3", "Q4"],
        "values": [120, 180, 150, 210]
    },
    container={"x": 40, "y": 110, "w": 1200, "h": 570},
    colors=["#708FA3", "#5A8A9E", "#C08B5C"]
)
```

### 4.2 图表类型与限制

| 类型 | 适用场景 | 限制条件 |
|------|---------|---------|
| 柱状图 | 分类对比（≤6组） | Y轴必须从0开始 |
| 折线图 | 趋势展示（≤4条线） | 必须标注数据点 |
| 水平条形图 | 排名/进度（≤8条） | 按值降序排列 |
| 瀑布图 | 增减拆解 | 仅用于增减分析 |
| 面积图 | 趋势+体量（≤3层） | 仅用于累计趋势 |

**禁用图表类型**：饼图、3D图表、渐变填充、独立图例

### 4.3 图表通用样式

```
坐标轴颜色：#D1D5DB，线宽=0.5px
刻度标签：font-size=10, fill=#9CA3AF, font-family=var(--font-body)
数据标签：font-size=11, fill=#3D444B, font-family=var(--font-body)
网格线：stroke=#D1D5DB, stroke-width=0.5, stroke-dasharray="4,4"
系列色序：Primary→Secondary→Accent→Primary Light→Success→Warning
数据来源：font-size=9, fill=#9CA3AF, 标注在图表右下角
```

---

## 5. PPTX兼容性约束

### 5.1 箭头绘制

**正确方式：使用polygon**
```svg
<!-- 右箭头 -->
<polygon points="100,50 120,40 120,60" fill="#708FA3"/>
<!-- 下箭头 -->
<polygon points="100,50 90,70 110,70" fill="#708FA3"/>
```

**错误方式：禁止marker+marker-end**
```svg
<!-- 错误 -->
<line x1="100" y1="50" x2="200" y2="50"
      stroke="#708FA3" marker-end="url(#arrowhead)"/>
```

### 5.2 旋转与变换

**禁止group rotate：**
```svg
<!-- 错误 -->
<g transform="rotate(45 100 100)">
  <rect x="50" y="50" width="100" height="100"/>
</g>
```

**正确方式：元素级transform**
```svg
<!-- 正确 -->
<rect x="50" y="50" width="100" height="100"
      transform="rotate(45 100 100)"/>
```

**translate安全可用：**
```svg
<g transform="translate(100, 50)">
  <!-- 内容 -->
</g>
```

### 5.3 文字换行

**禁止\n换行：**
```svg
<!-- 错误 -->
<text x="100" y="100">第一行\n第二行</text>
```

**正确方式：tspan或独立text**
```svg
<!-- 方式1：tspan -->
<text x="100" y="100" font-family="var(--font-body)"
      font-size="14" fill="#3D444B">
  第一行
  <tspan x="100" dy="1.4em">第二行</tspan>
</text>

<!-- 方式2：独立text -->
<text x="100" y="100" font-family="var(--font-body)"
      font-size="14" fill="#3D444B">第一行</text>
<text x="100" y="118" font-family="var(--font-body)"
      font-size="14" fill="#3D444B">第二行</text>
```

### 5.4 特殊字符转义

| 原字符 | 转义 |
|--------|------|
| & | &amp; |
| < | &lt; |
| > | &gt; |
| " | &quot; |

---

## 6. Anti-AI-Slop检查清单

### 6.1 禁用视觉模式

| 模式 | 表现 | 为什么是Slop |
|------|------|-------------|
| 紫蓝渐变背景 | linear-gradient(#667eea, #764ba2) | AI生成物中出现频率最高 |
| emoji/unicode图标 | 用🔥🚀💡代替设计元素 | 零设计含量的占位符 |
| 圆角卡片+左边框 | border-left: 4px solid + border-radius: 12px | Medium/Notion风格AI默认 |
| 毛玻璃模糊背景 | backdrop-filter: blur() + 半透明 | 脱离上下文的潮流装饰 |
| 彩色图标网格 | 6个彩色圆形图标+一行文字 | Landing Page模板AI默认 |
| 无数据支撑的大字 | 没有来源标注的超大数字 | 震撼感靠数据，不靠字号 |
| 装饰性分割线 | 渐变/波浪/虚线分割 | 功能为零的装饰元素 |

### 6.2 判断标准

**如果一个视觉元素去掉后不影响信息传达，它就不应该存在。**

这就是"少即是多"的操作化定义。

### 6.3 文案禁用词

赋能 · 颠覆 · 生态 · 闭环 · 最佳实践 · 全链路 · 一站式 · 显著 · 大幅 · 抓手 · 打法 · 拉通 · 对齐（作动词时） · 颗粒度

---

## 7. 颜色与格式纪律

### 7.1 颜色格式强制规则

**正确：hex格式**
```svg
fill="#708FA3"
stroke="#D1D5DB"
```

**错误：rgb()/hsl()格式**
```svg
fill="rgb(112, 143, 163)"
stroke="hsl(207, 23%, 54%)"
```

**错误：纯黑#000000**
```svg
fill="#000000"  <!-- 禁止 -->
```

**正确：使用Near-Black**
```svg
fill="#1A1F24"  <!-- 最深色 -->
```

### 7.2 半透明效果实现

**正确：使用opacity属性**
```svg
<line stroke="#FFFFFF" stroke-opacity="0.3"/>
<text fill="#FFFFFF" fill-opacity="0.6"/>
<rect fill="#708FA3" fill-opacity="0.2"/>
```

**错误：使用rgba()/hsla()**
```svg
stroke="rgba(255,255,255,0.3)"
fill="rgba(255,255,255,0.6)"
```

### 7.3 语义色双通道

**语义色场景必须同时使用颜色+符号：**
```svg
<!-- Success：颜色+符号 -->
<text fill="#5B8C6F">✓ 达标</text>

<!-- Warning：颜色+符号 -->
<text fill="#B89535">▲ 风险</text>

<!-- Danger：颜色+符号 -->
<text fill="#A85555">✕ 异常</text>
```

**禁止仅靠颜色区分状态**（色盲用户无法识别）

---

## 8. 单行字数限制参考

| 容器宽度 | 14px | 14px | 16px | 24px |
|---------|------|------|------|------|
| 1200px | 46字 | 43字 | 37字 | 26字 |
| 800px | 30字 | 28字 | 25字 | 17字 |
| 600px | 22字 | 21字 | 18字 | 13字 |
| 400px | 15字 | 14字 | 12字 | 8字 |
| 300px | 11字 | 10字 | 9字 | 6字 |

**超出时必须换行**（使用tspan或独立text），禁止依赖容器自动截断。

---

## 9. 视觉节奏约束

### 9.1 版式多样性规则

- 连续3页不得使用同一系别版式
- 每10页至少1页I系（震撼）
- 每8-10页至少1页T系（过渡）
- 10页滑动窗口内，版式系别种类≥5种

### 9.2 信息密度控制

根据交付模式（deck_mode）控制密度：

| 交付模式 | 场景 | bullets上限 | 每条字数上限 | 页面信息密度 |
|---------|------|------------|------------|------------|
| presenting | 路演、发布会 | ≤3条 | ≤15字 | 40-60% |
| hybrid（默认） | 客户汇报、顾问报告 | ≤5条 | ≤20字 | 60-80% |
| reading | 分析报告、白皮书 | ≤7条 | ≤30字 | 80-95% |

**一页一消息**：每页只传递一个核心信息。Action Title中含"和/与/并且/同时"→标记需要拆页。

---

## 10. 输出前自检清单

### 10.1 通用检查项（所有版式）

- [ ] 所有[占位符]已替换（SVG中无[或]）
- [ ] viewBox="0 0 1280 720"
- [ ] 所有色值为hex格式，无rgb()/hsl()
- [ ] 无纯黑#000000（最深用#1A1F24）
- [ ] 特殊字符已转义（&<>"）
- [ ] 无禁用元素（饼图/3D/渐变/投影）
- [ ] 无AI Slop视觉模式（§6逐项检查）
- [ ] 语义色场景有符号双通道
- [ ] 单行文字未超出容器宽度
- [ ] 有数据来源标注
- [ ] Chrome类型与版式系别匹配

### 10.2 Chrome匹配规则

| 系别 | Chrome类型 | 检查点 |
|------|-----------|--------|
| S系（结构） | 标准Chrome | 完整页眉+Action Title+页脚 |
| E系（说明） | 标准Chrome | 完整页眉+Action Title+页脚 |
| V系（证据） | 标准Chrome | 完整页眉+Action Title+页脚 |
| I系（震撼） | 极简Chrome | 仅section路径 |
| T系（过渡） | 极简Chrome | 仅section路径 |
| SPC系（特殊） | 无Chrome | 无页眉、无标题区 |

### 10.3 图表专项检查（V系）

- [ ] 所有图表调用chart_renderer.py（核心强制规则）
- [ ] Y轴从0开始（柱状图）
- [ ] 数据标签font-size=11, fill=#3D444B
- [ ] 坐标轴颜色=#D1D5DB, 线宽=0.5px
- [ ] 系列色序按design-system.md §1.4
- [ ] 无禁用图表类型（饼图、3D、渐变）

---

## 11. 数字格式规范

### 11.1 格式标准

| 类型 | 格式 | 示例 |
|------|------|------|
| 货币 | ¥X,XXX,XXX（千分位逗号） | ¥1,200,000 |
| 百分比 | X.X%（不用"约X成"） | 37.5% |
| 日期 | YYYY-MM | 2026-06 |
| 大数 | X.X万亿（不用长串0） | 1.2万亿 |
| 数字字体 | Consolas等宽 | font-family="var(--font-mono)" |

### 11.2 数字字体

**所有数字使用等宽字体：**
```svg
<text font-family="var(--font-mono)" font-size="28"
      font-weight="bold" fill="#1A1F24">¥1,234,567</text>
```

---

## 12. 品牌预设处理

### 12.1 品牌定制优先级

| 优先级 | 资产类型 | 处理方式 |
|--------|---------|---------|
| 1 | 品牌主色 | 替换Primary色，整套色系重新派生 |
| 2 | 品牌字体 | 替换标题/正文字体声明 |
| 3 | Logo | 替换页眉品牌标识位 |
| 4 | 品牌名 | 替换页眉文字 |

### 12.2 品牌色派生规则

用户提供主色后，自动派生完整色板：
- Primary = 用户主色
- Primary Dark = 主色明度-20%
- Primary Light = 主色明度+30%
- Secondary = 主色色相旋转+30°
- Accent = 主色互补色（色相旋转180°）
- 中性色序列保持不变

**品牌预设不改变版式结构、坐标系统和排版规则**——只替换色彩和字体。

---

## 13. 技术图表渲染原语

> 从 fireworks-tech-graph 吸收。SlideWright 渲染技术图表页时遵循以下原语规范。

### 13.1 渲染顺序

技术图表 SVG 的绘制顺序（Z-order）：

```
defs（marker/filter/style）→ 画布背景 → 标题 → 容器层 → 箭头 → 节点 → 箭头标签 → 图例 → 页脚
```

箭头必须在节点之前绘制，这样节点会覆盖箭头的端点，视觉上更干净。

### 13.2 箭头渲染规范

**PPTX 兼容铁律：必须用 `<polygon>` 画箭头头部，禁止用 `<marker>`。**

```svg
<!-- ✅ 正确：polygon 箭头 -->
<line x1="100" y1="200" x2="200" y2="200" stroke="#2563eb" stroke-width="2"/>
<polygon points="200,195 212,200 200,205" fill="#2563eb"/>

<!-- ❌ 错误：marker 箭头（PPTX 不支持） -->
<line x1="100" y1="200" x2="200" y2="200" stroke="#2563eb" marker-end="url(#arrow)"/>
```

**正交路由：** 箭头优先走 L 形路径（水平→垂直或垂直→水平），避免斜线穿越组件。

**标签避让：** 箭头标签使用 offset-first 策略，在多个候选位置中选择与已有元素不重叠的位置。标签距节点 ≥ 10px。

**走廊系统：** 平行箭头走不同走廊（corridor_x/corridor_y），间距 15-20px。不可避免交叉时用跳跃弧（5/7/9px 半径递进）。

### 13.3 节点渲染规范

节点通过 `kind` 字段选择形状，完整映射见 `references/diagram-semantics.md` §1.1。

核心渲染逻辑：
- `rect`：标准圆角矩形，rx=10
- `double_rect`：嵌套两个 rect，内缩 6px，内框 opacity=0.65（表示 LLM/Agent）
- `hexagon`：六边形路径（表示 API Gateway/Agent）
- `cylinder`：椭圆顶+矩形体+底部椭圆（表示数据库）
- `diamond`：菱形 `<polygon>` 4 点（表示决策/里程碑）
- `parallelogram`：平行四边形，skewX=-15（表示 I/O 数据）

### 13.4 布局间距常量

| 常量 | 值 | 说明 |
|------|-----|------|
| 网格基础单位 | 8px | 所有坐标对齐到 8px 网格 |
| 同层节点间距 | 80-120px | 取决于节点宽度 |
| 层间垂直间距 | 120px | 架构图标准 |
| 画布边距 | 40-60px | 最小 40px |
| 路由间距 | 24px | routing_padding 默认值 |
| 标签距节点 | ≥ 10px | 安全距离 |
| 平行箭头间距 | 15-20px | 走廊间距 |

### 13.5 视觉风格应用

技术图表页根据 Blueprint 的 `diagram_style` 字段（1-8）加载对应风格参数。完整 8 种风格定义见 `references/visual-styles.md`。

风格参数通过 CSS 变量注入 SVG `<style>` 块，与品牌预设的 token 注入机制一致。

### 13.6 6 种图表类型的 ViewBox 规范

| 图表类型 | 标准 ViewBox | 高栈 ViewBox |
|---------|-------------|-------------|
| 架构图 | 0 0 960 600 | 0 0 960 800 |
| 流程图 | 0 0 960 640 | - |
| 时序图 | 0 0 960 700 | 高度=80+(消息数×50) |
| 数据流图 | 0 0 960 600 | 0 0 960 800 |
| 对比矩阵 | 0 0 960 620 | - |
| 时间线 | 0 0 960 400 | 0 0 1200 400 |

---

*Layout Implementation · Common v1.3 · Sloth-DeckStudio-Den · 2026-06-09*
