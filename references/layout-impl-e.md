<!--
  layout-impl-e.md · E系 (Explain) 版式实现
  依赖: design-system-core.md, layout-impl-common.md, svg-skeleton-e.md
  版式: E-01 图文并排, E-02 架构图, E-03 流程图
  加载时机: 当前页版式 ID 以 "E-" 开头时加载
-->
# E系版式实现参考 · Explain 说明

> 适用场景：概念解释、流程说明、架构展示
> Chrome类型：标准Chrome（完整页眉+Action Title+页脚）

---

## E-01 左图右文（55:45）

### 坐标规范

**内容区划分：**
- 左侧图文区（55%）：x=40, y=110, w=650, h=550
- 右侧文字区（45%）：x=710, y=110, w=530, h=550
- 间距：20px（650+20+530=1200，符合内容区总宽）

**左侧卡片内部：**
```svg
<rect x="40" y="110" width="650" height="550" rx="4"
      fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
<!-- 图片/图表区域 -->
<text x="80" y="160" font-family="var(--font-body)"
      font-size="12" fill="#3D444B">[image_caption]</text>
```

**右侧卡片内部：**
```svg
<rect x="710" y="110" width="530" height="550" rx="4"
      fill="#F3F5F7" stroke="#D1D5DB" stroke-width="0.5"/>
<!-- 文字解读区域 -->
<text x="730" y="160" font-family="var(--font-body)"
      font-size="12" fill="#3D444B">[text_content]</text>
```

### 信息密度

- **目标密度**：60-75%
- **左侧**：放置概念图、示意图、数据图表（图表由chart_renderer.py渲染）
- **右侧**：3-5条要点解读，每条bullet间距24px
- **右侧卡片排版**：
  - 卡片标题：x=730, y=138, font-size=14, Bold, fill=#708FA3
  - Bullet起始：y=162（卡片顶+52）
  - Bullet间距：24px
  - 每条bullet：x=736, font-size=14, fill=#3D444B

### 渲染要点

1. **左侧图表渲染**：若为数据图表，必须调用chart_renderer.py，不得手绘坐标
2. **右侧文字控制**：单行最大字数=21字（容器宽530px，字号14px）
3. **视觉平衡**：左右两卡片高度相同（h=550），视觉重心居中
4. **背景色区分**：左侧白底（#FFFFFF），右侧浅底（#F3F5F7），形成视觉层次

### 常见错误

- 左侧图片区域留白过多，导致信息密度低于60%
- 右侧bullet超出单行字数限制（21字），导致换行混乱
- 左右卡片y坐标不一致（必须都是y=110）
- 左侧图表使用手绘坐标而非chart_renderer.py

---

## E-02 流程示意图

### 坐标规范

**四步横向流程：**
- 步骤1：x=80, y=150, w=180, h=80
- 步骤2：x=300, y=150, w=180, h=80
- 步骤3：x=520, y=150, w=180, h=80
- 步骤4：x=740, y=150, w=180, h=80
- 箭头位置：各步骤之间，y=195（步骤垂直中心）

**箭头绘制（polygon方式）：**
```svg
<!-- 步骤1→步骤2 箭头 -->
<polygon points="270,195 290,185 290,205" fill="#FFFFFF"/>
<!-- 步骤2→步骤3 箭头 -->
<polygon points="490,195 510,185 510,205" fill="#FFFFFF"/>
<!-- 步骤3→步骤4 箭头 -->
<polygon points="710,195 730,185 730,205" fill="#FFFFFF"/>
```

**步骤卡片样式：**
```svg
<!-- 步骤1：品牌蓝 -->
<rect x="80" y="150" width="180" height="80" rx="4" fill="#708FA3"/>
<text x="170" y="195" text-anchor="middle"
      font-family="var(--font-body)" font-size="14"
      fill="#FFFFFF">[step_1]</text>

<!-- 步骤2：钢青 -->
<rect x="300" y="150" width="180" height="80" rx="4" fill="#5A8A9E"/>
<text x="390" y="195" text-anchor="middle"
      font-family="var(--font-body)" font-size="14"
      fill="#FFFFFF">[step_2]</text>

<!-- 步骤3：琥珀 -->
<rect x="520" y="150" width="180" height="80" rx="4" fill="#C08B5C"/>
<text x="610" y="195" text-anchor="middle"
      font-family="var(--font-body)" font-size="14"
      fill="#FFFFFF">[step_3]</text>

<!-- 步骤4：成功绿 -->
<rect x="740" y="150" width="180" height="80" rx="4" fill="#5B8C6F"/>
<text x="830" y="195" text-anchor="middle"
      font-family="var(--font-body)" font-size="14"
      fill="#FFFFFF">[step_4]</text>
```

### 信息密度

- **目标密度**：40-55%
- **步骤数量**：固定4步（可扩展至5步，但需调整x坐标）
- **步骤文字**：每步2-3行，每行≤10字（容器宽180px，字号14px）
- **下方补充说明**：可在y=280起添加详细解释卡片

### 渲染要点

1. **箭头颜色**：白色polygon，填充步骤卡片背景色的对比色
2. **步骤色彩序列**：按Primary→Secondary→Accent→Success顺序
3. **文字居中**：text-anchor="middle"，x=步骤中心点
4. **纵向扩展**：如需步骤详细说明，可在y=280下方添加3-4张卡片

### 常见错误

- 使用`<marker>`+`marker-end`绘制箭头（违反PPTX兼容性）
- 步骤卡片y坐标不一致（必须都是y=150）
- 步骤文字超出卡片宽度（180px÷14px≈12字，留边距后≤10字）
- 箭头polygon坐标计算错误，导致箭头偏离步骤中心线

---

## E-03 层次架构图

### 坐标规范

**三层结构（L1顶层+L2底层双列）：**

**顶层L1（战略层/核心层）：**
```svg
<rect x="340" y="150" width="600" height="60" rx="4" fill="#708FA3"/>
<text x="640" y="188" text-anchor="middle"
      font-family="var(--font-body)" font-size="16"
      font-weight="bold" fill="#FFFFFF">[layer_1]</text>
```

**底层L2（执行层/分支层）：**
```svg
<!-- L2a 左分支 -->
<rect x="140" y="250" width="360" height="60" rx="4" fill="#5A8A9E"/>
<text x="320" y="288" text-anchor="middle"
      font-family="var(--font-body)" font-size="14"
      fill="#FFFFFF">[layer_2a]</text>

<!-- L2b 右分支 -->
<rect x="580" y="250" width="360" height="60" rx="4" fill="#5A8A9E"/>
<text x="760" y="288" text-anchor="middle"
      font-family="var(--font-body)" font-size="14"
      fill="#FFFFFF">[layer_2b]</text>
```

**连接线（可选）：**
```svg
<!-- L1→L2a 连接线 -->
<line x1="540" y1="210" x2="320" y2="250"
      stroke="#D1D5DB" stroke-width="1"/>
<!-- L1→L2b 连接线 -->
<line x1="740" y1="210" x2="760" y2="250"
      stroke="#D1D5DB" stroke-width="1"/>
```

### 信息密度

- **目标密度**：35-50%
- **层次数量**：标准3层（L1+L2a+L2b），可扩展至L3
- **每层文字**：单行≤18字（L1容器600px）或≤14字（L2容器360px）
- **下方扩展**：y=350起可添加详细说明卡片或bullet列表

### 渲染要点

1. **层次色彩**：L1用Primary，L2用Secondary，L3用Primary Light
2. **视觉层级**：L1宽度最大（600px），L2各360px，形成金字塔结构
3. **垂直间距**：L1与L2间距=40px（y=150→y=250）
4. **水平对齐**：L1居中（x=340+600/2=640），L2a/L2b左右对称
5. **扩展L3**：如需第三层，y=350，x坐标按四栏坐标系排布

### 常见错误

- L1与L2的y间距过小（<30px）或过大（>60px），破坏视觉层级
- L2a与L2b之间间距过大（当前580-500=80px，合理范围60-100px）
- 连接线使用`<g transform="rotate(...)">`（违反PPTX兼容性）
- 层次卡片高度不一致（L1和L2都应h=60，除非有特殊需求）

---

## E系通用渲染检查清单

- [ ] Chrome为标准Chrome（完整页眉+Action Title+页脚）
- [ ] Action Title使用微软雅黑22px Bold，x=52, y=70
- [ ] 页眉品牌蓝线y=0-3，页脚分割线y=692
- [ ] 信息密度在目标范围内（E-01:60-75%, E-02:40-55%, E-03:35-50%）
- [ ] 所有色值为hex格式，无rgb()/hsl()，无纯黑#000000
- [ ] 单行文字未超出容器宽度限制
- [ ] 图表渲染使用chart_renderer.py（如涉及图表）
- [ ] 无AI Slop视觉模式（紫蓝渐变、emoji图标、毛玻璃效果）

---

*Layout Implementation · E系 v1.3 · Sloth-DeckStudio-Den · 2026-06*
