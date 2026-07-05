# Changelog

All notable changes to this project are documented in this file.

## [3.3.0] - 2026-07-05

### Added

- **技术图表能力升级（v3.3.0）**：原生支持 6 种技术图表类型——架构图、流程图、时序图、数据流图、对比矩阵、时间线，基于 shape-arrow 语义系统直接输出为 PPT 页面
- **主题色保持规则**：guizang 融合主题（ink-classic / indigo-porcelain / forest-ink / kraft-paper / dune）的 surface 页面底色为美学核心，渲染时严禁修改；如需调整对比度仅可通过文字色实现
- **品牌资产强制绑定规则**：guizang 融合主题在保持原始背景色的同时，必须强制使用树懒老K品牌资产；SPC-01 封面放置透明版 Logo（`assets/brand/sloth-logo.png`），SPC-04 封底放置 slogan + 3 个二维码
- Compass L3 审查新增「主题色保持」与「品牌资产完整性」检查项

### Changed

- 全部 5 套 guizang 主题 YAML 头部补充「原色保持警告」与「品牌资产强制」注释
- SKILL.md 品牌资产配置章节补充 guizang 主题 SPC 页面布局规范（Logo 位置、二维码排列、SVG 滤镜适配方式）

## [3.2.0] - 2026-06-08

### Added

- **吸收 fireworks-tech-graph 与 huashu-design 能力**：扩展图形渲染与视觉设计能力边界
- Design Direction Advisor：3 种视觉风格变体（classic / modern / experimental）供用户选择
- Playwright 截图验证：Compass L3 审查前自动生成页面截图并验证渲染正确性
- `deck_stage.js` 浏览器演示引擎：Web Component + 键盘导航 + 演讲者备注
- Tweaks System：交付后无需重新渲染即可调整视觉参数

### Changed

- SKILL.md 拆分：从 1028 行精简至 502 行，拆分为 10 个 reference 文件以降低 token 消耗

## [3.1.3] - 2026-06-14

### Added — 主题体系扩展（融合 guizang-ppt-skill 五套配色）

- **新增 5 套「电子杂志 × 电子墨水」主题预设**，融合自歸藏 guizang-ppt-skill 的经典配色体系：
  - `ink-classic`（墨水经典）：纯墨黑 #0A0A0B + 暖米白 #F1EFEA，Monocle 杂志感，通用默认
  - `indigo-porcelain`（靛蓝瓷）：深靛蓝 #0A1F3D + 瓷白 #F1F3F5，学术期刊感，适合科技/研究/数据
  - `forest-ink`（森林墨）：深森林绿 #1A2E1F + 象牙白 #F5F1E8，国家地理感，适合自然/文化/非虚构
  - `kraft-paper`（牛皮纸）：深棕 #2A1E13 + 暖米 #EEDFC7，老笔记本感，适合人文/历史/文学
  - `dune`（沙丘）：炭灰 #1F1A14 + 沙色 #F0E6D2，建筑图册感，适合艺术/设计/创意/时尚
- 全部 5 套主题统一使用：衬线标题（Noto Serif SC）+ 非衬线正文 + 编辑装饰风格 + 极小圆角 2px + 宽松间距
- **主题总数从 5 套扩展到 10 套**：咨询级 3 套 + 发布会 1 套 + 杂志风 6 套
- SKILL.md Step 1 主题选择列表同步更新，按场景分类呈现
- **新增「主题色保持规则」文档约束**：SKILL.md、_schema.md 及全部 5 套 guizang 主题 YAML 头部均添加原色保持警告——surface 页面底色为美学核心，渲染时严禁修改，对比度调整仅可通过文字色实现
- **新增「品牌资产强制绑定」规则**：guizang 融合主题（5套）在保持原始背景色的同时，必须强制使用树懒老K品牌资产。SPC-01 封面放置透明版 Logo（`assets/brand/sloth-logo.png`，RGBA 透明底），SPC-04 封底放置 slogan + 3 个二维码。禁止以「风格不符」为由跳过品牌资产渲染

---

## [3.1.2] - 2026-06-07

### Added
- Core Asset Protocol: 5-step brand asset acquisition with quality gate "5-10-2-8"
- PPTX transparent downgrade strategy (PDF for fidelity / editable PPTX for compatibility)
- Junior Designer workflow: Assumptions → Components → Polish → Verify
- `deck_index.html`: thumbnail overview wall with keyboard navigation

### Changed
- Brand asset spec template: `assets/brand/brand-spec.md`

## [3.1.1] - 2026-06-05

### Fixed
- SPC-01 Logo: 60x60 → 75x75, must use transparent PNG
- SPC-01 Brand name: 16px/400 → ≥22px/600 with letter-spacing
- SPC-04 Back cover: simplified to slogan + 3 QR codes only
- SPC-03 Viewpoint page: removed brand tagline, right-aligned attribution
- Unified chapter page template with precise coordinates

## [3.1.0] - 2026-06-05

### Added
- Elastic page count system for dynamic content adaptation
- Stage isolation enforcement between pipeline phases
- Token budget optimization across all stages
- Auto-archive to knowledge base directory (Step 7.5)

## [3.0.1] - 2026-06-05

### Changed
- Cross-cutting consistency audit aligned with Sloth-Eido Family Convention
- Unified font stack to Microsoft YaHei
- Removed source text from slide footers

## [2.5.0] - 2026-06-04

### Added
- Automation foundation for pipeline orchestration
- Content quality enforcement rules
- Brand symbol system (avatar + QR code integration)

## [2.4.0] - 2026-06-03

### Fixed
- Rendering correctness improvements
- Research depth enhancement for DeepScout
- Narrative intelligence upgrades
- Pipeline reliability fixes

## [2.3.0] - 2026-06-02

### Added
- Automated validation framework
- Accessibility audit system
- Expanded slide component library
- Test suite expansion

## [2.2.0] - 2026-06-01

### Added
- Context lazy-loading for token optimization
- Draft preview capability
- Incremental repair mode
- Slide component system

## [2.1.0] - 2026-05-31

### Changed
- Version bump and CHANGELOG format standardization

## [2.0.0] - 2026-05-30

### Added
- Initial release of Sloth-DeckStudio-Den with five-stage pipeline
