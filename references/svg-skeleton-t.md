# SVG Skeletons · T系 · Transition 过渡

> 使用方式：复制对应骨架 → 替换所有 `[占位符]` → 不改坐标。
> CSS变量声明见 `svg-skeletons.md` 主文件。
>
> **观点区约定 (SlideWright v1.5)**：每个页面必须包含 `[VIEWPOINT_ZONE]`，用于渲染"所以呢"(So What) 观点。
> T系观点区为"过渡标注"样式——底部居中或页面居中，简洁一行文字，承上启下。

---

## T-01 章节承接页

```svg
<!-- 极简Chrome · 深色底 -->
<rect width="1280" height="720" fill="var(--c-near-black)"/>

<!-- ═══ 观点区 Viewpoint Zone (过渡标注) ═══ -->
<!-- 位置：页面下方居中，章节承接过渡 -->
<g id="viewpoint-zone">
  <text x="640" y="550" font-family="var(--font-body)" font-size="18"
        fill="#9CA3AF" text-anchor="middle">[VIEWPOINT_TEXT]</text>
</g>

<!-- 章节编号 -->
<text x="80" y="200" font-family="var(--font-title)" font-size="48"
      font-weight="bold" fill="var(--c-white)">[chapter_number]</text>

<!-- 章节标题 -->
<text x="80" y="270" font-family="var(--font-title)" font-size="32"
      font-weight="bold" fill="var(--c-primary-lt)">[chapter_title]</text>

<!-- 章节摘要 -->
<text x="80" y="320" font-family="var(--font-body)" font-size="16"
      fill="var(--c-light)">[chapter_summary]</text>

<!-- 页脚 -->
<text x="80" y="690" font-family="var(--font-body)" font-size="10"
      fill="var(--c-medium)">[section_note]</text>
```

---

## T-02 白底宣言

```svg
<!-- 极简Chrome -->
<text x="40" y="28" font-family="var(--font-body)" font-size="10"
      fill="var(--c-light)" letter-spacing="2">[section_path]</text>

<!-- ═══ 观点区 Viewpoint Zone (过渡标注) ═══ -->
<!-- 位置：宣言下方，过渡承接 -->
<g id="viewpoint-zone">
  <text x="640" y="440" font-family="var(--font-body)" font-size="18"
        fill="#9CA3AF" text-anchor="middle">[VIEWPOINT_TEXT]</text>
</g>

<!-- 大字宣言（白底大字，居中） -->
<text x="640" y="360" text-anchor="middle" font-family="var(--font-title)"
      font-size="44" font-weight="bold" fill="var(--c-near-black)">[declaration]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)" font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

*SVG Skeletons · T系 v1.0 · Sloth-DeckStudio-Den · 2026-06*
