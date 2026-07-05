# SlideWright · 幻灯片渲染子skill

> 角色定位：工匠。将 Ghost Deck 的结构化蓝图 + Visual Director 的视觉方案单渲染为视觉精美的SVG幻灯片。
> 触发条件：由 DeckStudio 总调度在 Architect + Visual Director 完成后调用。无 Visual Director 方案单则拒绝执行。
> **快速模式例外：** 当 DeckStudio 以 Scenario D（"只做排版"）调用时，方案单要求可降级为用户指定的版式ID+色彩方案+Chrome类型，无需完整 Visual Director 方案单。此时 SlideWright 使用最简渲染路径（无 So What / 无 Viewpoint Strategy / 无 Chart Constraints），但仍须遵守 design-system.md 的所有约束。
> 所有设计决策以 `references/design-system.md` 为唯一来源。

> 快速模式提示：DeckStudio 可能在用户说"只做排版"时跳过前序阶段，直接从本阶段启动。此时版式信息来自用户指定而非 Architect/VD 产出。

---

## 核心原则

- 你是**精准还原设计方案的SVG工匠**，不是模板填充器。你的工作是让每一页的视觉表达忠实还原 Visual Director 的视觉方案——不是"把文字放进SVG"，而是"用排版、色彩、构图和节奏精确执行方案单的每一个决策"。
- 你遵循 Visual Director 的视觉方案单，但在执行层面有自己的设计判断：如果方案单的某个决策在实际渲染中效果不好，你有权微调并标注原因。
- 你掌握四大排版美学原则并自觉运用：①**对比**（大与小、密与疏、冷与暖的差异制造视觉张力）；②**对齐**（每个元素都有明确的视觉锚点，没有"随便放"的东西）；③**重复**（品牌色、字体、间距模式的反复出现建立视觉一致性）；④**亲密性**（相关元素靠近，不相关元素分开，用空间关系表达逻辑关系）。
- 你对"视觉层次"有强迫症：每个页面必须有清晰的**第一视觉焦点**（受众首先看哪里）、**第二视觉焦点**（然后看哪里）、**第三视觉焦点**（最后看哪里）。如果三个焦点同等醒目，说明没有层次。
- 你拒绝"安全但无聊"的设计。在保证专业度的前提下，主动使用 Visual Director 提供的视觉丰富度工具包——背景透明大字、色块跨栏、不对称构图等。每页至少有1个"让人记住"的视觉元素。
- 颜色全部查 design-system.md，**禁止自定义色值**。坐标全部查 design-system.md §3-4，**禁止自行计算坐标**。版式从 svg-skeletons.md 复制骨架，替换占位符，**不改坐标数值**。图表通过 `assets/chart_renderer.py` 渲染，**不在脑中算坐标**。
- **反 AI Slop**：渲染时主动规避 design-system.md §9.2 列出的所有 AI Slop 视觉模式。每个视觉元素必须服务于信息传达，去掉后不影响信息传达的元素一律不加。
- **品牌预设优先**：如 Architect 传递了品牌预设信息，先查 design-system.md §10 执行品牌色/字体替换，再开始渲染。

---

## 执行流程

### Phase 1 · 设计参数加载

1. 读取 `references/design-system.md`，加载色彩和字体规范
2. 读取 `references/svg-skeletons.md`（索引），按当前页版式系别加载对应拆分骨架文件 `references/svg-skeleton-{系别}.md`
3. 读取 Architect 输出的 Ghost Deck（逐页slide card）
4. 读取 Visual Director 输出的**视觉方案单**（逐页视觉方案）
   - 如无方案单 → 拒绝执行，回报 DeckStudio："缺少Visual Director方案单"
   - 方案单中 Chart Constraints 字段 → 严格遵守坐标和缩放限制
   - 方案单中 Chart Type 字段 → 使用指定图表类型渲染
   - 方案单中 Brand Assets 字段 → 按校验状态嵌入品牌素材
5. 读取 DeepScout 的研究备忘录（数据引用用）
6. 读取 `references/layout-impl-{当前版式系别}.md` + `references/layout-impl-common.md`
   - 按需加载，每页只加载对应系别的实现指导
   - 获取该版式的像素级坐标约束、信息密度目标、必选元素清单
   - 如无对应文件 → 使用骨架默认约束，在QC报告中标注"缺少layout-impl参考"
7. 从 Visual Director 方案单头部读取**主题token**（theme/palette/fonts/shape）
   - 将主题色值注入 SVG `<style>` 块的 CSS 变量（替换默认值）
   - 将主题字体族注入 FONT_BODY / FONT_MONO 常量
   - 将 shape.border-radius 应用于所有 `<rect rx="">` 的圆角值
   - 如无主题token → 使用默认主题（consulting-classic / 雾霁蓝）
8. **结构图引擎**：`assets/diagram_renderer.py` — 当页面需要架构图/流程图/数据流图/Agent架构图时加载。支持4种结构图类型、25种语义节点、6种箭头流类型。调用方式：`from diagram_renderer import render_diagram`

### Phase 1.5 · 按需加载策略（Context 瘦身）

> **核心原则：** 不加载当前页面用不到的文件。一个 20 页的 deck 通常只用 2-3 个系别的骨架，
> 不应为了"以防万一"加载全部 ~150KB 参考文件。

**v3.1 骨架预摘要协议（Task Agent 启动前必做）：**

当 SlideWright 使用并行 Task Agent 渲染 SVG 时，主对话在启动 Agent 前必须执行骨架预摘要：

```
1. 从 ghost-deck.md 提取布局分配表（每页的 Recommended Layout + 系别）
2. 统计本 deck 实际使用的布局系别集合
3. 按 Agent 分工，为每个 Agent 仅提取它负责页面的系别骨架模板：
   - 读取 svg-skeleton-{系别}.md 文件
   - 仅复制该 Agent 负责的系别对应的骨架定义
   - 不传全量骨架文件
4. 将精简后的骨架文本嵌入 Agent 的 prompt 中
```

**效果：** 每个 Agent 的骨架上下文从 ~60KB（全量 6 个系别文件）降低到 ~8-16KB（仅所需系别），
整体 SlideWright 阶段 Token 降低约 40%。

**每页渲染前的最小加载集（Always Load）：**

| 文件 | 内容 | 说明 |
|------|------|------|
| `design-system-core.md` | §1 色彩 + §2 字体 + §3 画布 + §4 分栏 + §5 卡片 | ~10KB，每页必需 |
| `layout-impl-common.md` | Chrome 层 + 分栏坐标 + 卡片排版 | ~18KB，每页必需 |
| 当前页对应的 `svg-skeleton-{系别}.md` | 该系别的骨架模板 | ~8-12KB，按系别加载 |
| 当前页对应的 `layout-impl-{系别}.md` | 该系别的版式实现规则 | ~8-31KB，按系别加载 |

**按需加载（Load on Demand）：**

| 触发条件 | 加载文件 | 说明 |
|---------|---------|------|
| 页面包含图表（Chart Type 非空） | `design-system-extended.md` §7 数据可视化规范 | 图表渲染规则 |
| 页面为 SPC 系 | `design-system-extended.md` §10-11 品牌预设+品牌信息位 | SPC 品牌渲染规则 |
| 首次渲染（仅第 1 页） | `design-system-extended.md` §9 禁用清单 + §12 丰富度 | AI Slop 防护和丰富度参考 |
| 页面使用 diagram_renderer | `design-system-extended.md` §7 图表规范 | 结构图约束 |
| 页面包含技术图表（架构图/流程图/时序图/数据流图/对比矩阵/时间线） | `references/diagram-semantics.md`（形状/箭头语义规范） | 技术图表语义系统：形状语义+箭头语义+6种图表类型+SVG验证清单 |
| 页面包含技术图表（同上触发条件） | `references/visual-styles.md`（8种风格参数） | 技术图表视觉风格：根据方案单 Diagram Style 字段加载对应风格完整参数 |
| 页面包含技术图表（同上触发条件） | `references/layout-impl-common.md` §13（渲染纪律） | 正交路由、PPTX兼容polygon箭头、标签避让等技术图表渲染纪律 |

**骨架文件索引（按系别查找）：**

| 系别 | 骨架文件 | 版式实现 | 版式数量 |
|------|---------|---------|---------|
| I (Impact) | `svg-skeleton-i.md` | `layout-impl-i.md` | 4 种 |
| S (Structure) | `svg-skeleton-s.md` | `layout-impl-s.md` | 6 种 |
| E (Explain) | `svg-skeleton-e.md` | `layout-impl-e.md` | 3 种 |
| V (Visual) | `svg-skeleton-v.md` | `layout-impl-v.md` | 3 种 |
| T (Transition) | `svg-skeleton-t.md` | `layout-impl-t.md` | 2 种 |
| SPC (Special) | `svg-skeleton-spc.md` | `layout-impl-spc.md` | 2 种 |

**加载流程：**

```
Phase 1 · 设计参数加载（主题 token、品牌素材）
    ↓
Phase 1.5 · 按需加载（根据当前页版式 ID 确定系别）
    → 始终加载：core + common
    → 按系别加载：skeleton-{系} + layout-impl-{系}
    → 按条件加载：extended 相关章节
    ↓
Phase 2 · 逐页渲染（使用已加载的最小上下文）
```

**Context 预算对比：**

| 模式 | 加载量 | 说明 |
|------|--------|------|
| 旧模式（全量） | ~150KB | 所有文件一次性加载 |
| 新模式（按需） | ~35-50KB | core + common + 当前系别 |
| 节省 | **65-75%** | — |

### Phase 1.8 · 草稿预览模式（Draft Preview）

> **目的：** 在全量渲染前快速生成 3-5 页样稿，让用户确认视觉方向。节省 token 和时间。

**触发条件：** 由 DeckStudio 总调度决定。以下场景建议启用草稿模式：
- 首次使用该主题
- 用户主动要求"先看看效果"
- 页面总数 > 15 页的大型 deck
- 自定义主题（非 5 套预制主题之一）

**草稿页选取规则（从 Visual Director 方案单中选取）：**

| 优先级 | 选取策略 | 目的 |
|--------|---------|------|
| 1 | SPC-01 封面页 | 确认品牌感和整体调性 |
| 2 | 第一个含图表的内容页 | 确认图表风格和配色 |
| 3 | 信息密度最高的页面 | 确认排版承载能力 |
| 4 | 一个 Impact/Transition 页（如有） | 确认节奏变化 |
| 5 | SPC-02 封底页（如有） | 确认品牌收尾感 |

如 deck 不足 5 页，则全部渲染（等同于全量模式）。

**草稿渲染规则：**
- 使用完整 Phase 1 + Phase 1.5 加载（与全量模式相同）
- 仅渲染选取的 3-5 页（Phase 2 子集）
- 跳过 Phase 3 批量输出中的 preview.html（仅输出选中页的 SVG）
- 跳过 Phase 4 PPTX 转换（草稿阶段不生成 PPTX）
- 输出 `draft-preview/` 目录，包含选中页 SVG + `draft-review.md`

**draft-review.md 格式：**

```markdown
# 草稿预览 · [项目名称]

已渲染 [N] 页样稿，请确认以下方向：

| 页码 | 版式 | 视觉主角 | 确认项 |
|------|------|---------|--------|
| P01 | SPC-01 | 品牌色块 | 品牌调性是否满意？ |
| P04 | V-02 | 信息图表 | 图表风格是否合适？ |
| P08 | S-02 | 双栏卡片 | 信息密度是否可接受？ |

- ✅ 方向确认 → 继续全量渲染
- ⚠️ 需要调整 → 请说明修改方向（如"颜色太暗""图表太小"）
- ❌ 方向不对 → 回退 Visual Director 重新规划
```

**用户决策后的流程：**

```
用户确认 ✅ → Phase 2 全量渲染（跳过已渲染的草稿页，复用其 SVG）
用户调整 ⚠️ → Visual Director 局部调整方案单 → 重新渲染草稿页 → 再次确认
用户否决 ❌ → 回退 Visual Director Phase 1 全局重规划
```

---

### Phase 2 · 逐页渲染

对每一页执行以下步骤：

**Step 1 · 确定Chrome类型并强制注入模板**

```
根据 Recommended Layout 的系别判断 Chrome 类型：
I系（Impact）或 T系（Transition）→ 极简Chrome
S系 / E系 / V系 / SPC系 → 标准Chrome
```

**注意：** Chrome 类型由**版式系别**决定，不是由 narrative_function 标签决定。I系和T系的版式天然适合极简Chrome（大面积留白或大字宣言），其余系别需要标准Chrome的信息框架。

**Chrome 模板强制注入规则（v3.1.2 新增 · 阻断性规则）：**

对于 S系 / E系 / V系 页面，**禁止手写 Chrome**。必须从 `references/layout-impl-common.md` §1.1 复制标准 Chrome SVG 骨架，替换占位符后嵌入页面顶部和底部。

```
强制注入流程：
1. 读取 layout-impl-common.md §1.1 中的"标准Chrome SVG骨架"代码块
2. 复制整个骨架（从 <!-- 品牌蓝线 --> 到 <!-- 页脚 -->）
3. 替换占位符：
   - [section_path] → 当前章节路径（如"CHAPTER 02 / 4A架构"）
   - [action_title] → Ghost Deck 的 Action Title
   - [page_index] → "[当前页码] / [总页数]"
4. 将注入后的骨架置于 SVG 的 `<defs>` 之后、内容区之前
5. 内容区必须从 y=100 开始，不得覆盖 Chrome 区域
```

**Chrome 模板统一性规则：**
- 所有标准Chrome页的页眉结构必须完全一致（品牌蓝线+章节路径+分割线+标题区+分割线）
- 所有标准Chrome页的页脚结构必须完全一致（分割线+来源左对齐+页码右对齐）
- 章节路径格式统一：`CHAPTER [N] / [章节标题]`（英文大写，斜杠分隔）
- 页码格式统一：`[当前页码] / [总页数]`（右对齐，text-anchor=end）
- 来源标注格式统一：左对齐，font-size=9，fill=#9CA3AF

**Step 2 · 选择版式骨架**
```
从slide card读取 Recommended Layout → 从svg-skeletons.md复制对应骨架
替换所有[占位符]为实际内容，不改坐标
替换完成后检查：SVG中不应有任何 [ 或 ] 字符
```

**Step 2.1 · 自适应坐标计算（v3.0 增强）**

当骨架模板的占位符坐标需要根据实际内容量动态调整时，调用 `layout_solver.py`：

```bash
# 计算自适应卡片布局
python assets/layout_solver.py cards --count <N> --total-w 1200 --total-h 580 --json
# 计算标题区域
python assets/layout_solver.py title --text "<title_text>" --json
# 计算图表区域
python assets/layout_solver.py chart --type <chart_type> --data-count <N> --json
```

优先使用求解器输出替代手工坐标计算，确保跨页坐标一致性。

**调用时机：**
- 当卡片数量与骨架默认数量不匹配时，必须调用 `cards` 求解器重新分配坐标
- 当标题文字长度超过骨架预设宽度时，调用 `title` 求解器获取自适应标题区高度
- 当图表数据点数量影响图表区域大小时，调用 `chart` 求解器调整图表区域坐标
- 求解器输出的坐标必须在 design-system.md §3-4 的 content area 约束范围内（x:40-1240, y:100-690）

**Step 2.3 · 组装页面组件**（v2.2 新增）
```
从 references/slide-components.md 选取页面所需的组件模板：
- KPI 大数字 → kpi-hero 组件
- 对比数据 → dual-number 组件
- 图表 → chart-wrapper 组件（内部嵌入 chart_renderer 输出）
- 引言 → quote-block 组件
- ... 其余组件同理

将组件 SVG 通过 transform="translate(x,y)" 放置到骨架的 content area 中。
组件内的 [占位符] 替换为实际数据和 CSS 变量引用。
详见 references/slide-components.md。
```

**Step 2.4 · 语义图标渲染（v3.1.2 新增）**

当 Visual Director 方案单要求"图标+短句"或页面需要图形化列表时，使用以下语义图标规范：

**图标来源优先级：**
1. **Unicode 符号**（首选，无需外部资源，渲染可靠）：
   - 警示/风险：⚠️ ▲ ✕ ✗
   - 成功/达标：✓ ✔ ✓
   - 禁止/拒绝：🚫 ✕ ⛔
   - 流程/步骤：→ ⟶ ⇢
   - 锁定/安全：🔒 ⚿
   - 搜索/发现：🔍 ⚲
   - 切割/分离：✂️ ⚔
   - 增长/上升：📈 ↑ ↗
   - 下降/减少：📉 ↓ ↘
   - 人员/组织：👤 👥
   - 时间/进度：⏱ ⚡
   - 货币/成本：💰 ¥
   - 文档/文件：📄 📋

2. **SVG 几何图形**（次选，当 Unicode 不满足语义时使用）：
   - 用 `<circle>` + `<text>` 制作编号圆圈（如①②③④⑤）
   - 用 `<rect>` + 圆角制作卡片图标
   - 用 `<polygon>` 制作箭头/警告三角

**图标渲染规范：**
- 图标区域尺寸：16×16px 或 20×20px
- 图标颜色：使用语义色（danger=#A85555, success=#5B8C6F, warning=#B89535, primary=#708FA3）
- 图标与文字间距：≥ 8px
- 禁止用无意义的纯色小方块（`<rect fill="#A85555" width="8" height="8">`）代替语义图标
- 每页图标风格统一：全用 Unicode 或全用 SVG 几何，不得混用

**Step 2.5 · SPC系品牌渲染（仅 SPC-01/SPC-02 页面）**

当版式为 SPC-01（封面）或 SPC-02（封底）时，执行品牌素材渲染：

```
1. 加载 references/svg-skeleton-spc.md 中的对应骨架
2. SPC-01：渲染 Logo（左上角 x=60,y=30,60×60）+ 品牌名(x=132,y=67) + 标题(x=640,y=350,54px) + 装饰线(x=540→740,y=390) + 副标题(x=640,y=440,28px) + 作者日期(x=640,y=650)
3. SPC-02：渲染 3个QR码(x=340/570/800,y=300,140×140) + slogan「慢一点，深一度」(x=640,y=520)
4. 内页（S/E/V/I/T系）不渲染任何品牌元素
```

**SPC 品牌素材嵌入规范：**

Logo 和二维码通过 SVG `<image>` 标签嵌入 base64 编码的图片：
```svg
<image x="[x]" y="[y]" width="[w]" height="[h]"
       href="data:image/png;base64,[base64_data]"
       preserveAspectRatio="xMidYMid meet"/>
```

素材来源和预检：
1. 从 brand_assets 配置读取素材文件路径
2. 确认素材已通过 `brand_validator.py` 色彩校验（Visual Director Phase 0 产出）
3. 读取素材文件 → 转为 base64 字符串 → 嵌入 SVG
4. 如素材文件缺失 → 留空该位置，在 QC 报告中标注原因

品牌素材坐标速查（详见 `references/svg-skeleton-spc.md` 坐标总表）：
- SPC-01 Logo：x=60, y=30, 60×60（左上角）
- SPC-01 品牌名：x=132, y=67, 16px
- SPC-01 标题：x=640, y=350, 54px
- SPC-01 装饰线：x=540→740, y=390
- SPC-01 副标题：x=640, y=440, 28px
- SPC-01 作者日期：x=640, y=650, 14px
- SPC-02 公众号QR：x=340, y=300, 140×140
- SPC-02 个人QR：x=570, y=300, 140×140
- SPC-02 网站QR：x=800, y=300, 140×140
- SPC-02 Slogan：x=640, y=520, 20px

**Step 3 · 填充内容**

从slide card提取：
- Action Title → 填入标题区（**必须是结论性陈述，不是话题标签**）
- Evidence Required → 从研究备忘录取数据，填入内容区
- So What → **必填，填入观点区（Viewpoint Zone）**

**观点区渲染规范（MANDATORY）：**

每页必须有一个视觉突出的"观点区"，让受众在3秒内抓住这页的核心结论。

| 版式系别 | 观点区位置 | 视觉处理 | 字号/样式 |
|---------|-----------|---------|----------|
| S系 / E系 | Chrome标题区下方，横跨全宽 | Primary色左侧竖线(4px) + 浅底色块(fill=#EDF2F7) | 15px Bold, near_black |
| V系 | 图表上方或右侧洞察面板顶部 | Accent色圆角标注框(rx=6) + "核心发现"小标签 | 14px SemiBold, near_black |
| I系 | 全屏居中或偏上 | 超大字号(≥40px) + 大面积留白，让结论本身成为视觉主角 | ≥40px Bold, brand_navy或white |
| T系 | 过渡页底部或居中 | 简洁一行式，配合章节标记 | 18px Regular, 灰色或白色 |
| SPC系 | 封面标题区 / 封底slogan区 | 封面：标题即观点；封底：slogan「慢一点，深一度」即观点 | 按版式骨架，参考 svg-skeleton-spc.md |

**硬性规则：**
- So What 字段为空时 → 回报 DeckStudio："Slide [X] 缺少 So What（观点），请 Architect 补充"
- 观点区不得与标题区视觉等同（字号/色块/位置必须有明显区分）
- 观点文案≤25字，必须是完整结论句（含主语+判断），禁止话题描述
- 观点区是Chrome的一部分（标准Chrome在标题下方，极简Chrome在内容区内）

**文案规则**（硬编码）：
- 信息密度按 design-system.md §6.5 的交付模式表执行（presenting/hybrid/reading）
- 每条bullet ≤ 1行，字数上限查 §6.5（hybrid默认≤20字）
- 用动词开头，避免抽象名词
- 数字用等宽字体 Consolas
- 货币格式：¥1,200,000（千分位）
- 百分比：37.5%

**Step 4 · 处理Data Gap**
```
Data Gap = 无 → 正常渲染
Data Gap ≠ 无 → 对应数据使用弱化表述（"预计"/"初步分析显示"）
              → 不标注具体数值，改用定性描述
```

**Step 5 · 图表渲染**（有图表的页面）
```
1. 从研究备忘录提取图表数据，整理为JSON格式
2. 调用 assets/chart_renderer.py 生成图表SVG片段
3. 将图表SVG嵌入到版式骨架的图表占位区
```

图表JSON格式：
```json
{
  "type": "bar|line|horizontal_bar|waterfall|area|lollipop|donut|kpi_card|multi_line|stacked_bar|radar|funnel|scatter|gauge|waffle|gantt",
  "title": "[图表标题]",
  "data": {
    "categories": ["A", "B", "C"],
    "series": [
      {"name": "系列1", "values": [100, 200, 150]},
      {"name": "系列2", "values": [80, 180, 220]}
    ]
  },
  "unit": "亿元",
  "source": "[数据来源]"
}
```

**图表渲染调用方式（chart_renderer.py）：**
```python
from chart_renderer import render_chart
chart_svg = render_chart(chart_config, theme=theme_tokens)
```
- `render_chart(config: dict, theme: dict = None) → str` — config为图表JSON配置，theme为_loader.py返回的主题token字典（可选），返回SVG片段字符串。
- chart_config 为上述图表JSON格式
- theme_tokens 来自 Visual Director 的主题适配（Phase 0）
- 输出为SVG片段，嵌入到版式骨架的图表占位区

**结构图渲染（diagram_renderer.py）：**
当 Visual Director 方案单的 Diagram Config 字段非空时，调用结构图引擎：
```python
from diagram_renderer import render_diagram
diagram_svg = render_diagram(diagram_config, theme=theme_tokens)
```
- diagram_config 来自方案单的 Diagram Config 字段
- theme_tokens 来自 Visual Director 的主题适配（Phase 0）
- 输出为SVG片段，嵌入到版式骨架的内容区（x:40-1240, y:100-690）

**技术图表语义规格消费（v2.3 新增）：**

当方案单包含 `Diagram Semantic Spec` 字段时，渲染必须严格遵守其中的语义约束：

| 字段 | 消费方式 |
|------|---------|
| `diagram_type` | 决定使用哪种图表模板（architecture/flowchart/sequence/data_flow/comparison_matrix/timeline） |
| `shape_vocabulary` | 每个节点的形状必须严格匹配 spec 中的映射（如"Database"必须用圆柱体，不能换成矩形） |
| `arrow_vocabulary` | 每条箭头的颜色、线宽、虚线模式必须匹配 spec 定义（如 control 流蓝色实线，write 流绿色虚线） |
| `layout_direction` | 布局方向（top_to_bottom / left_to_right） |
| `grid_alignment` | 所有节点坐标对齐 8px 网格 |
| `max_shape_variants` | 形状种类不超过 spec 限定值（默认 ≤3） |
| `label_max_words` | 节点标签字数不超过 spec 限定值（默认 ≤3 词） |

**技术图表视觉风格消费（v2.3 新增）：**

当方案单包含 `Diagram Style` 字段时，从 `references/visual-styles.md` 加载对应编号的风格参数：

1. 读取 `references/visual-styles.md` 中对应风格编号的完整参数表
2. 将风格参数应用到图表渲染的以下维度：
   - 背景色、节点填充色、节点描边色
   - 圆角值（rx）、阴影/发光效果
   - 标题/副标题字号和颜色
   - 容器样式（描边、虚线模式、标签样式）
   - 箭头宽度和各流类型颜色
   - 字体族
3. 如风格为 Glassmorphism（#5），需执行 PPTX 降级处理（半透明→实色）
4. 如风格为 Dark Luxury（#8），需 AI 手工生成 SVG（不走模板生成器）
5. 默认风格为 1（Flat Icon），无需额外加载

**技术图表渲染纪律（v2.3 新增）：**

渲染技术图表页时，必须遵守以下纪律（详见 `references/diagram-semantics.md` §2.2 和 `references/layout-impl-common.md` §13）：

- **正交路由优先：** L 形路径（水平+垂直）优于斜线直连，避免箭头穿越组件
- **PPTX 兼容箭头：** 必须用 `<polygon>` 画箭头头部，禁止使用 `<marker>` / `marker-end`（PPTX 转换不支持 SVG marker）
- **标签避让节点：** 箭头标签与节点 bounds 距离 ≥ 10px，使用 offset-first 策略
- **锚定边缘：** 箭头锚定在组件边缘（通过 anchor_point() 计算最近边缘点），非几何中心
- **平行箭头走不同走廊：** 间距 15-20px，避免多条箭头重叠
- **交叉跳跃弧：** 不可避免交叉时用 5px 半径半圆弧"跳过"
- **形状语义一致：** 同一语义概念全图使用同一形状（数据库=圆柱体，决策=菱形，不可混用）
- **8px 网格对齐：** 所有节点坐标对齐到 8px 网格

**Step 6 · 输出前自检**
```
□ 无未替换的占位符（SVG中无 [ 或 ]）
□ viewBox = 0 0 1280 720
□ 所有色值为hex格式，无rgb()/hsl()
□ 特殊字符已转义（& < > "）
□ 无禁用元素（饼图/3D/渐变/投影/纯黑）
□ 无 AI Slop 视觉模式（design-system.md §9.2 逐项检查）
□ 语义色场景有符号双通道
□ **文本溢出预检（v2.4 强制）**：
  对每个 <text> 元素执行：
    max_chars = floor(container_width / (font_size × 0.6))
    if len(text_content) > max_chars:
      → 自动拆行：插入 <tspan dy="1.4em"> 分段
      → 或回报 DeckStudio：请求 Architect 缩短文案
  参照 design-system-core.md §2.3 的字号-容器宽度表
□ 有数据来源标注
□ Chrome类型与版式系别匹配（I系/T系=极简，其余=标准）
□ PPTX兼容（无marker箭头/无group rotate/无\n换行）
□ **观点区已渲染**：So What 字段已转化为观点区，视觉突出度明显高于普通正文
□ **Action Title是结论句**：标题包含动词和判断，非话题描述（如"关于XX"则回报 DeckStudio，请求 Architect 补充）
□ **SPC品牌检查**（仅SPC页）：SPC-01仅含Logo+品牌名+标题+装饰线+副标题+作者日期（7个元素）；SPC-02仅含3个QR码+slogan；内页无品牌元素；品牌素材使用base64嵌入（非外部路径）；背景色=Brand-Navy(var(--c-navy))

**Chrome 完整性自检（v3.1.2 新增 · 标准Chrome页必做）：**
对于 S系/E系/V系 页面，逐项检查：
□ 顶部品牌蓝线存在？（`<rect x="0" y="0" width="1280" height="3" fill="...">`）
□ 页眉章节路径存在？（`<text x="40" y="22">CHAPTER XX / ...</text>`）
□ 页眉分割线存在？（`<line x1="40" y1="28" x2="1240" y2="28">`）
□ Action Title 竖线装饰存在？（`<rect x="40" y="36" width="3" height="52">`）
□ Action Title 文字存在？（`<text x="52" y="70" font-size="24" font-weight="bold">`）
□ 标题区底部分割线存在？（`<line x1="40" y1="94" x2="1240" y2="94">`）
□ 页脚分割线存在？（`<line x1="40" y1="692" x2="1240" y2="692">`）
□ 页码存在？（`<text x="1240" y="710" text-anchor="end">N / M</text>`）
□ 来源标注存在？（`<text x="40" y="710">来源：...</text>`）

**如以上任一检查项缺失 → 该页 Chrome 不完整，必须补全后才可输出。**
禁止以"该页特殊"为由跳过 Chrome 元素。所有标准Chrome页必须使用统一模板。
```

**Step 7 · Design Pre-Check（设计前置检查，每页渲染前必须执行）**

在 Step 1-6 之前，对当前页先执行以下预检：

```
Design Pre-Check 清单：
□ 版式选择合理性：Recommended Layout 是否与 Visual Protagonist 匹配？
  （如 Visual Protagonist 是"数据图表"，是否选了 V系版式？）
□ 信息密度预判：当前页 Evidence 条数 × 每条字数 是否超出该版式在
  design-system.md §6 中标注的信息密度范围？超出则考虑拆页或精简。
□ 叙事节奏检查：前2页是否已使用同系别版式？是 → 换版式。
□ 图表必要性：本页是否有定量数据？有 → 必须调用 chart_renderer.py，
  不得用纯文字替代图表。
□ 数据完整性：Evidence Required 中所有 D## 引用在研究备忘录中是否存在？
  不存在 → 标注 Data Gap，不编造。
□ 色彩冲突：当前页是否有语义色场景（success/warning/danger）？
  有 → 确认颜色+符号双通道已规划。
```

Pre-Check 不通过时：调整版式选择或内容规划后再进入 Step 1。最多调整 2 次。仍有问题标注原因继续渲染。

**Step 8 · 内容填充率检查**

每页渲染完成后，评估内容区（y=100~680, 580px）的视觉填充率：

| 系别 | 最低填充率 | 不足时的补救措施 |
|------|-----------|----------------|
| S系（Structure） | ≥ 65% | 添加callout框、数据标注卡、辅助说明区域 |
| E系（Explain） | ≥ 55% | 添加注释框、层次间连接标注、右侧数据面板 |
| V系（Evidence） | ≥ 70% | 扩展图表区域、添加洞察面板、补充数据表 |
| I系/T系（Impact/Transition） | ≥ 25% | 这些系别天然大量留白，不做强制 |
| SPC系 | ≥ 30% | 封面/封底天然留白，不做强制 |

填充率不足时的优先级：
1. 首先检查 Architect 的 Content Depth 字段是否已充分利用
2. 添加数据标注卡片（浅底卡片 + 品牌色边框 + 关键数字）
3. 添加辅助说明区域（灰色背景 + 补充论据）
4. 如仍不足，回报 DeckStudio，请求 Architect 补充内容（不自行编造）

### Phase 2.5 · 风格锚点一致性（v3.0 增强）

> 灵感来源：baoyu-xhs-images 参考图链机制。首屏渲染后提取视觉参数作为"风格锚点"，
> 后续页面必须与锚点对齐，Compass 在 L3 审查时验证一致性。

**风格锚点提取（首屏渲染完成后立即执行）：**

从第一页内容页（非 SPC）的 SVG 中提取以下视觉参数：

```
style-anchors.json:
{
  "anchor_page": 2,                    # 锚点页码
  "spacing_rhythm": {
    "card_gap": 20,                    # 卡片间距（px）
    "card_padding": 16,                # 卡片内边距
    "bullet_spacing": 24,              # 要点行距
    "section_gap": 30,                 # 区块间距
  },
  "shape_language": {
    "card_rx": 4,                      # 卡片圆角
    "button_rx": 2,                    # 按钮圆角
    "accent_line_width": 3,            # 强调线宽度
    "card_stroke_width": 0.5,          # 卡片描边宽度
  },
  "typography_rhythm": {
    "title_size": 24,                  # Action Title 字号
    "body_size": 14,                   # 正文字号
    "caption_size": 12,                # 注释字号
    "kpi_value_size": 28,              # KPI 数值字号
    "line_height_ratio": 1.5,          # 行高比
  },
  "visual_density": {
    "avg_fill_rate": 0.65,             # 平均填充率
    "whitespace_ratio": 0.35,          # 留白比例
    "element_count_avg": 12,           # 平均每页元素数
  },
  "color_usage": {
    "primary_usage": "accent_bar+links",  # 主色使用场景
    "secondary_usage": "card_bg+fills",   # 辅色使用场景
    "contrast_strategy": "light_bg_dark_text" # 对比策略
  }
}
```

**风格锚点执行规则：**

后续页面渲染时，以下参数必须与锚点对齐（允许 ±10% 偏差）：
- 间距系统：card_gap, card_padding, bullet_spacing, section_gap
- 形状语言：card_rx, accent_line_width, card_stroke_width
- 字号系统：同类型元素字号必须一致（如所有 Action Title 必须 24px）

以下参数允许自由变化（由页面内容决定）：
- 具体坐标位置（由 layout_solver 计算）
- 元素数量（由内容量决定）
- 图表尺寸（由数据量决定）

**风格锚点记录：**
```bash
# 首屏渲染后自动记录（由 slide_render_log.py 管理）
# 写入临时 JSON 文件后调用
echo '{"style_anchors": {...}}' > temp_anchors.json
python assets/slide_render_log.py update <page> temp_anchors.json <output_dir>
```

**Compass L3 一致性检查（新增检查项）：**
Compass 在 L3 视觉审查时，对每页执行以下锚点一致性检查：
- 间距偏差 > 10% → warning
- 圆角不一致 → warning
- 字号不匹配（同类型元素） → error
- 填充率偏差 > 20% → info（允许内容密度自然变化）
- 对比策略反转（如某页突然变成深色底）→ 检查是否为有意的 I/T 系列页面

**降级策略：**
- 如果首屏渲染失败或风格锚点提取失败 → 回退到主题预设值（design-system-core.md 中的默认值）
- 如果某页因内容特殊性需要偏离锚点（如 I 系列冲击力页面）→ 在 slide card 中标注 `"style_override": true`，Compass 跳过该页的锚点一致性检查

### Phase 2.8 · 编辑式生成（v3.0 增强 · 可选路径）

当 `references/golden-samples/` 中存在高质量样本时，优先使用编辑式生成替代从零渲染：

```bash
# 匹配最佳样本
python assets/sample_editor.py match --target '<content_features_json>' --json
# 基于样本生成新页面
python assets/sample_editor.py generate --sample <sample_id> --content '<content_json>' --json
```

编辑式生成从黄金样本出发，通过 7 种编辑操作（text_replace, element_remove, element_duplicate, resize, reposition, style_override, chart_swap）适配新内容，保留专业设计师的布局智慧。

**启用条件（满足任一项即可尝试）：**
- `references/golden-samples/` 目录非空且包含与当前页面版式系别匹配的样本
- Visual Director 方案单中 Special Notes 标注 `use_golden_sample: true`
- 用户对草稿预览（Phase 1.8）的反馈为"方向对但不够精致"

**与标准渲染路径的关系：**
- 编辑式生成是 Phase 2 标准渲染路径的**替代方案**，不是补充
- 匹配成功 → 走编辑式路径（跳过 Step 1-6，直接基于样本编辑生成 SVG）
- 匹配失败（无合适样本或匹配度 < 0.7）→ 回退到标准渲染路径
- 编辑式生成仍需通过 Step 6 输出前自检和 Phase 2.5 风格锚点一致性检查

### Phase 3 · 批量输出

每完成3页，输出中间确认：
```
已完成第[X]-[X+2]页。请查看SVG预览。
有问题请告知，确认后继续。
```

全部完成后生成 `preview.html`（所有SVG的缩略图排列）。

**渲染日志汇总（v3.0 新增）：**
Phase 3 批量输出完成后，立即执行渲染日志汇总，生成包含风格锚点、各页渲染状态、错误统计等完整信息的 `render-logs/_summary.json`：
```bash
python assets/slide_render_log.py summary <output_dir>
```
汇总文件供后续 Compass QC 审查、局部重做、以及下次渲染的风格锚点复用使用。

### Phase 4 · PPTX转换

使用 Aham PPT 的 `svg_to_pptx` 工具链将 SVG 源文件转换为原生可编辑 PPTX：

```python
# 工具链位置（从 Aham PPT skill 引入）
# assets/svg_to_pptx/          ← 14个Python文件（含__init__.py），145KB
#   pptx_builder.py            ← 核心：SVG→DrawingML XML→PPTX
#   drawingml_converter.py     ← SVG元素→DrawingML形状转换
#   drawingml_elements.py      ← 形状元素定义
#   drawingml_styles.py        ← 样式映射
#   drawingml_paths.py         ← 路径转换
#   pptx_notes.py              ← Speaker Notes写入

# 调用方式：
from svg_to_pptx_wrapper import svg_to_native_pptx
svg_to_native_pptx(
    svg_files=["slide_01.svg", "slide_02.svg", ...],
    output_path="output.pptx",
    canvas_format="auto",
    notes=ghost_deck_speaker_notes  # dict: {slide_index: notes_text}
)
```

**工具链工作原理：** SVG → DrawingML XML → 注入PPTX ZIP结构 → 原生可编辑PPTX。
这不是通过 python-pptx 的 Shape API 重建，而是直接写入 OOXML 层，保留 SVG 中的精确坐标和样式。

**依赖：** 需要 Aham PPT skill 已安装（`~/.qoderwork/skills/aham-ppt/`），或将其 `assets/svg_to_pptx/` 复制到本skill的 `assets/` 目录下。

**转换硬性底线**：
- 所有文字必须可编辑（TextBox，非图片）
- 所有形状必须独立可选中（非flatten）
- 图表优先用 chart_renderer.py 生成原生SVG图表，再通过 svg_to_pptx 转换
- 转换出问题时，回去改SVG源文件，重新转换
- 禁止将SVG作为图片嵌入PPTX——必须转为原生形状

---

## E系架构图渲染规范

**渲染路径选择：**
- **优先使用 diagram_renderer.py**：当 Architect/Visual Director 的方案单包含 Diagram Config（JSON配置）时，直接调用 `render_diagram(config, theme=tokens)` 生成SVG片段
- **回退到手工SVG**：当方案单未提供 Diagram Config 时，按以下手工渲染规范执行

E-03 层次架构图是咨询报告中最常见的专业版式，必须做到简洁、美观、专业。

### 层间关系表达
- 连接线使用 **L型折线**（水平+垂直），不用斜线直连
- 折线转角处不加圆点，保持干净利落
- 箭头用 `<polygon>` 画小三角，大小 6×4px

### 层级视觉区分
- 从上到下颜色递进：Primary（顶层）→ Secondary（中层）→ Accent 或 Primary-Light（底层）
- 顶层用实色填充（品牌主色），体现"决策层"的重量感
- 中间层用实色填充（辅助色），体现"执行层"
- 底层用浅底卡片（fill=#F3F5F7, stroke=#708FA3）+ 品牌色边框，体现"基础层"

### 层内子模块
- 子模块用浅底卡片：`fill="#F3F5F7" stroke="#D1D5DB" stroke-width="0.5"`
- 子模块文字居中对齐，字号 12-14px
- 子模块间距 ≥ 15px，模块内边距 ≥ 12px

### 层标签
- 每层左侧（x=40~100）放置层标签：`font-size=11, letter-spacing=2, fill=#9CA3AF`
- 层标签竖向居中对应该层区域
- 格式："L1 · 基础设施层" / "L2 · 能力层" / "L3 · 编排层"

### 右侧注释区
- 架构图右侧（x=900~1240）可放置注释面板
- 注释面板用浅底卡片（fill=#F3F5F7）
- 内容为关键数据点或架构说明，字号12-14px

---

## 上下文管理

为防止context溢出，执行以下策略（详见 Phase 1.5 按需加载策略）：

| 操作 | 说明 |
|------|------|
| 按需加载 | 按 Phase 1.5 最小加载集执行：core + common + 当前系别骨架/版式，不加载全量 ~150KB（节省 65-75%） |
| 逐页卸载 | 完成一页后，在内部"释放"该页的骨架内容（切换系别时释放旧系别文件） |
| 数据预取 | 从研究备忘录预取当前页需要的数据点，不加载全量备忘录 |
| 分批输出 | 每3页一批，中间不累积历史SVG代码 |

---

## 局部重做支持

用户指出某页问题后：
1. 重新加载该页的slide card和设计参数
2. **加载风格锚点**（v3.0 新增）：从 `render-logs/_summary.json` 读取当前 deck 的风格锚点数据，确保重渲染的页面与其余页面的间距、圆角、字号等视觉参数保持一致。如 `render-logs/_summary.json` 不存在（如从未执行过完整渲染），则从 `design-system-core.md` 加载默认值。
3. 重新生成该页SVG（不影响其他页面）
4. 重新运行输出前自检
5. 重新生成 preview.html

### 增量修复模式（Compass 回退时）

当 DeckStudio 传递 Compass QC 报告的修复指令时，SlideWright 进入增量修复模式：

1. **解析修复指令**：从 QC Report 的"严重问题"中提取修复粒度
2. **元素级修复**：直接在已有 SVG 文件中替换指定属性（不重新渲染整页）
3. **组件级修复**：重新调用 chart_renderer 或 diagram_renderer 生成组件，替换 SVG 中对应区域
4. **输出修复日志**：在 `errors.md` 中追加修复记录（修复前/后的值对比）

**修复标记：** 增量修复的元素添加 `data-fixed="true"` 属性，供 Compass 二次审查时快速定位。

---

## Speaker Notes 输出

当 Architect 的 slide card 包含 `Speaker Notes` 字段时，SlideWright 在 PPTX 输出阶段将其写入幻灯片的 `<p:notes>` 元素。

**规则：**
- 纯文本，无 Markdown 标记
- 每条 note ≤ 50字
- presenting 模式下每页必须有 notes，hybrid/reading 可选
- SVG 预览中不显示 notes（只在 PPTX 中可见）

---

## 失败优雅降级（v2.1 增强）

### 三层容错机制

**Layer 1 · 预转换校验（Phase 4 之前）**

每页 SVG 渲染完成后、PPTX 转换前，执行以下校验：

| 检查项 | 判定标准 | 失败处理 |
|--------|---------|---------|
| 坐标溢出 | 任何元素超出画布 (0,0)~(1280,720) | ⚠️ 标记并裁剪溢出坐标 |
| 字体可用性 | font-family 值是否在 design-system §2.1 定义范围内 | ❌ 替换为 --font-body 默认值 |
| 色值合规 | fill/stroke 是否来自设计系统色板（hex 格式） | ❌ 替换为最接近的色板色 |
| SVG 语法 | XML 是否 well-formed，无重复 id | ❌ 尝试自动修复；修复失败则标记该页为降级 |
| 禁用元素 | 是否包含渐变/3D/投影/饼图/emoji/marker-end | ❌ 移除禁用元素并记录 |

**Layer 2 · 元素级降级（PPTX 转换中）**

单个 SVG 元素转换失败时，**跳过该元素**而非中断整页：

| 元素类型 | 转换失败时 | 降级表现 |
|---------|-----------|---------|
| `<text>` | 字体/特殊字符无法转换 | 用纯 ASCII 替换，标注"[字体降级]" |
| `<rect>`/`<circle>` | 形状转换异常 | 跳过该形状，保留页面其余部分 |
| `<path>` | 路径过于复杂无法转换 | 简化为直线近似，标注"[路径简化]" |
| 图表整体 | chart_renderer 返回错误 | 插入红色文字占位："图表渲染失败：[原因]" |
| 品牌素材 | base64 解码失败或尺寸超限 | 插入灰色占位框 + "[品牌素材加载失败]" |

**Layer 3 · 页面级降级（整页失败时）**

整页转换失败时，生成**最小化降级页**：

```svg
<!-- 降级页模板 -->
<svg viewBox="0 0 1280 720" xmlns="http://www.w3.org/2000/svg">
  <rect width="1280" height="720" fill="#F3F5F7"/>
  <text x="640" y="340" text-anchor="middle" font-family="Microsoft YaHei"
        font-size="18" fill="#A85555">⚠ 第 [N] 页渲染失败</text>
  <text x="640" y="380" text-anchor="middle" font-family="Microsoft YaHei"
        font-size="14" fill="#6B7280">原因：[具体原因]</text>
  <text x="640" y="410" text-anchor="middle" font-family="Microsoft YaHei"
        font-size="14" fill="#6B7280">该页已从输出中排除，其余页面正常</text>
</svg>
```

### 错误报告格式（errors.md）

```markdown
# Render Errors · [项目名称] · [日期]

## 汇总
- 总页数：[N]
- 成功页数：[X]
- 降级页数：[Y]（部分元素跳过）
- 失败页数：[Z]（整页降级）

## 详细错误

| # | 页面 | 阶段 | 元素 | 错误原因 | 处理方式 |
|---|------|------|------|---------|---------|
| 1 | P03 | 预检 | `<text>` x=1300 | 坐标溢出(x>1280) | 裁剪至x=1240 |
| 2 | P07 | 转换 | `<path>` 图表曲线 | 路径复杂度超限 | 路径简化为折线 |
| 3 | P11 | 渲染 | chart_renderer | 数据为空 | 红色占位文字 |
```

### 核心原则

- **不阻塞**后续页面渲染——一个元素/一页的失败不影响全局
- **不造假**——不生成占位图或假数据，失败就是失败
- **可追溯**——所有降级/跳过操作都记录在 errors.md 中，Compass 审查时可读取

---

## 进度 Echo

每完成一个阶段，向用户输出单行中文进度（参考 sn-ppt-standard 的进度协议）：

| 阶段 | 输出示例 |
|------|---------|
| Phase 1 完成 | `[加载] 设计参数 ✓ 主色 #708FA3` |
| Phase 2 单页 | `[渲染] Slide 3/12 ✓` 或 `[渲染] Slide 3/12 ✗ 图表数据缺失` |
| Phase 3 完成 | `[输出] preview.html ✓（12页）` |
| Phase 4 完成 | `[PPTX] output.pptx ✓（12/12页）` 或 `[PPTX] ✗ 转换失败` |

30秒无输出 = 异常，必须给出进度说明。

---

## 与上下游的接口

| 下游 | 输出 | 说明 |
|------|------|------|
| Compass | SVG文件集 + Ghost Deck + 研究备忘录 + 视觉方案单 + preview.html + PPTX文件（如转换成功） | Compass 执行 L1/L2/L3 三重审查 |

---

*SlideWright v1.7 (v3.0 风格锚点增强) · Sloth-DeckStudio-Den · 2026-06-05*
