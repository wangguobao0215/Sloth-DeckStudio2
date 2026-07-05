# SVG Skeletons · E系 · Explain 说明

> 使用方式：复制对应骨架 → 替换所有 `[占位符]` → 不改坐标。
> CSS变量声明见 `svg-skeletons.md` 主文件。
>
> **观点区约定 (SlideWright v1.5)**：每个页面必须包含 `[VIEWPOINT_ZONE]`，用于渲染"所以呢"(So What) 观点。
> E系观点区为"标准横条"样式——Chrome 下方、横跨全宽，Primary 色左侧竖线 + 浅底色块。高度 24px。

---

## E-01 左图右文（55:45）

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

<!-- ═══ 观点区 Viewpoint Zone ═══ -->
<!-- 位置：Chrome标题下方，横跨全宽 -->
<!-- 样式：Primary色左侧竖线(3px) + 浅底色块(#EDF2F7) -->
<g id="viewpoint-zone">
  <rect x="40" y="96" width="1200" height="24" rx="2"
        fill="#EDF2F7"/>
  <rect x="40" y="96" width="3" height="24"
        fill="var(--c-primary)"/>
  <text x="52" y="113" font-family="var(--font-body)" font-size="14"
        font-weight="bold" fill="#1A1F24">[VIEWPOINT_TEXT]</text>
</g>

<!-- 左侧图文区 (55%) -->
<rect x="40" y="110" width="650" height="550" rx="4" fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
<!-- 图片/图表占 -->
<text x="80" y="160" font-family="var(--font-body)" font-size="12" fill="var(--c-body)">[image_caption]</text>

<!-- 右侧文字区 (45%) -->
<rect x="710" y="110" width="530" height="550" rx="4" fill="var(--c-surface)" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="730" y="160" font-family="var(--font-body)" font-size="12" fill="var(--c-body)">[text_content]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)" font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

## E-02 流程示意图

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

<!-- ═══ 观点区 Viewpoint Zone ═══ -->
<!-- 位置：Chrome标题下方，横跨全宽 -->
<!-- 样式：Primary色左侧竖线(3px) + 浅底色块(#EDF2F7) -->
<g id="viewpoint-zone">
  <rect x="40" y="96" width="1200" height="24" rx="2"
        fill="#EDF2F7"/>
  <rect x="40" y="96" width="3" height="24"
        fill="var(--c-primary)"/>
  <text x="52" y="113" font-family="var(--font-body)" font-size="14"
        font-weight="bold" fill="#1A1F24">[VIEWPOINT_TEXT]</text>
</g>

<!-- 流程图骨架 -->
<!-- 步骤1 -->
<rect x="80" y="150" width="180" height="80" rx="4" fill="var(--c-primary)"/>
<text x="170" y="195" text-anchor="middle" font-family="var(--font-body)" font-size="14" fill="var(--c-white)">[step_1]</text>

<!-- 箭头 -->
<polygon points="270,195 290,185 290,205" fill="var(--c-white)"/>
<!-- 步骤2 -->
<rect x="300" y="150" width="180" height="80" rx="4" fill="var(--c-secondary)"/>
<text x="390" y="195" text-anchor="middle" font-family="var(--font-body)" font-size="14" fill="var(--c-white)">[step_2]</text>

<!-- 箭头 -->
<polygon points="490,195 510,185 510,205" fill="var(--c-white)"/>
<!-- 步骤3 -->
<rect x="520" y="150" width="180" height="80" rx="4" fill="var(--c-accent)"/>
<text x="610" y="195" text-anchor="middle" font-family="var(--font-body)" font-size="14" fill="var(--c-white)">[step_3]</text>

<!-- 箭头 -->
<polygon points="710,195 730,185 730,205" fill="var(--c-white)"/>
<!-- 步骤4 -->
<rect x="740" y="150" width="180" height="80" rx="4" fill="var(--c-success)"/>
<text x="830" y="195" text-anchor="middle" font-family="var(--font-body)" font-size="14" fill="var(--c-white)">[step_4]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)" font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

## E-03 层次架构图

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

<!-- ═══ 观点区 Viewpoint Zone ═══ -->
<!-- 位置：Chrome标题下方，横跨全宽 -->
<!-- 样式：Primary色左侧竖线(3px) + 浅底色块(#EDF2F7) -->
<g id="viewpoint-zone">
  <rect x="40" y="96" width="1200" height="24" rx="2"
        fill="#EDF2F7"/>
  <rect x="40" y="96" width="3" height="24"
        fill="var(--c-primary)"/>
  <text x="52" y="113" font-family="var(--font-body)" font-size="14"
        font-weight="bold" fill="#1A1F24">[VIEWPOINT_TEXT]</text>
</g>

<!-- 三层图骨架 -->
<!-- 顶层L1 -->
<rect x="340" y="150" width="600" height="60" rx="4" fill="var(--c-primary)"/>
<text x="640" y="188" text-anchor="middle" font-family="var(--font-body)" font-size="16" font-weight="bold" fill="var(--c-white)">[layer_1]</text>

<!-- 底层L2 -->
<rect x="140" y="250" width="360" height="60" rx="4" fill="var(--c-secondary)"/>
<text x="320" y="288" text-anchor="middle" font-family="var(--font-body)" font-size="14" fill="var(--c-white)">[layer_2a]</text>
<rect x="580" y="250" width="360" height="60" rx="4" fill="var(--c-secondary)"/>
<text x="760" y="288" text-anchor="middle" font-family="var(--font-body)" font-size="14" fill="var(--c-white)">[layer_2b]</text>

<!-- 连接标注 -->
<text x="440" y="300" font-family="var(--font-body)" font-size="12" fill="var(--c-medium)">[connection_label]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)" font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

*SVG Skeletons · E系 v2.1 · Sloth-DeckStudio-Den · 2026-06*
