<!--
  layout-impl-t.md · T系 (Transition) 版式实现
  依赖: design-system-core.md, layout-impl-common.md, svg-skeleton-t.md
  版式: T-01 章节分隔, T-02 过渡页
  加载时机: 当前页版式 ID 以 "T-" 开头时加载
-->
# T系版式实现参考 · Transition 过渡

> 适用场景：章节切换、核心宣言、转折强调
> Chrome类型：极简Chrome（仅保留section路径，无品牌蓝线、无Action Title区）
> 信息密度：20-35%（大量留白，视觉冲击）

---

## T-01 章节承接页

> **跨主题说明：** T-01 背景色使用 --c-navy（Brand-Navy），色值由当前主题决定。

### 坐标规范

**全画布深色底：**
```svg
<rect width="1280" height="720" fill="#1A1F24"/>
```

**章节元素排布：**
```svg
<!-- 极简Chrome：仅section路径 -->
<text x="80" y="60" font-family="var(--font-body)"
      font-size="10" fill="#6B7280" letter-spacing="3">[section_path]</text>

<!-- 章节编号（超大微软雅黑） -->
<text x="80" y="200" font-family="var(--font-title)"
      font-size="48" font-weight="bold" fill="#FFFFFF">[chapter_number]</text>

<!-- 章节标题（大微软雅黑，品牌浅蓝） -->
<text x="80" y="270" font-family="var(--font-title)"
      font-size="32" font-weight="bold" fill="#B8CDD8">[chapter_title]</text>

<!-- 章节摘要（黑体，浅灰） -->
<text x="80" y="320" font-family="var(--font-body)"
      font-size="16" fill="#9CA3AF">[chapter_summary]</text>

<!-- 页脚注释 -->
<text x="80" y="690" font-family="var(--font-body)"
      font-size="10" fill="#6B7280">[section_note]</text>
```

### 信息密度

- **目标密度**：20-35%
- **元素数量**：3-4个文本元素（编号+标题+摘要+注释）
- **留白策略**：深色背景占65-80%，内容集中在左侧1/3区域
- **视觉重心**：左对齐，垂直居中偏上（y=200~320）

### 渲染要点

1. **深色背景**：使用Near-Black（#1A1F24），非纯黑#000000
2. **章节编号**：48px微软雅黑Bold，白色（#FFFFFF），形成强烈视觉冲击
3. **章节标题**：32px微软雅黑Bold，品牌浅蓝（#B8CDD8），与编号形成层级
4. **章节摘要**：16px黑体，浅灰（#9CA3AF），单行最大字数=25字
5. **左对齐**：所有元素x=80，形成统一的左边界
6. **垂直间距**：编号→标题=70px，标题→摘要=50px

### 文字换行处理

**章节标题换行（如超过15字）：**
```svg
<text x="80" y="260" font-family="var(--font-title)"
      font-size="30" font-weight="bold" fill="#B8CDD8">[title_line_1]</text>
<text x="80" y="296" font-family="var(--font-title)"
      font-size="30" font-weight="bold" fill="#B8CDD8">[title_line_2]</text>
```

**章节摘要换行（如超过25字）：**
```svg
<text x="80" y="320" font-family="var(--font-body)"
      font-size="16" fill="#9CA3AF">[summary_line_1]</text>
<text x="80" y="344" font-family="var(--font-body)"
      font-size="16" fill="#9CA3AF">[summary_line_2]</text>
```

### 常见错误

- 使用纯黑#000000作为背景色（应使用#1A1F24）
- 章节编号字号过小（<40px），失去视觉冲击力
- 章节标题颜色使用白色（应使用#B8CDD8，与编号区分层级）
- 元素x坐标不一致（应统一为x=80）
- 摘要文字过长导致换行混乱（单行≤25字）
- 添加装饰性元素（渐变、图标、分割线），违反极简原则

---

## T-02 白底宣言

### 坐标规范

**白底+居中大字宣言：**
```svg
<!-- 极简Chrome：section路径 -->
<text x="40" y="28" font-family="var(--font-body)"
      font-size="10" fill="#9CA3AF" letter-spacing="2">[section_path]</text>

<!-- 大字宣言（画布正中央，微软雅黑Bold） -->
<text x="640" y="360" text-anchor="middle"
      font-family="var(--font-title)" font-size="44"
      font-weight="bold" fill="#1A1F24">[declaration]</text>

<!-- 页脚 -->
<line x1="40" y1="692" x2="1240" y2="692"
      stroke="#D1D5DB" stroke-width="0.5"/>
<text x="40" y="710" font-family="var(--font-body)"

<text x="1240" y="710" text-anchor="end"
      font-family="var(--font-body)" font-size="9"
      fill="#9CA3AF">[page_index]</text>
```

### 信息密度

- **目标密度**：20-35%
- **元素数量**：1个核心宣言文本（+可选来源标注）
- **留白策略**：白色背景占65-80%，宣言居中
- **视觉重心**：画布正中央（x=640, y=360）

### 渲染要点

1. **宣言字号**：44px微软雅黑Bold，形成强烈视觉焦点
2. **宣言颜色**：Near-Black（#1A1F24），与白底形成高对比
3. **居中对齐**：text-anchor="middle"，x=640（画布水平中心）
4. **垂直居中**：y=360（画布垂直中心）
5. **单行字数**：≤18字（1280px画布，44px字号，留边距）
6. **换行处理**：如超过18字，分为两行，y坐标分别为340和396

### 宣言换行处理

**单行宣言（≤18字）：**
```svg
<text x="640" y="360" text-anchor="middle"
      font-family="var(--font-title)" font-size="44"
      font-weight="bold" fill="#1A1F24">[declaration]</text>
```

**双行宣言（19-36字）：**
```svg
<text x="640" y="340" text-anchor="middle"
      font-family="var(--font-title)" font-size="42"
      font-weight="bold" fill="#1A1F24">[declaration_line_1]</text>
<text x="640" y="396" text-anchor="middle"
      font-family="var(--font-title)" font-size="42"
      font-weight="bold" fill="#1A1F24">[declaration_line_2]</text>
```

**三行宣言（极少使用，37-54字）：**
```svg
<text x="640" y="310" text-anchor="middle"
      font-family="var(--font-title)" font-size="38"
      font-weight="bold" fill="#1A1F24">[line_1]</text>
<text x="640" y="360" text-anchor="middle"
      font-family="var(--font-title)" font-size="38"
      font-weight="bold" fill="#1A1F24">[line_2]</text>
<text x="640" y="410" text-anchor="middle"
      font-family="var(--font-title)" font-size="38"
      font-weight="bold" fill="#1A1F24">[line_3]</text>
```

### 可选副标题

**宣言下方添加副标题（可选）：**
```svg
<!-- 主宣言 -->
<text x="640" y="340" text-anchor="middle"
      font-family="var(--font-title)" font-size="44"
      font-weight="bold" fill="#1A1F24">[declaration]</text>

<!-- 副标题（品牌浅蓝，20px） -->
<text x="640" y="400" text-anchor="middle"
      font-family="var(--font-body)" font-size="20"
      fill="var(--c-primary)"><!-- fallback: #708FA3 -->[subtitle]</text>
```

### 常见错误

- 宣言字号过小（<36px），失去视觉冲击力
- 宣言未居中（x必须=640，text-anchor必须="middle"）
- 宣言颜色使用Primary（var(--c-primary)）而非Near-Black（#1A1F24）
- 换行后行间距过小（<50px）或过大（>70px）
- 添加装饰性元素（边框、图标、渐变），违反极简原则
- 单行文字超过18字，导致两侧溢出

---

## T系与其他系的区别

| 特征 | T系（过渡） | I系（震撼） | S/E/V系（内容） |
|------|-----------|-----------|---------------|
| Chrome类型 | 极简 | 极简 | 标准 |
| 信息密度 | 20-35% | 20-55% | 50-85% |
| 核心目的 | 章节切换/转折 | 数据冲击 | 信息传达 |
| 背景色 | 深色(T-01)/白色(T-02) | 深色/白色 | 白色 |
| 元素数量 | 1-4个 | 2-6个 | 多个 |

**T系使用场景：**
- 多章节PPT的部分切换（T-01）
- 核心判断、转折性结论（T-02）
- 需要大量留白的强调页

**视觉节奏约束：**
- 每8-10页至少1页T系（过渡）
- 连续3页不得使用同一系别版式
- 10页滑动窗口内，版式系别种类≥5种

---

## T系通用渲染检查清单

- [ ] Chrome为极简Chrome（仅section路径，无品牌蓝线、无Action Title）
- [ ] 信息密度在目标范围内（T-01:20-35%, T-02:20-35%）
- [ ] T-01背景色=#1A1F24（非纯黑#000000）
- [ ] T-01章节编号font-size≥48px，微软雅黑Bold
- [ ] T-02宣言居中对齐（x=640, text-anchor="middle"）
- [ ] T-02宣言font-size≥36px，微软雅黑Bold
- [ ] 所有色值为hex格式，无rgb()/hsl()，无纯黑#000000
- [ ] 无装饰性元素（渐变、图标、分割线、毛玻璃效果）
- [ ] 单行文字未超出字数限制（T-01摘要≤25字，T-02宣言≤18字）
- [ ] 无AI Slop视觉模式（紫蓝渐变、emoji图标、彩色图标网格）

---

*Layout Implementation · T系 v1.2 · Sloth-DeckStudio-Den · 2026-06*
