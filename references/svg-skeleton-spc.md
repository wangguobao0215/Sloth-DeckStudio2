# SVG Skeletons · SPC系 · Special 特殊页（封面/封底）

> 使用方式：复制对应骨架 → 替换所有 `[占位符]` → 不改坐标。
> CSS变量声明见 `svg-skeletons.md` 主文件。
>
> **简化设计（v2.1）：** SPC-01 封面仅含 Logo + 标题 + 作者/日期；SPC-02 封底仅含 3个二维码 + 品牌口号。
> 单一模式，无双模式切换。品牌资产（Logo/二维码）仅出现在封面和封底。

---

## SPC-01 封面页

```svg
<!-- ═══ SPC-01 封面 ═══ -->

<!-- 品牌深蓝底（Brand-Navy，非Primary） -->
<rect width="1280" height="720" fill="var(--c-navy)"/>

<!-- Logo（左上角，60×60） -->
<image x="60" y="30" width="60" height="60"
       href="[logo_base64]" preserveAspectRatio="xMidYMid meet"/>

<!-- 品牌名（与Logo中线对齐） -->
<text x="132" y="67" font-family="var(--font-body)"
      font-size="16" fill="var(--c-white)" fill-opacity="0.85">树懒老K AI 研习社</text>

<!-- 主标题（宋体54px，白色，居中） -->
<text x="640" y="350" text-anchor="middle" font-family="var(--font-title)"
      font-size="54" font-weight="bold" fill="var(--c-white)">[title]</text>

<!-- 装饰线 -->
<line x1="540" y1="390" x2="740" y2="390"
      stroke="var(--c-white)" stroke-width="1.5" stroke-opacity="0.3"/>

<!-- 副标题（黑体28px，品牌浅蓝，居中） -->
<text x="640" y="440" text-anchor="middle" font-family="var(--font-body)"
      font-size="28" fill="var(--c-primary-lt)">[subtitle]</text>

<!-- 报告人 · 日期（黑体14px，白色半透，居中） -->
<text x="640" y="650" text-anchor="middle" font-family="var(--font-body)"
      font-size="14" fill="var(--c-white)" fill-opacity="0.7">报告人：树懒老K · 2026-06-05</text>
```

---

## SPC-02 封底页

```svg
<!-- ═══ SPC-02 封底 ═══ -->

<!-- 品牌深蓝底 -->
<rect width="1280" height="720" fill="var(--c-navy)"/>

<!-- 三个二维码（140×140，等距排列） -->
<image x="340" y="300" width="140" height="140"
       href="[qr_1_base64]" preserveAspectRatio="xMidYMid meet"/>
<image x="570" y="300" width="140" height="140"
       href="[qr_2_base64]" preserveAspectRatio="xMidYMid meet"/>
<image x="800" y="300" width="140" height="140"
       href="[qr_3_base64]" preserveAspectRatio="xMidYMid meet"/>

<!-- 品牌口号（宋体20px，白色，居中） -->
<text x="640" y="520" text-anchor="middle" font-family="var(--font-title)"
      font-size="20" font-weight="bold" fill="var(--c-white)">慢一点，深一度</text>
```

---

## SPC系品牌素材嵌入规范

### base64 图片嵌入

封面/封底的 Logo 和二维码通过 SVG `<image>` 标签嵌入 base64 编码的图片：

```svg
<!-- PNG/JPG base64 嵌入格式 -->
<image x="[x]" y="[y]" width="[w]" height="[h]"
       href="data:image/png;base64,[base64_data]"
       preserveAspectRatio="xMidYMid meet"/>
```

### 品牌素材坐标总表

| 素材 | 页面 | 位置 | 尺寸 |
|------|------|------|------|
| Logo + 品牌名 | SPC-01 封面 | Logo x=60, y=30; 品牌名 x=132, y=67 | Logo 60×60 |
| QR码1（公众号） | SPC-02 封底 | x=340, y=300 | 140×140 |
| QR码2（个人微信） | SPC-02 封底 | x=570, y=300 | 140×140 |
| QR码3（网站） | SPC-02 封底 | x=800, y=300 | 140×140 |

---

*SVG Skeletons · SPC系 v2.2 · Sloth-DeckStudio-Den · 2026-06*
