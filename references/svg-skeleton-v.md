# SVG Skeletons · V系 · Evidence 证据

> 使用方式：复制对应骨架 → 替换所有 `[占位符]` → 不改坐标。
> CSS变量声明见 `svg-skeletons.md` 主文件。
>
> **观点区约定 (SlideWright v1.5)**：每个页面必须包含 `[VIEWPOINT_ZONE]`，用于渲染"所以呢"(So What) 观点。
> V系观点区为"洞察卡片"样式——位于图表上方或旁边，浅底 + Accent 色描边，承载数据洞察结论。

---

## V-01 单大图表

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

<!-- ═══ 观点区 Viewpoint Zone (洞察卡片) ═══ -->
<!-- 位置：Chrome标题下方，图表区上方 -->
<!-- 样式：浅底 + Accent色描边，承载数据洞察 -->
<g id="viewpoint-zone">
  <rect x="40" y="98" width="1200" height="28" rx="6"
        fill="#F0F4F8" stroke="var(--c-accent)" stroke-width="1"/>
  <text x="56" y="117" font-family="var(--font-body)" font-size="14"
        font-weight="600" fill="#1A1F24">[VIEWPOINT_TEXT]</text>
</g>

<!-- 图表区（图表渲染由渲染引擎完成） -->
<!-- [chart_placeholder] -->
<text x="640" y="400" text-anchor="middle" font-family="var(--font-body)" font-size="14" fill="var(--c-body)">[chart_note]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)" font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

## V-02 图表+洞察

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

<!-- ═══ 观点区 Viewpoint Zone (洞察卡片) ═══ -->
<!-- 位置：Chrome标题下方，图表与洞察区上方 -->
<!-- 样式：浅底 + Accent色描边，承载数据洞察 -->
<g id="viewpoint-zone">
  <rect x="40" y="98" width="1200" height="28" rx="6"
        fill="#F0F4F8" stroke="var(--c-accent)" stroke-width="1"/>
  <text x="56" y="117" font-family="var(--font-body)" font-size="14"
        font-weight="600" fill="#1A1F24">[VIEWPOINT_TEXT]</text>
</g>

<!-- 左侧图表 (60%) -->
<rect x="40" y="110" width="720" height="550" rx="4" fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
<!-- 图表渲染引擎占 -->

<!-- 右侧洞察 (40%) -->
<rect x="780" y="110" width="460" height="550" rx="4" fill="var(--c-surface)" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="800" y="160" font-family="var(--font-body)" font-size="12" fill="var(--c-body)">[insight_text]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)" font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

## V-03 双图对比

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

<!-- ═══ 观点区 Viewpoint Zone (洞察卡片) ═══ -->
<!-- 位置：Chrome标题下方，双图上方 -->
<!-- 样式：浅底 + Accent色描边，承载对比洞察 -->
<g id="viewpoint-zone">
  <rect x="40" y="98" width="1200" height="28" rx="6"
        fill="#F0F4F8" stroke="var(--c-accent)" stroke-width="1"/>
  <text x="56" y="117" font-family="var(--font-body)" font-size="14"
        font-weight="600" fill="#1A1F24">[VIEWPOINT_TEXT]</text>
</g>

<!-- 左侧图表A (50%) -->
<rect x="40" y="110" width="580" height="540" rx="4" fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
<!-- 图表A渲染引擎填充 -->

<!-- 右侧图表B (50%) -->
<rect x="660" y="110" width="580" height="540" rx="4" fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
<!-- 图表B渲染引擎填充 -->

<!-- 中间标注 -->
<text x="640" y="390" text-anchor="middle" font-family="var(--font-body)" font-size="14" fill="var(--c-primary)">[comparison_note]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)" font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

*SVG Skeletons · V系 v2.1 · Sloth-DeckStudio-Den · 2026-06*
