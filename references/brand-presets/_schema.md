# Theme Descriptor Schema

> 主题描述符规范。每个主题仅需一个 ~2KB YAML 文件即可定义完整视觉身份。
> 通用约束（版式骨架、坐标系、质检规则、反AI Slop纪律）保持不变，
> 主题仅覆盖"可变层"：色板、字体、装饰风格、图表配色、间距偏好。

## 字段定义

### theme (必填)
| 字段 | 类型 | 说明 |
|------|------|------|
| name | string | 主题标识符（英文kebab-case） |
| label | string | 主题显示名称（中文） |
| mood | string | 视觉情绪关键词（逗号分隔） |
| description | string | 一句话描述适用场景 |

### tokens.color (必填)
| 字段 | 类型 | 说明 |
|------|------|------|
| primary | hex | 主色。标题装饰线、强调色块、图表第1系列 |
| primary-dk | hex | 深色变体。深色背景、hover态 |
| primary-lt | hex | 浅色变体。浅底卡片、低值系列 |
| secondary | hex | 辅助色。图表第2系列 |
| accent | hex | 点缀色。关键数据高亮、图表第3系列 |
| near-black | hex | 最深色（禁止纯黑#000000） |
| dark-gray | hex | 正文标题色 |
| body | hex | 正文内容色 |
| medium | hex | 次要说明文字 |
| light | hex | 注释、脚注 |
| border | hex | 分割线、卡片边框 |
| surface | hex | 页面底色 |
| white | hex | 卡片底色、标准背景 |
| success | hex | 正向语义色 |
| warning | hex | 警告语义色 |
| danger | hex | 异常语义色 |

### tokens.font (必填)
| 字段 | 类型 | 说明 |
|------|------|------|
| heading.family | string | 标题字体族 |
| heading.weight | number | 标题字重（400/700/900） |
| body.family | string | 正文字体族 |
| body.weight | number | 正文字重（默认400） |
| mono.family | string | 等宽/数字字体族 |

### tokens.shape (必填)
| 字段 | 类型 | 说明 |
|------|------|------|
| border-radius | number(px) | 全局圆角半径。0=直角，2=微圆，8=圆角 |
| decoration | enum | 装饰风格：none / geometric / organic / editorial |
| accent-line-width | number(px) | 品牌色竖线宽度 |
| card-stroke-width | number(px) | 卡片边框宽度 |

### tokens.chart-palette (必填)
hex数组，6色，按系列顺序使用。覆盖默认的SERIES_COLORS。

### tokens.rhythm (可选)
| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| content-padding | number(px) | 40 | 内容区左右内边距 |
| element-gap | number(px) | 20 | 元素间标准间距 |
| line-height | number | 1.5 | 正文行高 |
| card-padding | number(px) | 16 | 卡片内边距 |

### tokens.chart-affinity (可选)

主题对各图表类型的视觉适配度评级。Visual Director 在图表决策树中参考此字段，优先推荐 excellent/good 的类型。

| 字段 | 类型 | 说明 |
|------|------|------|
| excellent | string[] | 与该主题视觉风格高度契合的图表类型 |
| good | string[] | 适配良好、无视觉冲突的图表类型 |
| fair | string[] | 可用但需注意配色/造型调整的图表类型 |
| poor | string[] | 与主题风格冲突、应尽量避免的图表类型 |

评级依据：
- **色板饱和度**：高饱和主题（tech-keynote）适合 radar/gauge 等面积填充型；低饱和主题（consulting-classic）适合 lollipop/waterfall 等线条型
- **装饰风格**：decoration=none 主题不适合需要大量装饰的 waffle/donut；decoration=geometric 主题天然适配 radar/gauge
- **深浅色模式**：深色主题（tech-keynote）的 scatter/donut 需要特殊色值处理；浅色主题无此限制
- **字体风格**：衬线标题主题（editorial-magazine）与数据密集图表（stacked_bar/gantt）的标注字体可能冲突

### overrides (可选)
键值对，覆盖design-system.md中的特定参数。
例如：`"background-deep": "#0D1117"` 覆盖深色页背景色。

## 加载规则

1. Step 1 用户选择主题（或提供品牌色自动生成）
2. Visual Director Phase 0 加载对应 YAML（~2KB）
3. 执行 token 映射：YAML tokens → CSS 变量 → chart_renderer 配色参数
4. 所有后续渲染自动适配，骨架/坐标/规则不变

## 原色保持原则

1. **YAML 定义即唯一真相。** 主题描述符中声明的所有颜色值（尤其是 `surface` 页面底色、`primary` 主色、`white` 卡片底色）是主题美学身份的核心，渲染引擎必须严格按定义使用，禁止任何形式的自动调整、覆盖或"智能适配"。
2. **guizang 融合主题特殊保护。** `ink-classic` / `indigo-porcelain` / `forest-ink` / `kraft-paper` / `dune` 五套主题融合自 guizang-ppt-skill，其原始背景色（surface）是美学灵魂——如 kraft-paper 的暖米 `#EEDFC7`、dune 的沙色 `#F0E6D2`——任何渲染步骤均不得修改。
3. **对比度调整不触碰背景。** 如需优化可读性，通过调整文字色（body / dark-gray / medium / light）实现，禁止修改 surface 或 white。
4. **原有主题不受影响。** `consulting-classic` / `corporate-clean` / `data-story` / `editorial-magazine` / `tech-keynote` 五套原有主题保持原样。

## Token 映射表

| YAML 路径 | → CSS 变量 | → chart_renderer 参数 |
|-----------|-----------|---------------------|
| tokens.color.primary | --c-primary | COLORS["primary"] |
| tokens.color.primary-dk | --c-primary-dk | COLORS["primary_dk"] |
| tokens.color.primary-lt | --c-primary-lt | COLORS["primary_lt"] |
| tokens.color.secondary | --c-secondary | COLORS["secondary"] |
| tokens.color.accent | --c-accent | COLORS["accent"] |
| tokens.color.near-black | --c-near-black | COLORS["near_black"] |
| tokens.color.dark-gray | --c-dark-gray | COLORS["dark_gray"] |
| tokens.color.body | --c-body | COLORS["body"] |
| tokens.color.medium | --c-medium | COLORS["medium"] |
| tokens.color.light | --c-light | COLORS["light"] |
| tokens.color.border | --c-border | COLORS["border"] |
| tokens.color.surface | --c-surface | COLORS["surface"] |
| tokens.color.white | --c-white | COLORS["white"] |
| tokens.font.heading.family | — | FONT_HEADING |
| tokens.font.body.family | — | FONT_BODY |
| tokens.font.mono.family | — | FONT_MONO |
| tokens.chart-palette | — | SERIES_COLORS |
