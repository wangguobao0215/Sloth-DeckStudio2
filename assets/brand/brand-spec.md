# [品牌名] · Brand Spec

> 采集日期：YYYY-MM-DD
> 资产来源：<列出下载来源>
> 资产完整度：<完整 / 部分 / 推断>
> 采集人：DeckStudio Agent

---

## 核心资产（一等公民）

### Logo
- 主版本：`assets/brand/logo.svg` 或 `logo.png`
- 反色版（深底用）：`assets/brand/logo-white.svg` 或 `logo-white.png`
- 透明背景：<是/否>（PNG 必须处理为透明底）
- 使用场景：SPC-01 封面左上角 / SPC-04 封底（如需要）
- 禁用变形：不能拉伸 / 改色 / 加描边 / 去背景不彻底

### 二维码（数字品牌必备）
- 公众号 QR：`assets/brand/wechat-official-qr.png`
- 个人微信 QR：`assets/brand/wechat-personal-qr.png`
- 网站 QR：`assets/brand/website-qr.png`
- **必须核实**：每个 QR 扫码测试确认跳转正确

### 产品图（实体产品必填）
- 主视角：`assets/brand/product-hero.png`
- 细节图：`assets/brand/product-detail-1.png` / `product-detail-2.png`
- 场景图：`assets/brand/product-scene.png`
- 分辨率要求：≥2000px（印刷/大屏场景 ≥3000px）

### UI 截图（数字产品必填）
- 主页：`assets/brand/ui-home.png`
- 核心功能：`assets/brand/ui-feature-*.png`
- 版本确认：是最新版本，非旧版截图

---

## 辅助资产

### 色板
- Primary: #XXXXXX <来源标注>
- Background: #XXXXXX
- Ink: #XXXXXX
- Accent: #XXXXXX
- 禁用色：<品牌明确不用的色系>

### 字型
- Display: <标题字体>
- Body: <正文字体>
- Mono（数据 HUD 用）: <等宽字体>

### 签名细节
- <哪些细节是「120% 做到」的>

### 禁区
- <明确不能做的>

### 气质关键词
- <3-5 个形容词>

---

## 资产质量评分

| 资产 | 分辨率 | 版权 | 气质契合 | 构图一致性 | 叙事能力 | 总分 | 决策 |
|------|--------|------|----------|-----------|----------|------|------|
| Logo | /10 | /10 | /10 | /10 | /10 | /50→/10 | 用/不用/替换 |
| 产品图-hero | /10 | /10 | /10 | /10 | /10 | /50→/10 | 用/不用/替换 |
| UI-home | /10 | /10 | /10 | /10 | /10 | /50→/10 | 用/不用/替换 |

---

## 检查清单（渲染前必过）

- [ ] Logo 存在且可打开
- [ ] Logo 透明背景已处理（PNG）
- [ ] 所有 QR 码扫码验证通过
- [ ] 色值已提取并记录（grep 来源验证）
- [ ] brand-spec.md 已写入 `assets/brand/`
- [ ] CSS 变量从 spec 注入：`var(--brand-primary)` 等
