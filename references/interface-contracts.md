# 交接契约参考
> 本文件从SKILL.md提取，定义5个阶段间交接产物的schema和校验规则。
> 来源：SKILL.md "交接契约"章节

---

## 工作区目录结构

所有中间产物和最终交付物按以下目录结构组织。DeckStudio 在启动时创建该结构，各子skill 按约定路径读写。断点续跑时按此结构检查已有产物。

```
{project_workspace}/           ← 由 DeckStudio 在 Step 0 创建
├── research-memo.md           ← DeepScout 输出（研究备忘录）
├── ghost-deck.md              ← Architect 输出（Ghost Deck）
├── visual-strategy.md         ← Visual Director 输出（视觉方案单）
├── slides/                    ← SlideWright 输出（SVG文件集）
│   ├── slide_01.svg ~ slide_NN.svg
│   ├── preview.html           ← 全部页面预览
│   └── errors.md              ← SlideWright 失败日志（如有）
├── render-logs/               ← SlideWright 渲染日志（v3.0 新增）
│   ├── page-01.json ~ page-NN.json  ← 逐页渲染状态
│   └── _summary.json          ← 渲染汇总 + 风格锚点数据
├── style-anchors.json         ← （可选）SlideWright 首屏风格锚点快照
├── draft-preview/             ← （可选）Phase 1.8 草稿预览中间产物
├── qc-report.md               ← Compass 输出（QC报告）
├── output.pptx                ← 最终 PPTX 文件
└── temp/                      ← 临时文件（转换中间产物等，可安全删除）
```

**命名规则：**
- SVG 文件采用两位零填充编号：`slide_01.svg`，`slide_02.svg`，…，`slide_99.svg`
- 若页数超过 99，扩展为三位：`slide_100.svg`
- QC 报告固定文件名：`qc-report.md`
- `temp/` 目录下的文件在流水线结束后不再需要

**v3.1 阶段隔离规则：** 各阶段产出落盘后，下游阶段仅通过文件路径读取所需内容。
上游阶段的中间过程（搜索原文、推演过程、审计日志）不传递到下游对话上下文中。
详见 SKILL.md "阶段隔离协议"章节。

| 交接 | 落盘文件 | 下游读取范围 | 不传递 |
|------|---------|------------|--------|
| DeepScout→Architect | research-memo.md | 核心发现 + D##表 + 框架结果 | WebSearch/WebFetch原文 |
| Architect→VD | ghost-deck.md | Slide Cards + 灵魂句 | 论证推演、候选讨论 |
| VD→SlideWright | visual-strategy.md | 逐页方案单 + 主题token | 审计计算过程 |
| SlideWright→Compass | SVG文件集 + 路径 | 文件路径列表 | SVG源代码全文（Compass按需读取） |

---

## DeepScout → Architect

```yaml
artifact: 研究备忘录
format: Markdown文件 (research-memo.md)
required_fields:
  - 核心发现列表（含D##编号）
  - 框架填充结果
  - 数据清单（来源+日期+样本量）
  - 数据缺口声明
validation: 见Step 2门禁清单
```

## Architect → Visual Director

```yaml
artifact: Ghost Deck
format: Markdown文件 (ghost-deck.md)
required_fields:
  - 灵魂句
  - 逐页slide card:
    - Action Title
    - Narrative Function
    - Evidence（引用D##编号）
    - Recommended Layout (版式ID)
    - Content Depth
    - Speaker Notes
    - So What（观点，结论性陈述，必填）
    - Argument Position（论证定位，如"核心论据"/"辅助论据"/"反驳预判"）
    - Data Quality Tags（数据质量标签，如"high_confidence"/"estimated"/"qualitative"）
    - Suggested Visual Protagonist（建议视觉主角，如"超大数字"/"对比分割"/"架构图"）
    - Data Gap（数据缺口声明，无缺口时为 null）
recommended_fields:
  - Transition（过渡方式，可选，如"dissolve"/"contrast"/"continuation"，用于指导相邻页面间的视觉过渡）
validation: 见Step 3门禁清单
```

> **Architect → SlideWright 直接传递说明：**
> Ghost Deck 不仅经由 Visual Director 间接传递给 SlideWright，还**直接传递**给 SlideWright。
> SlideWright 在 Phase 1 设计参数加载阶段直接读取 Ghost Deck 原文，获取以下渲染必需信息：
> - **叙事结构**（Narrative Function、Argument Position）：用于确定页面渲染的语义权重和视觉层次
> - **数据引用**（Evidence D## 编号）：用于从研究备忘录提取实际数据填充图表和正文
> - **内容深度**（Content Depth）：用于确定信息密度和文案长度
> - **数据缺口**（Data Gap）：用于 Step 4 弱化表述处理
> - **Speaker Notes**：用于 Phase 4 PPTX 写入
>
> 这确保 SlideWright 不仅获得 Visual Director 的"怎么呈现"指令，还保留了 Architect 的"说什么"原始语义。

## Visual Director → SlideWright

```yaml
artifact: 视觉方案单
format: Markdown文件 (visual-strategy.md)
required_fields:
  - 品牌素材校验报告（Phase 0）
  - 全局视觉节奏规划（Phase 1）
  - 逐页方案单:
    - Visual Protagonist + 选择理由
    - Visual Mood
    - Viewpoint（从Architect So What提取的核心观点，必填）
    - Viewpoint Strategy（观点表达策略：结论横幅/洞察卡片/大字宣言/对比标注/行动标注，必填）
    - Composition Strategy
    - Data Profile（数据画像：series_count, point_count, has_time_axis, relationship, has_negative，有数据时必填）
    - Chart Type + Chart Constraints（有图表时必填）
    - Chart Affinity（有图表时必填）:
      chart_affinity:
        type: string
        enum: [excellent, good, fair, poor]
        required: true
        description: "当前主题对该图表类型的适配度评级"
    - Diagram Config（图表配置：diagram_renderer.py JSON配置，含 containers/nodes/arrows/legend，E-02/E-03 等结构图页面必填）
    - Diagram Semantic Spec（图表语义规格，技术图表页必填，见下方 schema）
    - Diagram Style（图表视觉风格编号 1-8，默认 1=Flat Icon，见 references/visual-styles.md）
    - Brand Assets（有素材时必填）
    - Richness Tools（丰富度工具：背景透明大字/色块跨栏/渐变底色/圆角标注框/层叠阴影/节奏性留白，最多2项）
    - Color Palette
  - 图表分布审计结果（Phase 2.5）
  - 一致性审计结果（Phase 3，含观点表达审计）
validation: 见Step 4门禁清单
note: SlideWright 无方案单则拒绝执行；方案单缺少Viewpoint字段则拒绝执行
```

### Visual Director → SlideWright: Diagram Semantic Spec Schema

技术图表页（架构图/流程图/时序图/数据流图/对比矩阵/时间线）必填：

```yaml
diagram_semantic_spec:
  diagram_type: string  # enum: architecture | flowchart | sequence | data_flow | comparison_matrix | timeline
  shape_vocabulary:     # 形状语义映射（从 references/diagram-semantics.md §1.1 选取）
    - semantic: string  # 语义概念（如 "LLM", "Database", "API Gateway"）
      shape: string     # SVG 形状（如 "double_rect", "cylinder", "hexagon"）
  arrow_vocabulary:     # 箭头语义映射（从 references/diagram-semantics.md §2.1 选取）
    - flow_type: string  # 流类型（如 "control", "read", "write", "async"）
      color: string      # 颜色 hex
      dash: string       # 虚线模式（如 "none", "5,3", "4,2"）
  layout_direction: string  # enum: top_to_bottom | left_to_right
  grid_alignment: 8px       # 所有坐标对齐到 8px 网格
  max_shape_variants: 3     # 不超过 3 种形状变体
  label_max_words: 3        # 节点标签 ≤ 3 个词
```

> **形状语义和箭头语义的完整定义见 `references/diagram-semantics.md`。**
> **8 种视觉风格的完整参数见 `references/visual-styles.md`。**

## SlideWright → Compass

```yaml
artifact: SVG文件集 + 中间产物路径
format: 文件目录 (slides/)
required_files:
  - slide_01.svg ~ slide_NN.svg（全部通过XML解析）
  - preview.html
  - PPTX文件（如转换成功）
access: Compass通过文件路径访问，DeckStudio确保路径可访问
supplementary:
  - Ghost Deck路径（L1逻辑审查用）
  - 研究备忘录路径（L2数据审查用）
  - 视觉方案单路径（L3视觉审查用）
```

## Compass → DeckStudio

```yaml
artifact: QC报告
format: Markdown文件 (qc-report.md)
required_fields:
  - L1逻辑审查结果（PASS/FAIL + 问题列表）
  - L2数据审查结果（PASS/FAIL + 问题列表）
  - L3合规检查结果（PASS/FAIL + 问题列表）
  - L3品质评估结果（PASS/FAIL + 评分）
  - 综合判定：PASS / CONDITIONAL_PASS / FAIL
  - 问题严重度分级：严重 / 建议
decision_rules: 见Step 6 QC报告消费规则
```
