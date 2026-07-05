# SVG Skeletons · 版式骨架模板库

> 20种版式骨架。使用方式：复制对应骨架 → 替换所有 `[占位符]` → 不改坐标。
> CSS变量在 `<defs><style>` 中声明（SVG生成时填入）。
>
> **⚠️ 按需加载规则（C3）：** 本文件为**完整索引**，体积约40KB。**禁止直接加载本文件到context。**
> 请按系别加载拆分文件：
> `svg-skeleton-i.md`（I系·4种） · `svg-skeleton-s.md`（S系·6种） · `svg-skeleton-e.md`（E系·3种）
> `svg-skeleton-v.md`（V系·3种） · `svg-skeleton-t.md`（T系·2种） · `svg-skeleton-spc.md`（SPC系·2种）
> SlideWright Phase 1 只加载当前页面对应系别的拆分文件 + 本文件的CSS变量声明段。

---

## CSS 变量声明（每个SVG文件头部必须包含）

> **主题注入规则：** 以下变量值为默认主题（consulting-classic）的色板。
> 当用户选择其他主题时，SlideWright 须从 `brand-presets/{theme}.yaml` 的
> `tokens.color` 字段读取对应色值替换。变量名不变，只换色值。
> 字体变量同理：从主题 `tokens.font` 读取字体族替换。

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720">
<defs><style>
  :root {
    --c-primary:    #708FA3;
    --c-primary-dk: #465E6F;
    --c-primary-lt: #B8CDD8;
    --c-secondary:  #5A8A9E;
    --c-accent:     #C08B5C;
    --c-near-black: #1A1F24;
    --c-navy:       #0A2E5A;
    --c-dark-gray:  #333940;
    --c-body:       #3D444B;
    --c-medium:     #6B7280;
    --c-light:      #9CA3AF;
    --c-border:     #D1D5DB;
    --c-surface:    #F3F5F7;
    --c-white:      #FFFFFF;
    --c-success:     #5B8C6F;
    --c-warning:     #B89535;
    --c-danger:      #A85555;
    --c-info:        #5A8A9E;
    --font-title:   "Microsoft YaHei","PingFang SC",sans-serif;
    --font-body:    "Microsoft YaHei","PingFang SC",sans-serif;
    --font-mono:    "Consolas",monospace;
    /* ── 节奏 token ── */
    --r-content-padding: 40;
    --r-element-gap: 20;
    --r-line-height: 1.5;
    --r-card-padding: 16;
    /* ── 造型 token ── */
    --s-border-radius: 2;
    --s-accent-line-width: 3;
    --s-card-stroke-width: 0.5;
  }
</style></defs>
```

---

## I系 · Impact 震撼

### I-01 单数字超大屏

```svg
<!-- 极简Chrome · 无标准标题区 -->
<text x="40" y="28" font-family="var(--font-body)" font-size="10"
      fill="var(--c-light)" letter-spacing="2">[section_path]</text>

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

### I-02 深色宣言页

```svg
<!-- 深色背景 -->
<rect width="1280" height="720" fill="var(--c-near-black)"/>

<!-- 页码（暗底亮色） -->
<text x="80" y="60" font-family="var(--font-body)" font-size="10"
      fill="var(--c-medium)" letter-spacing="3">[section_path]</text>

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

### I-03 反差双栏（现状vs目标）

```svg
<!-- 极简Chrome -->
<text x="40" y="28" font-family="var(--font-body)" font-size="10"
      fill="var(--c-light)" letter-spacing="2">[section_path]</text>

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

### I-04 数据冲击（大数字+支撑）

```svg
<!-- 极简Chrome -->
<text x="40" y="28" font-family="var(--font-body)" font-size="10"
      fill="var(--c-light)" letter-spacing="2">[section_path]</text>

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

## S系 · Structure 结构

### S-01 三栏并列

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

### S-02 2×2矩阵

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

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

### S-03 时间轴

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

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

### S-04 HERO-3（顶部结论+底部3支撑）

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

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

### S-05 VS对照

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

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

### S-06 KPI看板（6格）

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

<!-- KPI卡片网格 2行×3列 -->
<!-- 行1 y=120, 行2 y=400 -->
<!-- 列1 x=40, 列2 x=440, 列3 x=840 -->

<!-- 卡片 (1,1) KK -->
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

## E系 · Explain 说明

### E-01 左图右文（55:45）

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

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

### E-02 流程示意图

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

<!-- 流程图骨架 -->
<!-- 步骤1 -->
<rect x="80" y="150" width="180" height="80" rx="4" fill="var(--c-primary)"/>
<text x="170" y="195" text-anchor="middle" font-family="var(--font-body)" font-size="14" fill="var(--c-white)">[step_1]</text>

<!-- 箭头 -->
<polygon points="150,195 170,185 170,205" fill="var(--c-white)"/>
<!-- 步骤2 -->
<rect x="300" y="150" width="180" height="80" rx="4" fill="var(--c-secondary)"/>
<text x="390" y="195" text-anchor="middle" font-family="var(--font-body)" font-size="14" fill="var(--c-white)">[step_2]</text>

<!-- 箭头 -->
<polygon points="370,195 390,185 390,205" fill="var(--c-white)"/>
<!-- 步骤3 -->
<rect x="520" y="150" width="180" height="80" rx="4" fill="var(--c-accent)"/>
<text x="610" y="195" text-anchor="middle" font-family="var(--font-body)" font-size="14" fill="var(--c-white)">[step_3]</text>

<!-- 箭头 -->
<polygon points="590,195 610,185 610,205" fill="var(--c-white)"/>
<!-- 步骤4 -->
<rect x="740" y="150" width="180" height="80" rx="4" fill="var(--c-success)"/>
<text x="830" y="195" text-anchor="middle" font-family="var(--font-body)" font-size="14" fill="var(--c-white)">[step_4]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)" font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

### E-03 层次架构图

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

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

## V系 · Evidence 证据

### V-01 单大图表

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

<!-- 图表区（图表渲染由渲染引擎完成， -->
<!-- V-01骨架预留在此，图表渲染脚本会在此 -->
<!-- [chart_placeholder] -->
<text x="640" y="400" text-anchor="middle" font-family="var(--font-body)" font-size="14" fill="var(--c-body)">[chart_note]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)" font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

### V-02 图表+洞察

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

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

### V-03 双图对比

```svg
<!-- 标准Chrome -->
<rect x="0" y="0" width="1280" height="3" fill="var(--c-primary)"/>
<text x="40" y="22" font-family="var(--font-body)" font-size="10" fill="var(--c-light)" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="var(--c-border)" stroke-width="0.5"/>
<rect x="40" y="36" width="3" height="52" rx="1" fill="var(--c-primary)"/>
<text x="52" y="70" font-family="var(--font-title)" font-size="24" font-weight="bold" fill="var(--c-near-black)">[action_title]</text>
<line x1="40" y1="94" x2="1240" y2="94" stroke="var(--c-border)" stroke-width="0.5"/>

<!-- 左侧图表A (50%) -->
<rect x="40" y="110" width="580" height="540" rx="4" fill="var(--c-white)" stroke="var(--c-border)" stroke-width="0.5"/>
<!-- 图表A渲染引擎填 -->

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

## T系 · Transition 过渡

### T-01 章节承接页

```svg
<!-- 极简Chrome · 深色底 -->
<rect width="1280" height="720" fill="var(--c-near-black)"/>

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

### T-02 白底宣言

```svg
<!-- 极简Chrome -->
<text x="40" y="28" font-family="var(--font-body)" font-size="10"
      fill="var(--c-light)" letter-spacing="2">[section_path]</text>

<!-- 大字宣言（白底大字，居中） -->
<text x="640" y="360" text-anchor="middle" font-family="var(--font-title)"
      font-size="44" font-weight="bold" fill="var(--c-near-black)">[declaration]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692" stroke="var(--c-border)" stroke-width="0.5"/>
<text x="1240" y="710" text-anchor="end" font-family="var(--font-body)" font-size="9" fill="var(--c-light)">[page_index]</text>
```

---

## SPC系 · Special 特殊页（封面/封底）

> SPC-01/02 为封面/封底特殊页，品牌素材仅在此出现。
> 完整骨架见 `references/svg-skeleton-spc.md`。
> 下方为缩略索引，渲染时以分类文件为准。

### SPC-01 封面页（缩略）

```
品牌深蓝底 + Logo左上角(60×60 x=60,y=30) + 品牌名(16px x=132,y=67) + 标题(54px x=640,y=350 居中) + 装饰线(y=390) + 副标题(28px x=640,y=440 居中) + 报告人·日期(14px x=640,y=650 居中)
```

### SPC-02 封底页（缩略）

```
固定层：Brand-Navy 深色底 + 3个QR码(140×140 x=340/570/800,y=300) + slogan「慢一点，深一度」(20px x=640,y=520 居中)
```

---

*SVG Skeletons v1.5 · Sloth-DeckStudio-Den · 2026-06*
