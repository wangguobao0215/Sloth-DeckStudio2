# SVG Skeletons · I系 · Impact 震撼

> 使用方式：复制对应骨架 → 替换所有 `[占位符]` → 不改坐标。
> CSS变量声明见 `svg-skeletons.md` 主文件。
>
> **观点区约定 (SlideWright v1.5)**：每个页面必须包含 `[VIEWPOINT_ZONE]`，用于渲染"所以呢"(So What) 观点。
> I系观点区为"大字宣言"样式——大号居中文字，承载核心断言。位置在 Chrome 下方、主内容上方。

---

## I-01 单数字超大屏

```svg
<!-- 极简Chrome · 无标准标题区 -->
<text x="40" y="28" font-family="var(--font-body)" font-size="10"
      fill="var(--c-light)" letter-spacing="2">[section_path]</text>

<!-- ═══ 观点区 Viewpoint Zone (大字宣言) ═══ -->
<!-- 位置：Chrome下方，核心断言区域 -->
<!-- I-01: 大数字前的主旨概括 -->
<g id="viewpoint-zone">
  <text x="140" y="140" font-family="var(--font-title)" font-size="24"
        font-weight="bold" fill="var(--c-near-black)">[VIEWPOINT_TEXT]</text>
</g>

<!-- 大数字 -->
<text x="140" y="380" font-family="var(--font-title)" font-size="180"
      font-weight="bold" fill="var(--c-primary)">[big_number]</text>

<!-- 细分隔线 -->
<line x1="140" y1="410" x2="420" y2="410"
      stroke="var(--c-near-black)" stroke-width="1.2"/>

<!-- 断言（微软雅黑Bold） -->
<text x="140" y="456" font-family="var(--font-title)" font-size="30"
      font-weight="bold" fill="var(--c-near-black)">[assertion]</text>

<!-- 支撑说明1 -->
<text x="140" y="506" font-family="var(--font-body)" font-size="14"
      fill="var(--c-body)">[support_1]</text>

<!-- 支撑说明2 -->
<text x="140" y="530" font-family="var(--font-body)" font-size="14"
      fill="var(--c-body)">[support_2]</text>

<!-- 页脚 -->
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)"
      font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

## I-02 深色宣言页

```svg
<!-- 深色背景 -->
<rect width="1280" height="720" fill="var(--c-near-black)"/>

<!-- 页码（暗底亮色） -->
<text x="80" y="60" font-family="var(--font-body)" font-size="10"
      fill="var(--c-medium)" letter-spacing="3">[section_path]</text>

<!-- ═══ 观点区 Viewpoint Zone (大字宣言) ═══ -->
<!-- 位置：深色底，暗色背景上方 -->
<!-- I-02: 宣言即观点，此区域标注观点渲染位置 -->
<g id="viewpoint-zone">
  <text x="120" y="180" font-family="var(--font-title)" font-size="24"
        font-weight="bold" fill="var(--c-primary-lt)">[VIEWPOINT_TEXT]</text>
</g>

<!-- 主宣言（两行） -->
<text x="120" y="300" font-family="var(--font-title)" font-size="42"
      font-weight="bold" fill="var(--c-white)">[declaration_line_1]</text>
<text x="120" y="360" font-family="var(--font-title)" font-size="42"
      font-weight="bold" fill="var(--c-white)">[declaration_line_2]</text>

<!-- 副注 -->
<text x="120" y="440" font-family="var(--font-title)" font-size="26"
      fill="var(--c-primary-lt)">[sub_line_1]</text>
<text x="120" y="480" font-family="var(--font-title)" font-size="26"
      fill="var(--c-primary-lt)">[sub_line_2]</text>

<!-- 引用来源 -->
<text x="1200" y="640" text-anchor="end" font-family="var(--font-body)"
      font-size="14" fill="var(--c-medium)">—— [source]</text>
```

---

## I-03 反差双栏（现状vs目标）

```svg
<!-- 极简Chrome -->
<text x="40" y="28" font-family="var(--font-body)" font-size="10"
      fill="var(--c-light)" letter-spacing="2">[section_path]</text>

<!-- ═══ 观点区 Viewpoint Zone (大字宣言) ═══ -->
<!-- 位置：双栏上方，概括对比结论 -->
<!-- I-03: 反差对比的主旨断言 -->
<g id="viewpoint-zone">
  <text x="640" y="120" font-family="var(--font-title)" font-size="20"
        font-weight="bold" fill="var(--c-near-black)" text-anchor="middle">[VIEWPOINT_TEXT]</text>
</g>

<!-- 左栏：现状/警示 -->
<text x="100" y="200" font-family="var(--font-body)" font-size="12"
      fill="var(--c-danger)" letter-spacing="2">[left_label]</text>
<text x="100" y="310" font-family="var(--font-title)" font-size="80"
      font-weight="bold" fill="var(--c-danger)">[left_big]</text>
<text x="100" y="370" font-family="var(--font-body)" font-size="16"
      fill="var(--c-body)">[left_desc]</text>

<!-- 中间分隔+箭头 -->
<line x1="640" y1="160" x2="640" y2="580"
      stroke="var(--c-border)" stroke-width="0.5"/>
<polygon points="632,380 648,388 632,396" fill="var(--c-primary)"/>

<!-- 右栏：目标/愿景 -->
<text x="720" y="200" font-family="var(--font-body)" font-size="12"
      fill="var(--c-success)" letter-spacing="2">[right_label]</text>
<text x="720" y="310" font-family="var(--font-title)" font-size="80"
      font-weight="bold" fill="var(--c-success)">[right_big]</text>
<text x="720" y="370" font-family="var(--font-body)" font-size="16"
      fill="var(--c-body)">[right_desc]</text>

<!-- 页脚 -->
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)"
      font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

## I-04 数据冲击（大数字+支撑）

```svg
<!-- 极简Chrome -->
<text x="40" y="28" font-family="var(--font-body)" font-size="10"
      fill="var(--c-light)" letter-spacing="2">[section_path]</text>

<!-- ═══ 观点区 Viewpoint Zone (大字宣言) ═══ -->
<!-- 位置：Chrome下方，大数字上方 -->
<!-- I-04: 数据冲击的核心断言摘要 -->
<g id="viewpoint-zone">
  <text x="140" y="120" font-family="var(--font-title)" font-size="20"
        font-weight="bold" fill="var(--c-near-black)">[VIEWPOINT_TEXT]</text>
</g>

<!-- 左侧大数字 -->
<text x="140" y="380" font-family="var(--font-title)" font-size="170"
      font-weight="bold" fill="var(--c-primary)">[big_number]</text>
<line x1="140" y1="400" x2="440" y2="400"
      stroke="var(--c-near-black)" stroke-width="1.5"/>
<text x="140" y="440" font-family="var(--font-title)" font-size="28"
      font-weight="bold" fill="var(--c-near-black)">[assertion]</text>

<!-- 右侧竖分隔 -->
<line x1="780" y1="140" x2="780" y2="610"
      stroke="var(--c-border)" stroke-width="1"/>

<!-- 右侧3条支撑（每条间距100） -->
<text x="840" y="180" font-family="var(--font-body)" font-size="12"
      fill="var(--c-danger)" letter-spacing="2">[header]</text>
<line x1="840" y1="198" x2="980" y2="198"
      stroke="var(--c-danger)" stroke-width="1.8"/>

<text x="840" y="240" font-family="var(--font-body)" font-size="14"
      font-weight="bold" fill="var(--c-near-black)">[reason1_label]</text>
<text x="840" y="264" font-family="var(--font-body)" font-size="14"
      fill="var(--c-body)">[reason1_desc]</text>
<line x1="840" y1="290" x2="1200" y2="290"
      stroke="var(--c-border)" stroke-width="0.5"/>

<text x="840" y="330" font-family="var(--font-body)" font-size="14"
      font-weight="bold" fill="var(--c-near-black)">[reason2_label]</text>
<text x="840" y="354" font-family="var(--font-body)" font-size="14"
      fill="var(--c-body)">[reason2_desc]</text>
<line x1="840" y1="380" x2="1200" y2="380"
      stroke="var(--c-border)" stroke-width="0.5"/>

<text x="840" y="420" font-family="var(--font-body)" font-size="14"
      font-weight="bold" fill="var(--c-near-black)">[reason3_label]</text>
<text x="840" y="444" font-family="var(--font-body)" font-size="14"
      fill="var(--c-body)">[reason3_desc]</text>

<!-- 页脚 -->
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)"
      font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

*SVG Skeletons · I系 v2.1 · Sloth-DeckStudio-Den · 2026-06*
