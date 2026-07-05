# Enhancement Specifications · v1.0

> 高级增强规格文档。定义 Phase 3 三大架构级增强的设计方案。
> 状态：设计完成，待实现（需安装额外依赖或扩充数据）。

---

## §1 约束求解器自适应布局（Cassowary / kiwisolver）

> 来源：kiwisolver（Cassowary 算法 Python 绑定，matplotlib 依赖项）
> 动机：当前 20 种 SVG 骨架使用硬编码坐标，内容量变化时布局无法自适应。

### 1.1 依赖

```bash
pip install kiwisolver   # 唯一外部依赖，~200KB，纯 C++ 实现
```

### 1.2 约束定义规范

每个版式系列定义一组线性约束，替代硬编码坐标：

```yaml
# I-01 两栏布局约束示例
constraints:
  # 全局约束
  - canvas_w = 1280
  - canvas_h = 720
  - content_left = 40
  - content_right = 1240
  - content_top = 100
  - content_bottom = 690
  - content_w = content_right - content_left   # 1200

  # 两栏约束
  - col_gap = 40
  - col_count = 2
  - col_w = (content_w - col_gap * (col_count - 1)) / col_count   # 580

  # 左栏
  - left_col_x = content_left
  - left_col_w = col_w

  # 右栏
  - right_col_x = left_col_x + left_col_w + col_gap
  - right_col_w = col_w

  # 卡片自适应
  - card_padding = 16
  - card_inner_w = col_w - card_padding * 2
```

### 1.3 实现路径

1. 新建 `assets/layout_solver.py`，封装 kiwisolver 的 `Variable` 和 `Solver` 接口
2. 每个版式系列的 `layout-impl-{series}.md` 增加 YAML 约束定义块
3. SlideWright 渲染时：
   a. 从骨架文件读取约束定义
   b. 根据实际内容量（文字长度、卡片数量）动态添加约束
   c. 调用 Solver 求解所有坐标
   d. 用求解结果替代硬编码坐标
4. 降级策略：kiwisolver 不可用时回退到硬编码坐标（向后兼容）

### 1.4 适用场景

| 场景 | 当前问题 | 约束求解方案 |
|------|---------|-------------|
| 标题特别长（>32字） | 固定 y=30 可能与其他元素重叠 | 动态计算标题区高度 |
| 卡片数量变化（3→5→8） | 固定间距导致溢出或留白 | 均分剩余空间 |
| 图表高度需适应数据量 | 固定高度截断大数据集 | 按数据条数动态调整 |
| 多语言（中/英混排） | 英文比中文占用更多水平空间 | 按实际文字宽度调整 |

---

## §2 编辑式生成系统（PPTAgent Edit-Based Paradigm）

> 来源：PPTAgent（EMNLP 2025，~4,600 stars）
> 动机：从骨架模板"从零生成"不如从高质量参考样稿"编辑修改"效果好。

### 2.1 核心概念

传统方式（当前）：
```
骨架模板(空白) + 内容 → 填充生成 → SVG
```

编辑式方式（增强后）：
```
黄金样稿(完整设计) + 内容差异 → 编辑操作序列 → SVG
```

### 2.2 黄金样稿库

为每个版式系列维护 2-3 个"黄金样稿"——由专业设计师手工制作的完整 SVG：

```
references/golden-samples/
├── I-01-sample-a.svg   # 两栏布局，3卡片/栏，中等密度
├── I-01-sample-b.svg   # 两栏布局，2卡片/栏，低密度
├── S-01-sample-a.svg   # 单栏数据展示，含图表+KPI
├── E-01-sample-a.svg   # 对比布局，左右对称
├── V-01-sample-a.svg   # 观点页，大字宣言
└── ...
```

### 2.3 编辑操作类型

```python
EDIT_OPERATIONS = {
    "text_replace": {
        "description": "替换文本内容",
        "params": ["element_id", "new_text"],
    },
    "element_remove": {
        "description": "删除多余元素",
        "params": ["element_id"],
    },
    "element_duplicate": {
        "description": "复制元素（用于增加卡片等）",
        "params": ["element_id", "count", "offset_y"],
    },
    "resize": {
        "description": "调整元素尺寸",
        "params": ["element_id", "width", "height"],
    },
    "reposition": {
        "description": "调整元素位置",
        "params": ["element_id", "x", "y"],
    },
    "style_override": {
        "description": "覆盖样式属性",
        "params": ["element_id", "fill", "font_size", "font_weight"],
    },
    "chart_swap": {
        "description": "替换图表类型",
        "params": ["element_id", "new_chart_type", "data"],
    },
}
```

### 2.4 实现路径

1. 新建 `assets/sample_editor.py`，实现编辑操作引擎
2. SlideWright 新增 Phase 0.5：
   a. 根据 Ghost Deck 内容特征（卡片数、文字量、有无图表）选择最匹配的黄金样稿
   b. 计算内容差异（当前页内容 vs 样稿内容）
   c. 生成编辑操作序列
   d. 应用编辑操作到样稿 SVG，生成目标页 SVG
3. 降级策略：无匹配样稿时回退到传统骨架填充

---

## §3 布局知识库扩展（Layout-Aware RAG）

> 来源：SlideCoder（EMNLP 2025）布局感知 RAG
> 动机：20 种骨架覆盖有限，需要从更大的知识库中检索最匹配的布局。

### 3.1 布局描述符（Layout Descriptor）

每个版式用结构化描述符表示，支持语义检索：

```yaml
layout_descriptor:
  id: "I-03"
  series: "I"
  name: "三栏卡片"
  structure:
    columns: 3
    rows: 1
    has_chart: false
    has_kpi: true
    has_image: false
  content_capacity:
    min_text_chars: 40
    max_text_chars: 300
    min_cards: 3
    max_cards: 9
  visual_weight: "medium"      # light / medium / heavy
  rhythm_position: "evidence"  # 适合叙事弧中的位置
  emotion: "rational"          # rational / emotional / tension / transition
```

### 3.2 知识库结构

```
references/layout-knowledge-base/
├── _index.yaml              # 所有版式描述符索引
├── I/
│   ├── I-01.yaml            # 两栏卡片
│   ├── I-02.yaml            # 两栏+图表
│   ├── I-03.yaml            # 三栏卡片
│   └── ...
├── S/
│   ├── S-01.yaml            # 单栏数据展示
│   └── ...
├── patterns/                # 跨系列组合模式
│   ├── data-heavy.yaml      # 数据密集型组合
│   ├── story-driven.yaml    # 叙事驱动型组合
│   └── comparison.yaml      # 对比分析型组合
└── anti-patterns.yaml       # 反模式（应避免的布局组合）
```

### 3.3 检索算法

Visual Director 在选择版式时，不再从 20 种固定骨架中选择，而是：

1. 根据当前页内容提取特征向量（有无图表、文字量、卡片数、叙事功能）
2. 在知识库中检索 Top-3 最匹配的版式描述符
3. 考虑上下文（前后页版式、节奏位置）重排序
4. 选择排名最高的版式，加载对应骨架文件

### 3.4 渐进实现路径

**Phase A（短期）：** 扩充骨架到 30-40 种，每种补充描述符
**Phase B（中期）：** 实现基于描述符的检索逻辑
**Phase C（长期）：** 从优秀 PPT 案例中自动提取新布局模式

---

## §4 集成路线图

| 增强项 | 依赖 | 工作量 | 优先级 | 前置条件 |
|--------|------|--------|--------|---------|
| 约束求解器 | kiwisolver (pip) | 2-3天 | 高 | 无 |
| 编辑式生成 | golden-samples/ 数据 | 3-5天 | 高 | 骨架扩充 |
| 布局知识库 | 版式描述符数据 | 2-3天 | 中 | 骨架扩充 |

**推荐实施顺序：**
1. 先扩充骨架（Phase 3C Phase A）→ 2. 约束求解器（Phase 3A）→ 3. 编辑式生成（Phase 3B）
