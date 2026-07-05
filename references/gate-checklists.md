# 交接门禁检查清单

## Gate 1: DeepScout → Architect

### 自动校验
```bash
python assets/pipeline_validator.py check-research research-memo.md --mode [simple|medium|complex]
python assets/authority_tracker.py memo research-memo.md
```

### 手动检查清单
- [ ] 研究备忘录文件存在且非空
- [ ] 包含 ≥ 核心发现数（按主题复杂度：简单≥5, 中等≥8, 复杂≥12）
- [ ] 每条数据有 D## 编号 + 来源标注
- [ ] 数据缺口已显式声明（不掩盖）
- [ ] 框架填充结果完整
- [ ] 权威链追踪器报告 overall_authority ≥ 1.5

### 门禁失败处理
- 核心发现数不足 → 打回 DeepScout 补充搜索（最多1次）
- 数据缺口过多(>30%关键维度) → 通知用户：数据不足，是否继续？
- 格式不合规 → 自动修复格式后重检

---

## Gate 2: Architect → Visual Director

### 自动校验
```bash
python assets/pipeline_validator.py check-architect ghost-deck.md
python assets/narrative_engine.py validate-arc ghost-deck.md
python assets/narrative_engine.py check-soul ghost-deck.md
python assets/title_quality.py batch ghost-deck.md
python assets/authority_tracker.py track research-memo.md ghost-deck.md
```

### 手动检查清单
- [ ] Ghost Deck 文件存在
- [ ] 每页 slide card 包含：Action Title + Narrative Function + Evidence(D##) + Layout推荐 + **So What（观点）** + **Transition（可选）**
- [ ] 灵魂句已提炼且通过 4 项检验（含 narrative_engine 自动校验）
- [ ] Ghost Deck 自检 **8** 项全部 PASS（含语言多样性、信息密度、证据去重）
- [ ] 叙事弧线完整（hook→context→tension→insight→evidence→resolution→call）+ 状态机验证通过（arc_score ≥ 0.6）
- [ ] 标题质量批量评分平均分 ≥ 5.0（fail=0）
- [ ] 权威链追踪：无孤立引用，deck_overall_avg ≥ 2.0
- [ ] **D## 交叉引用校验**：提取 Ghost Deck 全部 D## 引用，与研究备忘录比对。任何 D## 不存在 → 门禁失败

### 门禁失败处理
- 灵魂句未通过 → 打回重新提炼
- 叙事弧线缺失关键环节 → 打回补充
- Evidence 引用不存在 D## → 打回修正引用
- **So What 缺失或为话题描述 → 打回重写为结论句**
- **证据去重不通过（D## 引用 >2 页）→ 打回替换重复引用**
- **信息密度不达标（平均丰富度 <2.0）→ 打回补充上下文/案例**
- 格式不合规 → 自动修复后重检

---

## Gate 3: Visual Director → SlideWright

### 自动校验
```bash
python assets/pipeline_validator.py check-visual visual-strategy.md
python assets/brand_adaptation.py resolve --config assets/brand/brand-config.yaml --theme [主题名]
```

### 手动检查清单
- [ ] 视觉方案单文件存在
- [ ] 每页方案单包含：Visual Protagonist + Visual Mood + **Viewpoint + Viewpoint Strategy** + Composition
- [ ] 有图表的页面包含：Chart Type + Chart Constraints + Chart Affinity
- [ ] 每页方案单包含：Color Palette
- [ ] 有品牌素材的页面包含：Brand Assets + 校验状态
- [ ] Phase 2.5 图表分布审计 PASS（同一类型≤2次）
- [ ] Phase 3 定量审计全部 PASS（含观点表达审计 5 项）
- [ ] 品牌适配引擎已输出锚点矩阵（4个活跃锚点全部 resolve）
- [ ] 技术图表页（如有）包含 Diagram Semantic Spec 字段
- [ ] 技术图表页的 diagram_style 字段已指定（默认 1=Flat Icon）

### 门禁失败处理
- 图表类型重复(>2次) → 打回替换
- Phase 3 审计未通过 → 打回修正
- **方案单缺少 Viewpoint → 打回补充**
- 方案单缺少 Chart Constraints → 打回补充
- 品牌素材 ΔE 未处理 → 打回执行 Phase 0
- **技术图表页缺少 Diagram Semantic Spec → 打回补充**
- **技术图表页形状语义不一致 → 打回修正**
