# Slide Components · 可复用组件库

> **用途：** SlideWright 在渲染页面时，可以从组件库中选取预定义的 SVG 组件块，
> 像搭积木一样组合到版式骨架中，而非每次都从头绘制。
>
> **加载时机：** 按需加载。当 SlideWright 需要某个组件时，从本文件复制对应 SVG 模板。

---

## 组件索引

| 组件 | ID | 尺寸(参考) | 适用场景 | 可定制参数 |
|------|-----|-----------|---------|-----------|
| KPI 大数字卡 | `kpi-hero` | S/M/L | 单一核心指标展示 | number, label, trend, color, size |
| 对比数字对 | `dual-number` | 可伸缩 | 两个值的反差对比 | left_val, right_val, left_label, right_label |
| 引用块 | `quote-block` | w≤600 | 专家引言/政策引用 | text, attribution |
| 数据洞察卡 | `insight-card` | w≤400, h≤200 | 数据发现+结论 | number, context, conclusion |
| 图标列表组 | `icon-list` | 可伸缩 | 2-4 项要点 | items[{icon, title, desc}] |
| 图表容器 | `chart-wrapper` | 可伸缩 | 任何图表的外框 | title, unit, source, chart_area |
| 时间线节点 | `timeline-node` | 可伸缩 | 里程碑/阶段标记 | date, event, description |
| 状态标签 | `badge` | 内联 | 分类/状态/优先级 | text, color_type |
| 图片卡片 | `image-card` | 可伸缩 | 图片+说明 | image_ref, caption, overlay_text |
| 进度指示器 | `progress-bar` | w≤400 | 完成度/达标率 | percentage, label, color |
| 数据表格 | `data-table` | 可伸缩 | 多行数据展示 | headers, rows, highlight_col |
| 对比矩阵 | `comparison-matrix` | 可伸缩 | 多维度对比 | headers, items, scores |
| 流程图 | `process-flow` | 可伸缩 | 步骤/流程展示 | steps[{label, desc}] |
| 组织架构图 | `org-chart` | 可伸缩 | 层级/团队结构 | nodes[{label, role, children}] |

### 尺寸变体说明

`kpi-hero` 支持三种尺寸变体，通过 `size` 参数选择：

| 变体 | 数字字号 | 标签字号 | 适用场景 |
|------|---------|---------|---------|
| **S** (小) | 48px | 12px | 多指标并排（3-4 个）、栏内嵌入 |
| **M** (中，默认) | 72px | 14px | 单指标突出、图表上方摘要 |
| **L** (大) | 96px | 16px | 全屏焦点、封面/章节核心数据 |

---

## 组件 SVG 模板

### kpi-hero · KPI 大数字卡

```svg
<!-- kpi-hero: 单一核心指标（默认 M 尺寸） -->
<!-- 参数: [number] [label] [trend_arrow] [trend_text] [color] -->
<!-- 尺寸变体: size=S → font-size 48/12; size=M → 72/14; size=L → 96/16 -->
<g class="component kpi-hero kpi-hero--[size]">
  <text x="[cx]" y="[cy]" text-anchor="middle"
        font-family="var(--font-title)" font-size="[number_size]"
        font-weight="bold" fill="[color]">[number]</text>
  <text x="[cx]" y="[cy + number_size*0.42]" text-anchor="middle"
        font-family="var(--font-body)" font-size="[label_size]"
        fill="var(--c-medium)">[label]</text>
  <!-- 趋势箭头（可选） -->
  <polygon points="[cx+60],[cy-20] [cx+70],[cy-30] [cx+80],[cy-20]"
           fill="[trend_color]"/>
  <text x="[cx+90]" y="[cy-20]"
        font-family="var(--font-body)" font-size="12"
        fill="[trend_color]">[trend_text]</text>
</g>
```

**尺寸映射表：**
- `size=S`: `[number_size]=48`, `[label_size]=12` → 多指标并排（3-4个）
- `size=M`: `[number_size]=72`, `[label_size]=14` → 单指标突出（默认）
- `size=L`: `[number_size]=96`, `[label_size]=16` → 全屏焦点/封面核心数据

**组合示例：** 在 SPC-01 封面页中，`kpi-hero` (L) 放在中心位置展示核心数据；在 V-01 图表全屏中，`kpi-hero` (M) 放在图表上方作为摘要；在 S-03 三栏卡片中，每栏用 `kpi-hero` (S)。

---

### dual-number · 对比数字对

```svg
<!-- dual-number: 两个值的反差 -->
<!-- 参数: [left_val] [left_label] [right_val] [right_label] [separator] -->
<g class="component dual-number">
  <text x="[cx-80]" y="[cy]" text-anchor="end"
        font-family="var(--font-title)" font-size="48"
        font-weight="bold" fill="var(--c-primary)">[left_val]</text>
  <text x="[cx-80]" y="[cy+24]" text-anchor="end"
        font-family="var(--font-body)" font-size="12"
        fill="var(--c-medium)">[left_label]</text>
  <!-- 分隔符（vs / → / :） -->
  <text x="[cx]" y="[cy]" text-anchor="middle"
        font-family="var(--font-body)" font-size="24"
        fill="var(--c-light)">[separator]</text>
  <text x="[cx+80]" y="[cy]" text-anchor="start"
        font-family="var(--font-title)" font-size="48"
        font-weight="bold" fill="var(--c-accent)">[right_val]</text>
  <text x="[cx+80]" y="[cy+24]" text-anchor="start"
        font-family="var(--font-body)" font-size="12"
        fill="var(--c-medium)">[right_label]</text>
</g>
```

---

### quote-block · 引用块

```svg
<!-- quote-block: 专家引言 -->
<!-- 参数: [text] [attribution] -->
<g class="component quote-block">
  <!-- 左引号装饰 -->
  <text x="[x]" y="[y]" font-family="var(--font-title)"
        font-size="48" fill="var(--c-primary-lt)">"</text>
  <!-- 引用文字 -->
  <text x="[x+30]" y="[y+10]" font-family="var(--font-body)"
        font-size="16" fill="var(--c-body)" font-style="italic">
    <tspan x="[x+30]" dy="0">[text_line_1]</tspan>
    <tspan x="[x+30]" dy="1.5em">[text_line_2]</tspan>
  </text>
  <!-- 署名 -->
  <text x="[x+30]" y="[y+60]" font-family="var(--font-body)"
        font-size="12" fill="var(--c-medium)">— [attribution]</text>
</g>
```

---

### insight-card · 数据洞察卡

```svg
<!-- insight-card: 数据发现+结论 -->
<!-- 参数: [number] [context] [conclusion] [accent_color] -->
<g class="component insight-card">
  <rect x="[x]" y="[y]" width="380" height="180" rx="4"
        fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
  <!-- 左侧色条 -->
  <rect x="[x]" y="[y]" width="4" height="180" rx="2"
        fill="[accent_color]"/>
  <!-- 大数字 -->
  <text x="[x+30]" y="[y+50]" font-family="var(--font-title)"
        font-size="36" font-weight="bold" fill="[accent_color]">[number]</text>
  <!-- 上下文 -->
  <text x="[x+30]" y="[y+80]" font-family="var(--font-body)"
        font-size="12" fill="var(--c-medium)">[context]</text>
  <!-- 结论 -->
  <text x="[x+30]" y="[y+120]" font-family="var(--font-body)"
        font-size="14" font-weight="bold" fill="var(--c-near-black)">[conclusion]</text>
</g>
```

---

### chart-wrapper · 图表容器

```svg
<!-- chart-wrapper: 图表外框（标题+单位+来源+图表区） -->
<!-- 参数: [title] [unit] [source] [chart_svg] -->
<g class="component chart-wrapper">
  <!-- 标题区 -->
  <text x="[x]" y="[y-10]" font-family="var(--font-title)"
        font-size="14" font-weight="bold" fill="var(--c-near-black)">[title]</text>
  <text x="[x+w]" y="[y-10]" text-anchor="end"
        font-family="var(--font-body)" font-size="12"
        fill="var(--c-light)">单位：[unit]</text>
  <!-- 图表区域（由 chart_renderer 填充） -->
  <g transform="translate([x],[y])">
    [chart_svg]
  </g>
  <!-- 来源 -->
  <text x="[x]" y="[y+h+20]" font-family="var(--font-body)"
        font-size="9" fill="var(--c-light)">来源：[source]</text>
</g>
```

---

### badge · 状态标签

```svg
<!-- badge: 分类/状态标签 -->
<!-- 参数: [text] [color_type: primary|success|warning|danger] -->
<g class="component badge">
  <rect x="[x]" y="[y-14]" width="[text_width+16]" height="20"
        rx="10" fill="[bg_color]" fill-opacity="0.15"/>
  <text x="[x+8]" y="[y]" font-family="var(--font-body)"
        font-size="12" font-weight="bold" fill="[text_color]">[text]</text>
</g>
```

颜色映射：`primary` → `var(--c-primary)`, `success` → `var(--c-success)`, `warning` → `var(--c-warning)`, `danger` → `var(--c-danger)`

---

### progress-bar · 进度指示器

```svg
<!-- progress-bar: 完成度/达标率 -->
<!-- 参数: [percentage] [label] [color] -->
<g class="component progress-bar">
  <!-- 背景条 -->
  <rect x="[x]" y="[y]" width="[bar_width]" height="12"
        rx="6" fill="var(--c-surface)"/>
  <!-- 进度条 -->
  <rect x="[x]" y="[y]" width="[bar_width * percentage / 100]" height="12"
        rx="6" fill="[color]"/>
  <!-- 标签 -->
  <text x="[x]" y="[y-8]" font-family="var(--font-body)"
        font-size="12" fill="var(--c-body)">[label]</text>
  <text x="[x + bar_width]" y="[y-8]" text-anchor="end"
        font-family="var(--font-body)" font-size="12"
        font-weight="bold" fill="[color]">[percentage]%</text>
</g>
```

---

### icon-list · 图标列表组

```svg
<!-- icon-list: 2-4 项要点列表 -->
<!-- 参数: items[{icon_char, title, desc}] · 每项纵向排列，间距 [item_gap] -->
<g class="component icon-list">
  <!-- 项目 1 -->
  <g transform="translate([x],[y])">
    <!-- 图标（用单字符或 Unicode 符号替代 SVG 图标） -->
    <circle cx="16" cy="12" r="16" fill="var(--c-primary)" fill-opacity="0.1"/>
    <text x="16" y="17" text-anchor="middle" font-size="16"
          fill="var(--c-primary)">[icon_1]</text>
    <!-- 标题 -->
    <text x="44" y="10" font-family="var(--font-title)" font-size="14"
          font-weight="bold" fill="var(--c-near-black)">[title_1]</text>
    <!-- 描述 -->
    <text x="44" y="26" font-family="var(--font-body)" font-size="12"
          fill="var(--c-medium)">[desc_1]</text>
  </g>
  <!-- 项目 2（重复结构，y 偏移 += [item_gap]） -->
  <g transform="translate([x],[y + item_gap])">
    <circle cx="16" cy="12" r="16" fill="var(--c-primary)" fill-opacity="0.1"/>
    <text x="16" y="17" text-anchor="middle" font-size="16"
          fill="var(--c-primary)">[icon_2]</text>
    <text x="44" y="10" font-family="var(--font-title)" font-size="14"
          font-weight="bold" fill="var(--c-near-black)">[title_2]</text>
    <text x="44" y="26" font-family="var(--font-body)" font-size="12"
          fill="var(--c-medium)">[desc_2]</text>
  </g>
  <!-- 项目 3-4 按同样模式继续 -->
</g>
```

**图标建议：** 使用 Unicode 符号（★ ● ◆ ▲ ▶ ✓ → ⊕）或单字母大写。避免嵌入外部 SVG 图标文件。

---

### timeline-node · 时间线节点

```svg
<!-- timeline-node: 里程碑/阶段标记 -->
<!-- 参数: [date] [event] [description] [is_active] -->
<!-- 多个节点横向排列时，通过 [node_gap] 控制间距 -->
<g class="component timeline-node">
  <!-- 连线（横向） -->
  <line x1="[x]" y1="[y+20]" x2="[x + node_gap]" y2="[y+20]"
        stroke="var(--c-border)" stroke-width="2"/>
  <!-- 节点圆点 -->
  <circle cx="[x]" cy="[y+20]" r="8"
          fill="[is_active ? var(--c-primary) : var(--c-surface)]"
          stroke="var(--c-primary)" stroke-width="2"/>
  <!-- 日期 -->
  <text x="[x]" y="[y]" text-anchor="middle"
        font-family="var(--font-mono)" font-size="10"
        fill="var(--c-medium)">[date]</text>
  <!-- 事件标题 -->
  <text x="[x]" y="[y+45]" text-anchor="middle"
        font-family="var(--font-title)" font-size="14"
        font-weight="bold" fill="var(--c-near-black)">[event]</text>
  <!-- 描述（可选） -->
  <text x="[x]" y="[y+62]" text-anchor="middle"
        font-family="var(--font-body)" font-size="10"
        fill="var(--c-medium)">[description]</text>
</g>
```

**排列方式：** 横向时间线用 `node_gap=140` 排列 4-5 个节点；纵向时间线旋转 90° 排列。

---

### image-card · 图片卡片

```svg
<!-- image-card: 图片+说明 -->
<!-- 参数: [image_ref] [caption] [overlay_text] -->
<g class="component image-card">
  <!-- 图片区域 -->
  <rect x="[x]" y="[y]" width="[w]" height="[h]" rx="4"
        fill="var(--c-surface)" stroke="var(--c-border)" stroke-width="0.5"/>
  <!-- 图片（base64 或外部路径） -->
  <image x="[x]" y="[y]" width="[w]" height="[h]"
         href="[image_ref]" preserveAspectRatio="xMidYMid slice"
         clip-path="url(#clip-card)"/>
  <!-- 遮罩渐变（底部半透明，用于叠加文字） -->
  <defs>
    <linearGradient id="img-card-overlay" x1="0" y1="0.6" x2="0" y2="1">
      <stop offset="0%" stop-color="#000" stop-opacity="0"/>
      <stop offset="100%" stop-color="#000" stop-opacity="0.5"/>
    </linearGradient>
    <clipPath id="clip-card">
      <rect x="[x]" y="[y]" width="[w]" height="[h]" rx="4"/>
    </clipPath>
  </defs>
  <rect x="[x]" y="[y]" width="[w]" height="[h]" rx="4"
        fill="url(#img-card-overlay)"/>
  <!-- 叠加文字（可选） -->
  <text x="[x+10]" y="[y+h-15]" font-family="var(--font-title)"
        font-size="14" font-weight="bold"
        fill="var(--c-white)">[overlay_text]</text>
  <!-- 说明（图片下方） -->
  <text x="[x]" y="[y+h+16]" font-family="var(--font-body)"
        font-size="10" fill="var(--c-medium)">[caption]</text>
</g>
```

---

### data-table · 数据表格

```svg
<!-- data-table: 多行结构化数据 -->
<!-- 参数: [headers] [rows] [highlight_col] [col_widths] -->
<g class="component data-table">
  <!-- 表头 -->
  <rect x="[x]" y="[y]" width="[table_w]" height="[header_h]"
        fill="var(--c-primary)"/>
  <text x="[x + col_1_offset]" y="[y + header_h - 8]"
        font-family="var(--font-title)" font-size="12"
        font-weight="bold" fill="var(--c-white)">[header_1]</text>
  <text x="[x + col_2_offset]" y="[y + header_h - 8]"
        font-family="var(--font-title)" font-size="12"
        font-weight="bold" fill="var(--c-white)">[header_2]</text>
  <text x="[x + col_3_offset]" y="[y + header_h - 8]"
        font-family="var(--font-title)" font-size="12"
        font-weight="bold" fill="var(--c-white)">[header_3]</text>
  <!-- 数据行（交替背景色） -->
  <!-- Row 1（奇数行 → surface 背景） -->
  <rect x="[x]" y="[y + header_h]" width="[table_w]" height="[row_h]"
        fill="var(--c-surface)"/>
  <text x="[x + col_1_offset]" y="[y + header_h + row_h - 8]"
        font-family="var(--font-body)" font-size="12"
        fill="var(--c-body)">[row1_col1]</text>
  <text x="[x + col_2_offset]" y="[y + header_h + row_h - 8]"
        font-family="var(--font-mono)" font-size="12"
        fill="var(--c-body)">[row1_col2]</text>
  <text x="[x + col_3_offset]" y="[y + header_h + row_h - 8]"
        font-family="var(--font-mono)" font-size="12"
        fill="var(--c-body)">[row1_col3]</text>
  <!-- Row 2（偶数行 → white 背景） -->
  <rect x="[x]" y="[y + header_h + row_h]" width="[table_w]" height="[row_h]"
        fill="var(--c-white)"/>
  <!-- ... 重复直到最后一行 -->
  <!-- 高亮列（可选）：在 highlight_col 列叠加透明色块 -->
  <rect x="[x + highlight_col_offset]" y="[y + header_h]"
        width="[highlight_col_w]" height="[rows * row_h]"
        fill="var(--c-primary)" fill-opacity="0.06"/>
  <!-- 底部分隔线 -->
  <line x1="[x]" y1="[y + header_h + total_rows * row_h]"
        x2="[x + table_w]" y2="[y + header_h + total_rows * row_h]"
        stroke="var(--c-border)" stroke-width="1"/>
</g>
```

**参数映射：**
- `[header_h]` = 32, `[row_h]` = 28（标准），`[row_h]` = 36（宽松）
- `[table_w]` 由 `[col_widths]` 数组之和决定
- `[highlight_col]` 为 0-indexed 列号；-1 表示无高亮

---

### comparison-matrix · 对比矩阵

```svg
<!-- comparison-matrix: 多维度对比评估 -->
<!-- 参数: [headers] [items] [scores: 1-5] -->
<g class="component comparison-matrix">
  <!-- 表头行 -->
  <text x="[x + label_w + 10]" y="[y + 20]" text-anchor="middle"
        font-family="var(--font-title)" font-size="12"
        font-weight="bold" fill="var(--c-near-black)">[header_A]</text>
  <text x="[x + label_w + cell_w + 10]" y="[y + 20]" text-anchor="middle"
        font-family="var(--font-title)" font-size="12"
        font-weight="bold" fill="var(--c-near-black)">[header_B]</text>
  <text x="[x + label_w + cell_w*2 + 10]" y="[y + 20]" text-anchor="middle"
        font-family="var(--font-title)" font-size="12"
        font-weight="bold" fill="var(--c-near-black)">[header_C]</text>
  <!-- 对比项行 -->
  <!-- Row 1 -->
  <text x="[x]" y="[y + 50]" font-family="var(--font-body)"
        font-size="12" fill="var(--c-body)">[item_1]</text>
  <!-- 评分用圆点填充度表示：● 满分 / ◐ 半分 / ○ 空分 -->
  <text x="[x + label_w + 10]" y="[y + 50]" text-anchor="middle"
        font-size="14" fill="var(--c-primary)">[score_A1_glyph]</text>
  <text x="[x + label_w + cell_w + 10]" y="[y + 50]" text-anchor="middle"
        font-size="14" fill="var(--c-secondary)">[score_B1_glyph]</text>
  <text x="[x + label_w + cell_w*2 + 10]" y="[y + 50]" text-anchor="middle"
        font-size="14" fill="var(--c-accent)">[score_C1_glyph]</text>
  <!-- Row 2-N 重复，y += 30 -->
  <!-- 行分隔线 -->
  <line x1="[x]" y1="[y + 35]" x2="[x + total_w]" y2="[y + 35]"
        stroke="var(--c-border)" stroke-width="0.5"/>
</g>
```

**评分符号映射：** `5=●●●●●`, `4=●●●●○`, `3=●●●○○`, `2=●●○○○`, `1=●○○○○`。也可用数字（如 `9/10`）替代符号。

---

### process-flow · 流程图

```svg
<!-- process-flow: 步骤/流程展示 -->
<!-- 参数: steps[{label, desc}] · 横向排列，箭头连接 -->
<g class="component process-flow">
  <!-- Step 1 -->
  <g transform="translate([x],[y])">
    <rect x="0" y="0" width="[step_w]" height="[step_h]" rx="4"
          fill="var(--c-white)" stroke="var(--c-primary)" stroke-width="1.5"/>
    <text x="[step_w/2]" y="8" text-anchor="middle"
          font-family="var(--font-mono)" font-size="10"
          fill="var(--c-primary)">01</text>
    <text x="[step_w/2]" y="[step_h/2 + 4]" text-anchor="middle"
          font-family="var(--font-title)" font-size="14"
          font-weight="bold" fill="var(--c-near-black)">[step_1_label]</text>
    <text x="[step_w/2]" y="[step_h - 8]" text-anchor="middle"
          font-family="var(--font-body)" font-size="10"
          fill="var(--c-medium)">[step_1_desc]</text>
  </g>
  <!-- 连接箭头 -->
  <line x1="[x + step_w]" y1="[y + step_h/2]"
        x2="[x + step_w + arrow_gap]" y2="[y + step_h/2]"
        stroke="var(--c-primary)" stroke-width="1.5"
        marker-end="url(#arrow-head)"/>
  <defs>
    <marker id="arrow-head" markerWidth="8" markerHeight="6"
            refX="8" refY="3" orient="auto">
      <path d="M0,0 L8,3 L0,6 Z" fill="var(--c-primary)"/>
    </marker>
  </defs>
  <!-- Step 2（x 偏移 += step_w + arrow_gap） -->
  <g transform="translate([x + step_w + arrow_gap],[y])">
    <rect x="0" y="0" width="[step_w]" height="[step_h]" rx="4"
          fill="var(--c-white)" stroke="var(--c-primary)" stroke-width="1.5"/>
    <text x="[step_w/2]" y="8" text-anchor="middle"
          font-family="var(--font-mono)" font-size="10"
          fill="var(--c-primary)">02</text>
    <text x="[step_w/2]" y="[step_h/2 + 4]" text-anchor="middle"
          font-family="var(--font-title)" font-size="14"
          font-weight="bold" fill="var(--c-near-black)">[step_2_label]</text>
    <text x="[step_w/2]" y="[step_h - 8]" text-anchor="middle"
          font-family="var(--font-body)" font-size="10"
          fill="var(--c-medium)">[step_2_desc]</text>
  </g>
  <!-- Step 3-N 按同样模式继续 -->
</g>
```

**参数映射：**
- `[step_w]` = 140（标准）, `[step_h]` = 80
- `[arrow_gap]` = 30
- 3-5 步横向排列；>5 步考虑折行或纵向排列

---

### org-chart · 组织架构图

```svg
<!-- org-chart: 层级/团队结构 -->
<!-- 参数: nodes[{label, role}] · 树形布局，连线表示层级 -->
<g class="component org-chart">
  <!-- 顶层节点 -->
  <g transform="translate([cx - node_w/2],[y])">
    <rect x="0" y="0" width="[node_w]" height="[node_h]" rx="4"
          fill="var(--c-primary)"/>
    <text x="[node_w/2]" y="[node_h/2 - 2]" text-anchor="middle"
          font-family="var(--font-title)" font-size="14"
          font-weight="bold" fill="var(--c-white)">[root_label]</text>
    <text x="[node_w/2]" y="[node_h/2 + 14]" text-anchor="middle"
          font-family="var(--font-body)" font-size="10"
          fill="var(--c-primary-lt)">[root_role]</text>
  </g>
  <!-- 垂直连线 -->
  <line x1="[cx]" y1="[y + node_h]" x2="[cx]" y2="[y + node_h + 20]"
        stroke="var(--c-border)" stroke-width="1.5"/>
  <!-- 水平分配线 -->
  <line x1="[cx - child_gap]" y1="[y + node_h + 20]"
        x2="[cx + child_gap]" y2="[y + node_h + 20]"
        stroke="var(--c-border)" stroke-width="1.5"/>
  <!-- 子节点 1 -->
  <g transform="translate([cx - child_gap - node_w/2],[y + node_h + 20])">
    <line x1="[node_w/2]" y1="0" x2="[node_w/2]" y2="15"
          stroke="var(--c-border)" stroke-width="1.5"/>
    <rect x="0" y="15" width="[node_w]" height="[node_h]" rx="4"
          fill="var(--c-white)" stroke="var(--c-primary)" stroke-width="1"/>
    <text x="[node_w/2]" y="[15 + node_h/2 - 2]" text-anchor="middle"
          font-family="var(--font-title)" font-size="12"
          fill="var(--c-near-black)">[child_1_label]</text>
    <text x="[node_w/2]" y="[15 + node_h/2 + 12]" text-anchor="middle"
          font-family="var(--font-body)" font-size="9"
          fill="var(--c-medium)">[child_1_role]</text>
  </g>
  <!-- 子节点 2 -->
  <g transform="translate([cx + child_gap - node_w/2],[y + node_h + 20])">
    <line x1="[node_w/2]" y1="0" x2="[node_w/2]" y2="15"
          stroke="var(--c-border)" stroke-width="1.5"/>
    <rect x="0" y="15" width="[node_w]" height="[node_h]" rx="4"
          fill="var(--c-white)" stroke="var(--c-primary)" stroke-width="1"/>
    <text x="[node_w/2]" y="[15 + node_h/2 - 2]" text-anchor="middle"
          font-family="var(--font-title)" font-size="12"
          fill="var(--c-near-black)">[child_2_label]</text>
    <text x="[node_w/2]" y="[15 + node_h/2 + 12]" text-anchor="middle"
          font-family="var(--font-body)" font-size="9"
          fill="var(--c-medium)">[child_2_role]</text>
  </g>
  <!-- 更多子节点按 child_gap 间距继续排列 -->
</g>
```

**参数映射：**
- `[node_w]` = 130, `[node_h]` = 50
- `[child_gap]` = 150（2 子节点）/ 200（3 子节点）
- 最多展示 2 层（根 + 子节点）；更深层级拆为多页

---

## 组件组合规则

### 组合原则

1. **组件是积木，不是页面。** 组件不含 Chrome 层，不含 viewBox，不含 `:root` CSS 变量。它们嵌入到骨架的 content area 中。
2. **坐标相对化。** 组件内部坐标以 `[x]` `[y]` 为原点（左上角），SlideWright 在放置时通过 `transform="translate(x,y)"` 定位。
3. **尺寸可伸缩。** 组件的 width/height 参数由 SlideWright 根据版式空间分配。
4. **颜色走变量。** 所有颜色引用 `var(--c-*)` CSS 变量，不使用硬编码 hex。

### 常见组合模式

| 组合 | 组件 | 适用版式 |
|------|------|---------|
| KPI + 图表 | `kpi-hero` + `chart-wrapper` | V-02 图表+洞察 |
| 洞察 + 引用 | `insight-card` + `quote-block` | S-02 双栏卡片 |
| 列表 + 进度 | `icon-list` + `progress-bar` | S-03 三栏卡片 |
| 对比 + 标签 | `dual-number` + `badge` | I-02 对比分割 |
| 时间线 + 图片 | `timeline-node` + `image-card` | E-01 图文并排 |
| 表格 + 洞察 | `data-table` + `insight-card` | I-03 数据+结论 |
| 流程 + 进度 | `process-flow` + `progress-bar` | T-01 时间轴 |
| 矩阵 + 标签 | `comparison-matrix` + `badge` | I-02 对比分割 |
| 组织 + 图标列表 | `org-chart` + `icon-list` | E-02 左右并排 |
| KPI组 + 对比 | `kpi-hero`(S×3) + `dual-number` | V-03 多指标仪表板 |

---

*Slide Components v1.1 · Sloth-DeckStudio-Den · 2026-06-04*
