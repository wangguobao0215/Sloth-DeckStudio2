# Design System · Core Rules

> 通用约束引擎 + 默认主题（consulting-classic）。
> 所有颜色、字体、坐标、版式规则以本文件为唯一来源。
> 主题可覆盖§1色板和§2字体，不得覆盖§3-§5的通用约束。
> 主题预设目录：`references/brand-presets/`（5个预设，各~2KB）

---

## 1. 色彩体系

> **主题覆盖声明：** §1 色板为默认主题（consulting-classic / 雾霁蓝）的值。
> 选择其他主题时，色板由 `references/brand-presets/{theme}.yaml` 覆盖。
> 颜色纪律（§1.5）适用于所有主题，不可被覆盖。

### 1.1 品牌色

| 角色 | 色值 | 用途 |
|------|------|------|
| **Primary 雾霁蓝** | `#708FA3` | 主色。标题装饰线、强调色块、图表第1系列、按钮/链接 |
| **Primary Dark** | `#465E6F` | 深色强调。深色背景页底色、Hover态、重要标题 |
| **Primary Light** | `#B8CDD8` | 浅色辅助。浅底卡片、进度条背景、图表低值系列 |
| **Secondary 钢青** | `#5A8A9E` | 辅助蓝。图表第2系列、次要强调、图标 |
| **Accent 琥珀** | `#C08B5C` | 暖色点缀。关键数据高亮、警示图标、图表第3系列 |

### 1.2 中性色序列

所有中性色带微蓝底色，与雾霁蓝色调统一。

| 名称 | 色值 | 用途 |
|------|------|------|
| **Near-Black** | `#1A1F24` | 主标题文字、深色背景 |
| **Brand-Navy** | `#0A2E5A` | 封面/封底/品牌深色页背景。品牌专属深色，比Near-Black更饱和 |
| **Dark-Gray** | `#333940` | 正文标题、卡片标题 |
| **Body** | `#3D444B` | 正文内容、Bullet文字 |
| **Medium-Gray** | `#6B7280` | 次要说明文字、图例 |
| **Light-Gray** | `#9CA3AF` | 注释、脚注、来源标注 |
| **Border** | `#D1D5DB` | 分割线、卡片边框、表格线 |
| **Surface** | `#F3F5F7` | 页面底色、卡片外区域 |
| **White** | `#FFFFFF` | 卡片底色、标准页背景 |

> **跨主题说明：** Brand-Navy 色值由当前主题的 --c-navy 变量决定。consulting-classic 为 #0A2E5A，其他主题各有不同。

### 1.3 语义色

语义色场景 **必须同时使用颜色+符号双通道**，不得仅靠颜色区分状态。

| 状态 | 色值 | 符号 | 示例 |
|------|------|------|------|
| **Success** | `#5B8C6F` | `✓` `●` | 达标、完成、正增长 |
| **Warning** | `#B89535` | `▲` `◆` | 风险、注意、待观察 |
| **Danger** | `#A85555` | `✕` `■` | 异常、缺口、负增长 |
| **Info** | `#5A8A9E`（=Secondary） | `ℹ` `○` | 说明、参考 |

### 1.4 图表系列色顺序

图表多系列时按此顺序依次使用：
```
系列1: #708FA3 (Primary)
系列2: #5A8A9E (Secondary)
系列3: #C08B5C (Accent)
系列4: #B8CDD8 (Primary Light)
系列5: #5B8C6F (Success)
系列6: #B89535 (Warning)
```

### 1.5 颜色纪律（硬性底线）

- 所有颜色必须从上表查取，**禁止自定义色值**
- 禁止使用 `rgb()` / `hsl()` 格式，只用 hex `#XXXXXX`
- 禁止使用纯黑 `#000000`，最深用 Near-Black `#1A1F24`
- 语义色场景必须颜色+符号双通道
- 禁止渐变、3D效果、投影（drop-shadow）
- 如需本表未覆盖的颜色，停下来询问用户，不得自行补充

---

## 2. 字体体系

> **主题覆盖声明：** §2 字体为默认主题的值。
> 选择其他主题时，字体族由主题描述符覆盖。
> 字号规范（§2.2）和单行字数（§2.3）适用于所有主题，不可被覆盖。

### 2.1 字体族

| 用途 | 字体族 | 说明 |
|------|--------|------|
| **标题 / 判断句** | `font-family="var(--font-title)"` | 黑体系。Action Title、大字宣言、震撼数字（font-weight=900） |
| **正文 / UI** | `font-family="var(--font-body)"` | 黑体系。正文、Bullet、标签、图例、页眉页脚 |
| **数字 / 等宽** | `font-family="var(--font-mono)"` | 数据表格、KPI数字、货币金额 |

### 2.2 字号规范

| 用途 | 字号 | 字重 | 字体 |
|------|------|------|------|
| 页眉路径 / 页脚 | 10-11px | Regular | 黑体 |
| 来源标注 / 脚注 | 9px | Regular | 黑体 |
| 卡片标签 | 11-12px | Bold | 黑体 |
| Bullet正文 | 14px | Regular | 黑体 |
| 卡片标题 | 14px | Bold | 黑体 |
| 说明文字 | 14-16px | Regular | 黑体 |
| 判断句 / 中等强调 | 20-24px | Bold | 黑体 |
| **Action Title** | **24px** | **Bold** | **黑体** |
| 大字宣言 | 28-44px | Bold | 黑体 |
| 震撼数字 | 80-180px | Bold (font-weight=900) | 黑体 |

### 2.3 单行最大字数参考（中文）

| 容器宽度 | 14px | 14px | 16px | 24px |
|---------|------|------|------|------|
| 1200px | 46字 | 43字 | 37字 | 26字 |
| 800px | 30字 | 28字 | 25字 | 17字 |
| 600px | 22字 | 21字 | 18字 | 13字 |
| 400px | 15字 | 14字 | 12字 | 8字 |
| 300px | 11字 | 10字 | 9字 | 6字 |

超出时必须换行（`<tspan dy="1.4em">` 或独立 `<text>`），禁止依赖容器自动截断。

---

## 3. 画布与网格

### 3.1 标准画布

```
画布尺寸：1280 × 720 px
viewBox：0 0 1280 720
背景色：#FFFFFF（标准页）/ #1A1F24（深色页）/ #0A2E5A（封面/封底/品牌深色页）

> **深色背景选择规则：**
> - SPC系（封面/封底）→ 必须使用 Brand-Navy (#0A2E5A)
> - I系/T系（Impact/Transition深色页）→ 使用 Near-Black (#1A1F24)，制造戏剧性冲击
> - 禁止混用：SPC页不得用 Near-Black，I/T页不得用 Brand-Navy（除非主题覆盖）
```

### 3.2 Chrome 层（每页固定结构）

```
y=0~3      顶部品牌色线（h=3, fill=Primary）
y=3~28     页眉区（Section路径左对齐，品牌标识右对齐）
y=28~30    分割线（stroke=Border, 0.5px）
y=30~94    Action Title区（品牌蓝竖线 + 微软雅黑标题）
y=94~96    分割线（stroke=Border, 0.5px）
y=100~680  内容区（各版式在此排布）
y=690~692  分割线（stroke=Border, 0.5px）
y=692~720  页脚区（来源左对齐，页码右对齐）
```

**内容区精确范围：** X: 40~1240（宽1200px），Y: 100~680（高580px）

### 3.3 固定元素坐标

**Action Title（标准Chrome）：**
```svg
<!-- 品牌蓝竖线 -->
<rect x="40" y="36" width="3" height="52" rx="1" fill="#708FA3"/>
<!-- 单行标题 -->
<text x="52" y="70" font-family="var(--font-title)"
      font-size="24" font-weight="900" fill="#1A1F24">[title]</text>
<!-- 双行标题（≤14字/行） -->
<text x="52" y="56" font-family="var(--font-title)"
      font-size="20" font-weight="900" fill="#1A1F24">[title_line_1]</text>
<text x="52" y="82" font-family="var(--font-title)"
      font-size="20" font-weight="900" fill="#1A1F24">[title_line_2]</text>
```

**页眉：**
```svg
<text x="40" y="22" font-family="var(--font-body)"
      font-size="10" fill="#9CA3AF" letter-spacing="2">[section_path]</text>
<line x1="40" y1="28" x2="1240" y2="28" stroke="#D1D5DB" stroke-width="0.5"/>
```

**页脚：**
```svg
<line x1="40" y1="692" x2="1240" y2="692" stroke="#D1D5DB" stroke-width="0.5"/>
<text x="40" y="710" font-family="var(--font-body)"
      font-size="9" fill="#9CA3AF">来源：[source]</text>
<text x="1240" y="710" text-anchor="end"
      font-family="var(--font-body)" font-size="9" fill="#9CA3AF">[page_index]</text>
```

### 3.4 极简 Chrome（Impact / Transition 页专用）

仅保留 Section 路径标注和页码，无品牌蓝线、无 Title 区、无分割线：
```svg
<text x="40" y="28" font-family="var(--font-body)"
      font-size="10" fill="#9CA3AF" letter-spacing="2">[section_path]</text>
<!-- 内容占满整个画布 y=40~680 -->
```

---

## 4. 分栏坐标系

所有版式从以下标准分栏中选取，不得自定义坐标。

### 4.1 单栏

| 名称 | x | y | w | h |
|------|---|---|---|---|
| FULL | 40 | 100 | 1200 | 580 |
| FULL-NARROW | 160 | 140 | 960 | 500 |

### 4.2 左右两栏

| 名称 | 左栏 x,w | 右栏 x,w | y | h | 比例 |
|------|---------|---------|---|---|------|
| TWO-EQ | x=40, w=590 | x=650, w=590 | 100 | 580 | 5:5 |
| TWO-L | x=40, w=720 | x=780, w=460 | 100 | 580 | 6:4 |
| TWO-R | x=40, w=460 | x=520, w=720 | 100 | 580 | 4:6 |

### 4.3 三栏

| 名称 | 栏1 x,w | 栏2 x,w | 栏3 x,w | y | h |
|------|---------|---------|---------|---|---|
| THREE-EQ | x=40, w=380 | x=440, w=380 | x=840, w=400 | 100 | 580 |

### 4.4 四栏

| 名称 | 栏1 | 栏2 | 栏3 | 栏4 | y | h |
|------|-----|-----|-----|-----|---|---|
| FOUR-EQ | x=40,w=278 | x=338,w=278 | x=636,w=278 | x=934,w=306 | 100 | 580 |

### 4.5 上下布局

| 名称 | 上部 y,h | 下部 y,h | x | w | 比例 |
|------|---------|---------|---|---|------|
| TOP-HERO | y=100,h=250 | y=370,h=310 | 40 | 1200 | 4.5:5.5 |
| TOP-WIDE | y=100,h=340 | y=460,h=220 | 40 | 1200 | 6:4 |

### 4.6 组合布局

| 名称 | 顶部区 | 底部各栏 |
|------|--------|---------|
| HERO-2 | x=40,y=100,w=1200,h=250 | 左x=40,w=590 / 右x=650,w=590 / y=370,h=310 |
| HERO-3 | x=40,y=100,w=1200,h=250 | x=40,w=380 / x=440,w=380 / x=840,w=400 / y=370,h=310 |
| HERO-4 | x=40,y=100,w=1200,h=250 | x=40,w=278 / x=338,w=278 / x=636,w=278 / x=934,w=306 / y=370,h=310 |

---

## 5. 卡片样式

### 5.1 白色卡片（默认）
```svg
<rect rx="4" fill="#FFFFFF" stroke="#D1D5DB" stroke-width="0.5"/>
```

### 5.2 强调卡片（品牌蓝底）
```svg
<rect rx="4" fill="#708FA3"/>
<!-- 内部所有文字 fill="#FFFFFF" -->
```

### 5.3 浅底卡片（Callout/信息框）
```svg
<rect rx="4" fill="#EDF2F6" stroke="#708FA3" stroke-width="0.5"/>
```

### 5.4 卡片内部排版
```
内边距：16px
标题行：y = 卡片顶+28, font-size=14, Bold, fill=#708FA3
品牌色竖线：x=卡片左+16, y=卡片顶+16, w=3, h=14, fill=#708FA3
Bullet起始：y = 卡片顶+52
Bullet间距：24px
Bullet方块：x=卡片左+16, w=3, h=14, rx=1, fill=#708FA3
Bullet文字：x=卡片左+26, font-size=14, fill=#3D444B
来源标注：x=卡片右-16, y=卡片底-10, text-anchor=end, font-size=9, fill=#9CA3AF
```


*Design System Core v2.2 · Sloth-DeckStudio-Den · 2026-06-04*
