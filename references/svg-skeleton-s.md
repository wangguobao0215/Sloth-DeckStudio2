# SVG Skeletons · S系 · Structure 结构

> 使用方式：复制对应骨架 → 替换所有 `[占位符]` → 不改坐标。
> CSS变量声明见 `svg-skeletons.md` 主文件。
>
> **观点区约定 (SlideWright v1.5)**：每个页面必须包含 `[VIEWPOINT_ZONE]`，用于渲染"所以呢"(So What) 观点。
> S系观点区为"标准横条"样式——Chrome 下方、横跨全宽，Primary 色左侧竖线 + 浅底色块。高度 24px。

---

## S-01 三栏并列

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10"
      fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<!-- Action Title -->
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24"
      font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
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

<!-- 栏1 -->
<rect x="40" y="120" width="370" height="540" rx="4"
      fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="56" y="136" width="3" height="14" rx="1" fill="var(--c-primary)"/>
<text x="66" y="148" font-family="var(--font-body)" font-size="14"
      font-weight="bold" fill="var(--c-primary)">[col1_title]</text>
<text x="56" y="184" font-family="var(--font-body)" font-size="14"
      fill="var(--c-body)">[col1_bullet_1]</text>
<text x="56" y="208" font-family="var(--font-body)" font-size="14"
      fill="var(--c-body)">[col1_bullet_2]</text>
<text x="56" y="232" font-family="var(--font-body)" font-size="14"
      fill="var(--c-body)">[col1_bullet_3]</text>

<!-- 栏2 -->
<rect x="440" y="120" width="370" height="540" rx="4"
      fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="456" y="136" width="3" height="14" rx="1" fill="var(--c-primary)"/>
<text x="466" y="148" font-family="var(--font-body)" font-size="14"
      font-weight="bold" fill="var(--c-primary)">[col2_title]</text>
<text x="456" y="184" font-family="var(--font-body)" font-size="14"
      fill="var(--c-body)">[col2_bullet_1]</text>
<text x="456" y="208" font-family="var(--font-body)" font-size="14"
      fill="var(--c-body)">[col2_bullet_2]</text>
<text x="456" y="232" font-family="var(--font-body)" font-size="14"
      fill="var(--c-body)">[col2_bullet_3]</text>

<!-- 栏3 -->
<rect x="840" y="120" width="400" height="540" rx="4"
      fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="856" y="136" width="3" height="14" rx="1" fill="var(--c-primary)"/>
<text x="866" y="148" font-family="var(--font-body)" font-size="14"
      font-weight="bold" fill="var(--c-primary)">[col3_title]</text>
<text x="856" y="184" font-family="var(--font-body)" font-size="14"
      fill="var(--c-body)">[col3_bullet_1]</text>
<text x="856" y="208" font-family="var(--font-body)" font-size="14"
      fill="var(--c-body)">[col3_bullet_2]</text>
<text x="856" y="232" font-family="var(--font-body)" font-size="14"
      fill="var(--c-body)">[col3_bullet_3]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)" font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

## S-02 2×2矩阵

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

<!-- 矩阵十字线 -->
<line x1="640" y1="120" x2="640" y2="670" stroke="var(--c-border)" stroke-width="0.5"/>
<line x1="60" y1="390" x2="1220" y2="390" stroke="var(--c-border)" stroke-width="0.5"/>

<!-- 左上象限 -->
<text x="80" y="155" font-family="var(--font-body)" font-size="12" font-weight="bold" fill="var(--c-primary)">[q1_label]</text>
<text x="80" y="190" font-family="var(--font-body)" font-size="14" fill="var(--c-body)">[q1_content]</text>

<!-- 右上象限 -->
<text x="660" y="155" font-family="var(--font-body)" font-size="12" font-weight="bold" fill="var(--c-primary)">[q2_label]</text>
<text x="660" y="190" font-family="var(--font-body)" font-size="14" fill="var(--c-body)">[q2_content]</text>

<!-- 左下象限 -->
<text x="80" y="425" font-family="var(--font-body)" font-size="12" font-weight="bold" fill="var(--c-primary)">[q3_label]</text>
<text x="80" y="460" font-family="var(--font-body)" font-size="14" fill="var(--c-body)">[q3_content]</text>

<!-- 右下象限 -->
<text x="660" y="425" font-family="var(--font-body)" font-size="12" font-weight="bold" fill="var(--c-primary)">[q4_label]</text>
<text x="660" y="460" font-family="var(--font-body)" font-size="14" fill="var(--c-body)">[q4_content]</text>

<!-- 轴标签 -->
<text x="640" y="112" text-anchor="middle" font-family="var(--font-body)" font-size="12" fill="var(--c-medium)">[vertical_axis_label]</text>
<text x="50" y="395" font-family="var(--font-body)" font-size="12" fill="var(--c-medium)">[horizontal_axis_label]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)" font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

## S-03 时间轴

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

<!-- 时间轴主线 -->
<line x1="100" y1="380" x2="1180" y2="380" stroke="var(--c-primary)" stroke-width="2"/>

<!-- 节点1 -->
<circle cx="200" cy="380" r="8" fill="var(--c-primary)"/>
<text x="200" y="350" text-anchor="middle" font-family="var(--font-mono)" font-size="14" font-weight="bold" fill="var(--c-primary)">[year_1]</text>
<text x="200" y="420" text-anchor="middle" font-family="var(--font-body)" font-size="12" font-weight="bold" fill="var(--c-near-black)">[label_1]</text>
<text x="200" y="440" text-anchor="middle" font-family="var(--font-body)" font-size="12" fill="var(--c-body)">[desc_1]</text>

<!-- 节点2 -->
<circle cx="450" cy="380" r="8" fill="var(--c-primary)"/>
<text x="450" y="350" text-anchor="middle" font-family="var(--font-mono)" font-size="14" font-weight="bold" fill="var(--c-primary)">[year_2]</text>
<text x="450" y="420" text-anchor="middle" font-family="var(--font-body)" font-size="12" font-weight="bold" fill="var(--c-near-black)">[label_2]</text>
<text x="450" y="440" text-anchor="middle" font-family="var(--font-body)" font-size="12" fill="var(--c-body)">[desc_2]</text>

<!-- 节点3 -->
<circle cx="700" cy="380" r="8" fill="var(--c-primary)"/>
<text x="700" y="350" text-anchor="middle" font-family="var(--font-mono)" font-size="14" font-weight="bold" fill="var(--c-primary)">[year_3]</text>
<text x="700" y="420" text-anchor="middle" font-family="var(--font-body)" font-size="12" font-weight="bold" fill="var(--c-near-black)">[label_3]</text>
<text x="700" y="440" text-anchor="middle" font-family="var(--font-body)" font-size="12" fill="var(--c-body)">[desc_3]</text>

<!-- 节点4 -->
<circle cx="950" cy="380" r="8" fill="var(--c-primary)"/>
<text x="950" y="350" text-anchor="middle" font-family="var(--font-mono)" font-size="14" font-weight="bold" fill="var(--c-primary)">[year_4]</text>
<text x="950" y="420" text-anchor="middle" font-family="var(--font-body)" font-size="12" font-weight="bold" fill="var(--c-near-black)">[label_4]</text>
<text x="950" y="440" text-anchor="middle" font-family="var(--font-body)" font-size="12" fill="var(--c-body)">[desc_4]</text>

<!-- 节点5（可选） -->
<circle cx="1150" cy="380" r="8" fill="var(--c-accent)"/>
<text x="1150" y="350" text-anchor="middle" font-family="var(--font-mono)" font-size="14" font-weight="bold" fill="var(--c-accent)">[year_5]</text>
<text x="1150" y="420" text-anchor="middle" font-family="var(--font-body)" font-size="12" font-weight="bold" fill="var(--c-near-black)">[label_5]</text>
<text x="1150" y="440" text-anchor="middle" font-family="var(--font-body)" font-size="12" fill="var(--c-body)">[desc_5]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)" font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

## S-04 HERO-3（顶部结论+底部3支撑）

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

<!-- 顶部结论区 -->
<rect x="40" y="110" width="1200" height="220" rx="4" fill="#EDF2F6" stroke="var(--c-primary)" stroke-width="0.5"/>
<rect x="56" y="126" width="3" height="14" rx="1" fill="var(--c-primary)"/>
<text x="66" y="138" font-family="var(--font-body)" font-size="14" font-weight="bold" fill="var(--c-primary)">核心结论</text>
<text x="66" y="180" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[hero_conclusion]</text>
<text x="66" y="220" font-family="var(--font-body)" font-size="14" fill="var(--c-body)">[hero_support]</text>

<!-- 分隔线 -->
<line x1="40" y1="350" x2="1240" y2="350" stroke="var(--c-border)" stroke-width="0.5"/>

<!-- 底部3栏支撑 -->
<!-- 栏1 -->
<rect x="40" y="370" width="380" height="300" rx="4" fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="56" y="386" width="3" height="14" rx="1" fill="var(--c-primary)"/>
<text x="66" y="398" font-family="var(--font-body)" font-size="14" font-weight="bold" fill="var(--c-primary)">[s1_title]</text>
<text x="66" y="432" font-family="var(--font-body)" font-size="12" fill="var(--c-body)">[s1_line_1]</text>
<text x="66" y="452" font-family="var(--font-body)" font-size="12" fill="var(--c-body)">[s1_line_2]</text>

<!-- 栏2 -->
<rect x="440" y="370" width="380" height="300" rx="4" fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="456" y="386" width="3" height="14" rx="1" fill="var(--c-primary)"/>
<text x="466" y="398" font-family="var(--font-body)" font-size="14" font-weight="bold" fill="var(--c-primary)">[s2_title]</text>
<text x="466" y="432" font-family="var(--font-body)" font-size="12" fill="var(--c-body)">[s2_line_1]</text>
<text x="466" y="452" font-family="var(--font-body)" font-size="12" fill="var(--c-body)">[s2_line_2]</text>

<!-- 栏3 -->
<rect x="840" y="370" width="400" height="300" rx="4" fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="856" y="386" width="3" height="14" rx="1" fill="var(--c-primary)"/>
<text x="866" y="398" font-family="var(--font-body)" font-size="14" font-weight="bold" fill="var(--c-primary)">[s3_title]</text>
<text x="866" y="432" font-family="var(--font-body)" font-size="12" fill="var(--c-body)">[s3_line_1]</text>
<text x="866" y="452" font-family="var(--font-body)" font-size="12" fill="var(--c-body)">[s3_line_2]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)" font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

## S-05 VS对照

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

<!-- 左栏（方案A） -->
<rect x="40" y="120" width="570" height="550" rx="4" fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="120" width="570" height="40" rx="4" fill="var(--c-primary)"/>
<text x="60" y="146" font-family="var(--font-body)" font-size="14" font-weight="bold" fill="var(--c-white)">[left_title]</text>
<!-- 左侧Bullets -->
<rect x="56" y="180" width="3" height="14" rx="1" fill="var(--c-primary)"/>
<text x="66" y="192" font-family="var(--font-body)" font-size="14" fill="var(--c-body)">[left_item_1]</text>
<rect x="56" y="212" width="3" height="14" rx="1" fill="var(--c-primary)"/>
<text x="66" y="224" font-family="var(--font-body)" font-size="14" fill="var(--c-body)">[left_item_2]</text>
<rect x="56" y="244" width="3" height="14" rx="1" fill="var(--c-primary)"/>
<text x="66" y="256" font-family="var(--font-body)" font-size="14" fill="var(--c-body)">[left_item_3]</text>
<rect x="56" y="276" width="3" height="14" rx="1" fill="var(--c-primary)"/>
<text x="66" y="288" font-family="var(--font-body)" font-size="14" fill="var(--c-body)">[left_item_4]</text>

<!-- 中间VS标记 -->
<text x="640" y="380" text-anchor="middle" font-family="var(--font-title)" font-size="28" font-weight="bold" fill="var(--c-medium)">VS</text>

<!-- 右栏（方案B） -->
<rect x="670" y="120" width="570" height="550" rx="4" fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="670" y="120" width="570" height="40" rx="4" fill="var(--c-accent)"/>
<text x="690" y="146" font-family="var(--font-body)" font-size="14" font-weight="bold" fill="var(--c-white)">[right_title]</text>
<!-- 右侧Bullets -->
<rect x="686" y="180" width="3" height="14" rx="1" fill="var(--c-accent)"/>
<text x="696" y="192" font-family="var(--font-body)" font-size="14" fill="var(--c-body)">[right_item_1]</text>
<rect x="686" y="212" width="3" height="14" rx="1" fill="var(--c-accent)"/>
<text x="696" y="224" font-family="var(--font-body)" font-size="14" fill="var(--c-body)">[right_item_2]</text>
<rect x="686" y="244" width="3" height="14" rx="1" fill="var(--c-accent)"/>
<text x="696" y="256" font-family="var(--font-body)" font-size="14" fill="var(--c-body)">[right_item_3]</text>
<rect x="686" y="276" width="3" height="14" rx="1" fill="var(--c-accent)"/>
<text x="696" y="288" font-family="var(--font-body)" font-size="14" fill="var(--c-body)">[right_item_4]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)" font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

## S-06 KPI看板（6格）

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

<!-- KPI卡片网格 2行×3列 -->
<!-- 行1 y=120, 行2 y=400 -->
<!-- 列1 x=40, 列2 x=440, 列3 x=840 -->

<!-- 卡片 (1,1) -->
<rect x="40" y="120" width="360" height="250" rx="4" fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="60" y="148" font-family="var(--font-body)" font-size="12" font-weight="bold" fill="var(--c-primary)">[kpi_1_label]</text>
<text x="60" y="184" font-family="var(--font-mono)" font-size="28" font-weight="bold" fill="var(--c-near-black)">[kpi_1_value]</text>
<text x="60" y="210" font-family="var(--font-body)" font-size="10" fill="var(--c-medium)">[kpi_1_desc]</text>

<!-- 卡片 (1,2) -->
<rect x="440" y="120" width="360" height="250" rx="4" fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="460" y="148" font-family="var(--font-body)" font-size="12" font-weight="bold" fill="var(--c-primary)">[kpi_2_label]</text>
<text x="460" y="184" font-family="var(--font-mono)" font-size="28" font-weight="bold" fill="var(--c-near-black)">[kpi_2_value]</text>
<text x="460" y="210" font-family="var(--font-body)" font-size="10" fill="var(--c-medium)">[kpi_2_desc]</text>

<!-- 卡片 (1,3) -->
<rect x="840" y="120" width="360" height="250" rx="4" fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="860" y="148" font-family="var(--font-body)" font-size="12" font-weight="bold" fill="var(--c-primary)">[kpi_3_label]</text>
<text x="860" y="184" font-family="var(--font-mono)" font-size="28" font-weight="bold" fill="var(--c-near-black)">[kpi_3_value]</text>
<text x="860" y="210" font-family="var(--font-body)" font-size="10" fill="var(--c-medium)">[kpi_3_desc]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)" font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

*SVG Skeletons · S系 v2.1 · Sloth-DeckStudio-Den · 2026-06*
