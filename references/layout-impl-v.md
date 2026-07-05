<!--
  layout-impl-v.md · V系 (Visual) 版式实现
  依赖: design-system-core.md, layout-impl-common.md, svg-skeleton-v.md
  版式: V-01 图表全屏, V-02 图表+洞察, V-03 多图表组合
  加载时机: 当前页版式 ID 以 "V-" 开头时加载
-->
# V系版式实现参考 · Evidence 证据

> 适用场景：数据图表展示、证据支撑、数据对比
> Chrome类型：标准Chrome（完整页眉+Action Title+页脚）
> **核心规则：所有图表必须调用chart_renderer.py渲染，禁止手绘坐标**

---

## V-01 单大图表

### 坐标规范

**内容区划分：**
- 图表区域：FULL全幅，x=40, y=110, w=1200, h=570
- 图表注释：x=640, y=400（画布中心偏下）

**图表容器：**
```svg
<!-- 图表区域（由chart_renderer.py填充） -->
<rect x="40" y="110" width="1200" height="570" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
<!-- chart_renderer.py 输出插入此处 -->
```

**图表注释（可选）：**
```svg
<text x="640" y="400" text-anchor="middle"
      font-family="var(--font-body)" font-size="14"
      fill="#3D444B">[chart_note]</text>
```

### 信息密度

- **目标密度**：70-85%
- **图表类型**：柱状图、折线图、水平条形图、瀑布图、面积图（5选1）
- **图表占比**：图表区域占内容区100%宽度
- **数据来源**：必须在页脚标注（x=40, y=710）

### 渲染要点

1. **chart_renderer.py调用**：所有图表坐标计算由渲染引擎完成，禁止手工计算
2. **图表边距**：图表内部padding=40px（左右）, 30px（上下）
3. **坐标轴样式**：stroke=#D1D5DB, stroke-width=0.5
4. **数据标签**：font-size=11, fill=#3D444B, font-family=var(--font-body)
5. **网格线**：stroke=#D1D5DB, stroke-width=0.5, stroke-dasharray="4,4"
6. **系列色序**：按Primary→Secondary→Accent→Primary Light→Success→Warning顺序

### 常见错误

- 手工计算图表坐标（必须调用chart_renderer.py）
- Y轴未从0开始（柱状图强制要求）
- 数据标签字号过大（>11px）或过小（<10px）
- 图表区域超出内容区边界（y=110~690, x=40~1240）
- 使用饼图（禁用图表类型）

---

## V-02 图表+洞察

### 坐标规范

**内容区划分：**
- 左侧图表区（60%）：x=40, y=110, w=720, h=550
- 右侧洞察区（40%）：x=780, y=110, w=460, h=550
- 间距：20px（720+20+460=1200）

**左侧图表容器：**
```svg
<rect x="40" y="110" width="720" height="550" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
<!-- chart_renderer.py 输出插入此处 -->
```

**右侧洞察卡片：**
```svg
<rect x="780" y="110" width="460" height="550" rx="4"
      fill="#F3F5F7" stroke="#D1D5DB" stroke-width="0.5"/>

<!-- 洞察标题 -->
<rect x="796" y="126" width="3" height="14" rx="1" fill="#708FA3"/>
<text x="806" y="138" font-family="var(--font-body)"
      font-size="14" font-weight="bold" fill="#708FA3">关键洞察</text>

<!-- 洞察要点 -->
<text x="800" y="180" font-family="var(--font-body)"
      font-size="14" fill="#3D444B">[insight_1]</text>
<text x="800" y="204" font-family="var(--font-body)"
      font-size="14" fill="#3D444B">[insight_2]</text>
<text x="800" y="228" font-family="var(--font-body)"
      font-size="14" fill="#3D444B">[insight_3]</text>
```

### 信息密度

- **目标密度**：65-80%
- **左侧图表**：单一核心图表，占60%宽度
- **右侧洞察**：3-5条关键结论，引导读者解读图表
- **洞察排版**：bullet间距24px，单行最大字数=17字（容器宽460px，字号14px）

### 渲染要点

1. **图表渲染**：左侧图表由chart_renderer.py渲染，宽度限制720px
2. **洞察层级**：标题用Primary色（#708FA3），正文用Body色（#3D444B）
3. **背景区分**：左侧白底（#FFFFFF），右侧浅底（#F3F5F7）
4. **视觉引导**：右侧洞察应与左侧图表数据逻辑对应
5. **洞察标题**：x=806（卡片左+16+10），y=138（卡片顶+28）

### 常见错误

- 右侧洞察文字超出单行字数限制（17字）
- 左侧图表宽度计算错误（应为720px，非780px）
- 洞察bullet间距过小（<20px）或过大（>28px）
- 右侧卡片背景色使用错误（应为#F3F5F7，非#FFFFFF）

---

## V-03 双图对比

### 坐标规范

**内容区划分：**
- 左侧图表A（50%）：x=40, y=110, w=580, h=540
- 右侧图表B（50%）：x=660, y=110, w=580, h=540
- 间距：40px（660-620=40，620=40+580）

**左侧图表A容器：**
```svg
<rect x="40" y="110" width="580" height="540" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
<!-- chart_renderer.py 输出图表A -->
```

**右侧图表B容器：**
```svg
<rect x="660" y="110" width="580" height="540" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
<!-- chart_renderer.py 输出图表B -->
```

**中间对比标注：**
```svg
<text x="640" y="390" text-anchor="middle"
      font-family="var(--font-body)" font-size="14"
      fill="#708FA3">[comparison_note]</text>
```

**对比标注样式（可选强调）：**
```svg
<!-- 强调型对比标注 -->
<rect x="590" y="370" width="100" height="30" rx="4"
      fill="#EDF2F6" stroke="#708FA3" stroke-width="0.5"/>
<text x="640" y="390" text-anchor="middle"
      font-family="var(--font-body)" font-size="14"
      font-weight="bold" fill="#708FA3">VS</text>
```

### 信息密度

- **目标密度**：70-85%
- **图表类型**：两图应为同类型（双柱状图、双折线图等），便于对比
- **图表宽度**：各580px，适合3-5组数据对比
- **对比标注**：居中于两图之间（x=640，y=390）

### 渲染要点

1. **双图渲染**：分别调用chart_renderer.py两次，各图表宽度580px
2. **图表对齐**：两图y坐标相同（y=110），高度相同（h=540）
3. **对比标注位置**：x=640（画布中心），y=390（图表垂直中心偏下）
4. **色彩区分**：图表A用Primary系，图表B用Secondary系或Accent系
5. **数据标注**：两图数据标签样式应统一（font-size=11, fill=#3D444B）

### 常见错误

- 两图y坐标或高度不一致（必须都是y=110, h=540）
- 图表宽度计算错误（应为580px，非600px）
- 对比标注位置偏离中心（x必须=640）
- 两图使用相同色系（应有区分，如Primary vs Secondary）
- 手工计算任一图表坐标（必须调用chart_renderer.py）

---

## V系图表渲染强制规则

### chart_renderer.py 调用规范

**所有V系版式必须遵守：**

1. **禁止手绘坐标**：图表的X/Y轴刻度、数据点位置、柱状宽度等全部由chart_renderer.py计算
2. **传入参数**：
   - 图表类型（bar/line/horizontal_bar/waterfall/area）
   - 数据系列（JSON格式）
   - 容器坐标（x, y, w, h）
   - 系列色序（按design-system.md §1.4）
3. **输出格式**：SVG元素字符串，直接插入图表容器内
4. **数据标签**：由渲染引擎自动添加，禁止手工标注

**调用示例（伪代码）：**
```python
chart_svg = chart_renderer.render(
    chart_type="bar",
    data={"labels": ["Q1","Q2","Q3"], "values": [120,180,150]},
    container={"x": 40, "y": 110, "w": 1200, "h": 570},
    colors=["#708FA3", "#5A8A9E", "#C08B5C"]
)
```

### 图表类型选择指南

| 数据类型 | 推荐图表 | 限制条件 |
|---------|---------|---------|
| 分类对比（≤6组） | 柱状图 | Y轴必须从0开始 |
| 趋势展示（≤4条线） | 折线图 | 必须标注数据点 |
| 排名/进度（≤8条） | 水平条形图 | 按值降序排列 |
| 增减分析 | 瀑布图 | 仅用于增减拆解 |
| 趋势+体量（≤3层） | 面积图 | 仅用于累计趋势 |

**禁用图表类型**：饼图、3D图表、渐变填充图表、独立图例图表

---

## V系通用渲染检查清单

- [ ] Chrome为标准Chrome（完整页眉+Action Title+页脚）
- [ ] Action Title使用微软雅黑22px Bold，x=52, y=70
- [ ] 页眉品牌蓝线y=0-3，页脚分割线y=692
- [ ] **所有图表调用chart_renderer.py**（核心强制规则）
- [ ] 信息密度在目标范围内（V-01:70-85%, V-02:65-80%, V-03:70-85%）
- [ ] 所有色值为hex格式，无rgb()/hsl()，无纯黑#000000
- [ ] 图表坐标轴颜色=#D1D5DB，线宽=0.5px
- [ ] 数据标签font-size=11, fill=#3D444B
- [ ] 无禁用图表类型（饼图、3D、渐变）
- [ ] 数据来源已在页脚标注

---

*Layout Implementation · V系 v1.3 · Sloth-DeckStudio-Den · 2026-06*
