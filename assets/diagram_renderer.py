"""
Diagram Renderer - 结构化图表渲染引擎
生成符合 design-system.md 规范的SVG结构化图表（架构图/流程图/系统图/数据流图）。

与 chart_renderer.py（数据图表）互补：
- chart_renderer.py：柱状图、折线图、饼图等数据可视化
- diagram_renderer.py：架构图、流程图、系统图等结构化图表

输出：SVG字符串（可直接嵌入到版式骨架中）

用法：
  from diagram_renderer import render_diagram
  svg_fragment = render_diagram(diagram_config)

  # 带主题
  svg_fragment = render_diagram(diagram_config, theme=tokens)

diagram_config 格式（JSON/dict）：
{
  "type": "architecture" | "flowchart" | "data-flow" | "agent-architecture",
  "width": 1200,
  "height": 580,
  "x": 40,
  "y": 100,
  "title": "图表标题",
  "source": "来源标注",
  "containers": [
    {
      "id": "layer-1",
      "label": "应用层",
      "x": 40, "y": 0, "w": 1120, "h": 160,
      "style": "dashed"  # dashed | solid | filled
    }
  ],
  "nodes": [
    {
      "id": "agent-1",
      "label": "AI Agent",
      "sublabel": "GPT-4",
      "kind": "agent",  # 语义形状类型
      "x": 100, "y": 40,
      "container": "layer-1"
    }
  ],
  "arrows": [
    {
      "from": "agent-1",
      "to": "tool-1",
      "flow": "primary",  # 流类型
      "label": "调用"
    }
  ],
  "legend": [
    {"kind": "agent", "label": "AI Agent"},
    {"kind": "tool", "label": "工具"}
  ]
}
"""

import math

# -- 设计系统色板（默认主题 consulting-classic）--
COLORS = {
    "primary":    "#708FA3",
    "primary_dk": "#465E6F",
    "primary_lt": "#B8CDD8",
    "secondary":  "#5A8A9E",
    "accent":     "#C08B5C",
    "near_black": "#1A1F24",
    "dark_gray":  "#333940",
    "body":       "#3D444B",
    "medium":     "#6B7280",
    "light":      "#9CA3AF",
    "border":     "#D1D5DB",
    "surface":    "#F3F5F7",
    "white":      "#FFFFFF",
    "success":    "#5B8C6F",
    "warning":    "#B89535",
    "danger":     "#A85555",
}

# -- 默认字体 --
FONT_BODY = "Microsoft YaHei, PingFang SC, sans-serif"
FONT_MONO = "Consolas, monospace"
FONT_HEADING = FONT_BODY

# -- 默认形状参数 --
BORDER_RADIUS = 4

# -- 备份变量（reset_theme 用）--
_DEFAULT_COLORS = dict(COLORS)
_DEFAULT_FONT_BODY = FONT_BODY
_DEFAULT_FONT_MONO = FONT_MONO
_DEFAULT_FONT_HEADING = FONT_HEADING
_DEFAULT_BORDER_RADIUS = BORDER_RADIUS

# =============================================================================
# 主题支持
# =============================================================================

def apply_theme(tokens: dict) -> None:
    """应用主题 token 到全局变量。tokens 来自 _loader.py apply_theme()。"""
    global FONT_BODY, FONT_MONO, FONT_HEADING, BORDER_RADIUS
    # ── 色板：兼容 _loader.py 返回的 chart_colors 和 YAML 原生的 color ──
    color_data = tokens.get("chart_colors") or tokens.get("color") or {}
    if color_data:
        mapping = {
            "primary": "primary", "primary_dk": "primary-dk",
            "primary_lt": "primary-lt", "secondary": "secondary",
            "accent": "accent", "near_black": "near-black",
            "dark_gray": "dark-gray", "body": "body",
            "medium": "medium", "light": "light",
            "border": "border", "surface": "surface",
            "white": "white", "success": "success",
            "warning": "warning", "danger": "danger",
        }
        for py_key, yaml_key in mapping.items():
            if yaml_key in color_data:
                COLORS[py_key] = color_data[yaml_key]
    # ── 字体：兼容 _loader.py 返回的 fonts（扁平字符串）和 YAML 原生的 font（嵌套 dict）──
    font_data = tokens.get("fonts") or tokens.get("font") or {}
    if font_data:
        if "heading" in font_data:
            val = font_data["heading"]
            FONT_HEADING = val["family"] if isinstance(val, dict) else val
        if "body" in font_data:
            val = font_data["body"]
            FONT_BODY = val["family"] if isinstance(val, dict) else val
        if "mono" in font_data:
            val = font_data["mono"]
            FONT_MONO = val["family"] if isinstance(val, dict) else val
    # ── 造型：兼容 border_radius（underscore）和 border-radius（hyphen）──
    shape_data = tokens.get("shape") or {}
    if shape_data:
        if "border_radius" in shape_data:
            BORDER_RADIUS = int(shape_data["border_radius"])
        elif "border-radius" in shape_data:
            BORDER_RADIUS = int(shape_data["border-radius"])
    # ── 语义颜色：根据主题主色微调 ──
    if COLORS.get("primary"):
        _tint_semantic_colors(COLORS["primary"])


def reset_theme() -> None:
    """恢复默认主题（consulting-classic）参数。"""
    global FONT_BODY, FONT_MONO, FONT_HEADING, BORDER_RADIUS
    COLORS.update(_DEFAULT_COLORS)
    FONT_BODY = _DEFAULT_FONT_BODY
    FONT_MONO = _DEFAULT_FONT_MONO
    FONT_HEADING = _DEFAULT_FONT_HEADING
    BORDER_RADIUS = _DEFAULT_BORDER_RADIUS
    SEMANTIC_COLORS.update(_DEFAULT_SEMANTIC_COLORS)
    ARCHITECTURE_ROLE_COLORS.update(
        {k: dict(v) for k, v in _DEFAULT_ARCHITECTURE_ROLE_COLORS.items()}
    )


# =============================================================================
# 语义形状词汇（Semantic Shape Vocabulary）
# 借鉴 fireworks-tech-graph：形状编码含义，不仅仅是装饰
# =============================================================================

# 节点语义类型 -> SVG 形状映射
SHAPE_VOCABULARY = {
    # -- 计算实体 --
    "agent":        {"shape": "hexagon",    "desc": "AI Agent / 智能体"},
    "llm":          {"shape": "double-rect","desc": "大语言模型（双层边框）"},
    "service":      {"shape": "rect",       "desc": "微服务 / API 服务"},
    "tool":         {"shape": "gear-rect",  "desc": "工具 / 插件（带齿轮标记）"},
    "function":     {"shape": "rect",       "desc": "函数 / 方法"},

    # -- 数据实体 --
    "database":     {"shape": "cylinder",   "desc": "数据库 / 持久化存储"},
    "queue":        {"shape": "pipe",       "desc": "消息队列 / 管道"},
    "cache":        {"shape": "diamond",    "desc": "缓存层"},
    "file":         {"shape": "document",   "desc": "文件 / 文档"},
    "vector-store": {"shape": "cylinder-dbl","desc": "向量数据库"},

    # -- 人类/角色 --
    "user":         {"shape": "user-avatar","desc": "用户 / 人类"},
    "admin":        {"shape": "user-shield","desc": "管理员"},
    "team":         {"shape": "users",      "desc": "团队 / 多人"},

    # -- 逻辑/流程 --
    "decision":     {"shape": "diamond",    "desc": "判断 / 分支点"},
    "process":      {"shape": "rect",       "desc": "处理步骤"},
    "start":        {"shape": "pill",       "desc": "起始点"},
    "end":          {"shape": "pill-fill",  "desc": "终止点"},
    "subprocess":   {"shape": "double-rect","desc": "子流程"},

    # -- 基础设施 --
    "cloud":        {"shape": "cloud",      "desc": "云服务 / SaaS"},
    "server":       {"shape": "rect-bold",  "desc": "服务器 / 物理机"},
    "gateway":      {"shape": "shield",     "desc": "网关 / 防火墙"},
    "network":      {"shape": "cloud",      "desc": "网络层"},

    # -- 概念 --
    "concept":      {"shape": "rect",       "desc": "抽象概念"},
    "metric":       {"shape": "circle",     "desc": "指标 / 度量"},
    "event":        {"shape": "lightning",  "desc": "事件 / 触发"},
}

# 语义颜色桶（6类，与 fireworks-tech-graph 对齐）
SEMANTIC_COLORS = {
    "code":     "#5B8C6F",   # 代码/Agent/计算 -- 绿色系
    "service":  "#708FA3",   # 服务/API/微服务 -- 主色系
    "data":     "#5A8A9E",   # 数据/存储/DB -- 辅助色系
    "concept":  "#C08B5C",   # 概念/抽象/逻辑 -- 点缀色系
    "infra":    "#B89535",   # 基础设施/云/网络 -- 警告色系
    "human":    "#A85555",   # 人类/角色/团队 -- 危险色系（醒目）
}

# 语义颜色默认备份（apply_theme 微调 + reset_theme 恢复用）
_DEFAULT_SEMANTIC_COLORS = dict(SEMANTIC_COLORS)

# =============================================================================
# 架构角色语义颜色系统（Architecture Role Semantic Colors）
# 用于 double-rect masking 技术中的组件语义着色
# 与 SEMANTIC_COLORS（6类通用桶）互补：此映射面向架构图中的具体角色
# =============================================================================

ARCHITECTURE_ROLE_COLORS = {
    "frontend":   {"fill": "#06b6d4", "label": "Frontend"},      # Cyan
    "backend":    {"fill": "#10b981", "label": "Backend"},        # Emerald
    "database":   {"fill": "#8b5cf6", "label": "Database"},       # Violet
    "cloud":      {"fill": "#f59e0b", "label": "Cloud Service"},  # Amber
    "security":   {"fill": "#fb7185", "label": "Security"},       # Rose
    "messaging":  {"fill": "#fb923c", "label": "Message Bus"},    # Orange
    "cache":      {"fill": "#14b8a6", "label": "Cache"},          # Teal
    "monitoring": {"fill": "#6366f1", "label": "Monitoring"},     # Indigo
    "external":   {"fill": "#64748b", "label": "External"},       # Slate
    "ai_model":   {"fill": "#a855f7", "label": "AI/ML Model"},    # Purple
}

# 备份（reset_theme 恢复用）
_DEFAULT_ARCHITECTURE_ROLE_COLORS = {
    k: dict(v) for k, v in ARCHITECTURE_ROLE_COLORS.items()
}


def get_semantic_color(role: str, default: str = "#64748b") -> str:
    """Get semantic color for a component role.

    Looks up the role in ARCHITECTURE_ROLE_COLORS. If not found,
    falls back to SEMANTIC_COLORS buckets, then to the default color.

    Args:
        role: Component role identifier (e.g., 'frontend', 'backend', 'database')
        default: Fallback hex color if role is not recognized

    Returns:
        Hex color string (e.g., '#06b6d4')
    """
    # First check architecture-specific roles
    if role in ARCHITECTURE_ROLE_COLORS:
        return ARCHITECTURE_ROLE_COLORS[role]["fill"]
    # Then check generic semantic color buckets
    if role in SEMANTIC_COLORS:
        return SEMANTIC_COLORS[role]
    return default


# =============================================================================
# 语义颜色主题微调工具
# =============================================================================

def _hex_to_rgb_tuple(hex_color: str) -> tuple:
    """将十六进制颜色字符串转为 (r, g, b) 元组。"""
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _tint_semantic_colors(primary_hex: str) -> None:
    """Blend semantic colors 20% toward theme primary for visual cohesion."""
    # Simple 20% blend: result = 0.8 * original + 0.2 * primary
    primary = _hex_to_rgb_tuple(primary_hex)
    for bucket, original_hex in _DEFAULT_SEMANTIC_COLORS.items():
        orig = _hex_to_rgb_tuple(original_hex)
        blended = tuple(int(0.8 * o + 0.2 * p) for o, p in zip(orig, primary))
        SEMANTIC_COLORS[bucket] = "#{:02x}{:02x}{:02x}".format(*blended)


# =============================================================================
# 箭头语义系统（Arrow Semantics）
# 借鉴 fireworks-tech-graph：线型/颜色编码流类型
# =============================================================================

# 箭头语义配置模板（颜色延迟求值，在 _draw_arrow 时从 COLORS 动态读取）
_ARROW_SEMANTICS_TEMPLATE = {
    "primary":    {"color_key": "primary",    "dash": "none",     "width": 2.0, "desc": "主数据流 / 核心调用"},
    "data":       {"color_key": "secondary",  "dash": "none",     "width": 1.5, "desc": "数据流 / 查询"},
    "control":    {"color_key": "accent",     "dash": "6,4",      "width": 1.5, "desc": "控制流 / 异步信号"},
    "reference":  {"color_key": "light",      "dash": "4,4",      "width": 1.0, "desc": "引用 / 依赖关系"},
    "dependency": {"color_key": "warning",    "dash": "8,4,2,4",  "width": 1.5, "desc": "依赖链 / 阻塞关系"},
    "feedback":   {"color_key": "success",    "dash": "3,3",      "width": 1.5, "desc": "反馈 / 回调 / 返回"},
}


def _get_arrow_semantics(flow: str) -> dict:
    """获取箭头语义配置（颜色从 COLORS 动态读取，支持主题切换）。"""
    template = _ARROW_SEMANTICS_TEMPLATE.get(flow, _ARROW_SEMANTICS_TEMPLATE["primary"])
    return {
        "stroke": COLORS.get(template["color_key"], COLORS["primary"]),
        "dash": template["dash"],
        "width": template["width"],
    }


# =============================================================================
# SVG 形状绘制函数
# =============================================================================

def _escape(text: str) -> str:
    """SVG 特殊字符转义"""
    return (text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;"))


def _draw_shape(kind: str, cx: float, cy: float, w: float, h: float,
                label: str, sublabel: str = "", color: str = None,
                rx: int = None) -> str:
    """根据语义类型绘制节点形状。返回 SVG 字符串。"""
    if rx is None:
        rx = BORDER_RADIUS
    if color is None:
        # 从语义颜色桶自动选取
        for cat, shapes_info in SHAPE_VOCABULARY.items():
            if cat == kind:
                # 简单映射到语义颜色桶
                if kind in ("agent", "llm", "function", "tool", "subprocess"):
                    color = SEMANTIC_COLORS["code"]
                elif kind in ("service", "gateway"):
                    color = SEMANTIC_COLORS["service"]
                elif kind in ("database", "queue", "cache", "vector-store", "file"):
                    color = SEMANTIC_COLORS["data"]
                elif kind in ("user", "admin", "team"):
                    color = SEMANTIC_COLORS["human"]
                elif kind in ("cloud", "server", "network"):
                    color = SEMANTIC_COLORS["infra"]
                else:
                    color = SEMANTIC_COLORS["concept"]
                break
    if color is None:
        color = COLORS["primary"]

    info = SHAPE_VOCABULARY.get(kind, {"shape": "rect"})
    shape_type = info["shape"]
    label_escaped = _escape(label)
    sublabel_escaped = _escape(sublabel) if sublabel else ""

    svg_parts = []

    # -- 基础矩形 --
    if shape_type == "rect":
        svg_parts.append(
            f'<rect x="{cx - w/2}" y="{cy - h/2}" width="{w}" height="{h}" '
            f'rx="{rx}" fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )

    # -- 粗边框矩形（server）--
    elif shape_type == "rect-bold":
        svg_parts.append(
            f'<rect x="{cx - w/2}" y="{cy - h/2}" width="{w}" height="{h}" '
            f'rx="{rx}" fill="{COLORS["white"]}" stroke="{color}" stroke-width="2.5"/>'
        )

    # -- 双层矩形（LLM / subprocess）--
    elif shape_type == "double-rect":
        svg_parts.append(
            f'<rect x="{cx - w/2}" y="{cy - h/2}" width="{w}" height="{h}" '
            f'rx="{rx}" fill="{COLORS["white"]}" stroke="{color}" stroke-width="2"/>'
        )
        inset = 4
        svg_parts.append(
            f'<rect x="{cx - w/2 + inset}" y="{cy - h/2 + inset}" '
            f'width="{w - 2*inset}" height="{h - 2*inset}" '
            f'rx="{max(rx-2, 0)}" fill="none" stroke="{color}" stroke-width="0.8"/>'
        )

    # -- 六边形（Agent）--
    elif shape_type == "hexagon":
        hw, hh = w/2, h/2
        indent = min(w * 0.15, 20)
        points = (
            f"{cx - hw + indent},{cy - hh} "
            f"{cx + hw - indent},{cy - hh} "
            f"{cx + hw},{cy} "
            f"{cx + hw - indent},{cy + hh} "
            f"{cx - hw + indent},{cy + hh} "
            f"{cx - hw},{cy}"
        )
        svg_parts.append(
            f'<polygon points="{points}" fill="{COLORS["white"]}" '
            f'stroke="{color}" stroke-width="1.5"/>'
        )

    # -- 圆柱体（Database）--
    elif shape_type == "cylinder":
        ellipse_h = min(h * 0.15, 12)
        body_top = cy - h/2 + ellipse_h
        body_bottom = cy + h/2 - ellipse_h
        # 底部椭圆
        svg_parts.append(
            f'<ellipse cx="{cx}" cy="{body_bottom}" rx="{w/2}" ry="{ellipse_h}" '
            f'fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )
        # 两侧竖线
        svg_parts.append(
            f'<line x1="{cx - w/2}" y1="{body_top}" x2="{cx - w/2}" y2="{body_bottom}" '
            f'stroke="{color}" stroke-width="1.5"/>'
        )
        svg_parts.append(
            f'<line x1="{cx + w/2}" y1="{body_top}" x2="{cx + w/2}" y2="{body_bottom}" '
            f'stroke="{color}" stroke-width="1.5"/>'
        )
        # 顶部椭圆（填充遮挡）
        svg_parts.append(
            f'<ellipse cx="{cx}" cy="{body_top}" rx="{w/2}" ry="{ellipse_h}" '
            f'fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )
        # 主体填充
        svg_parts.append(
            f'<rect x="{cx - w/2}" y="{body_top}" width="{w}" height="{body_bottom - body_top}" '
            f'fill="{COLORS["white"]}" stroke="none"/>'
        )
        # 重绘两侧
        svg_parts.append(
            f'<line x1="{cx - w/2}" y1="{body_top}" x2="{cx - w/2}" y2="{body_bottom}" '
            f'stroke="{color}" stroke-width="1.5"/>'
        )
        svg_parts.append(
            f'<line x1="{cx + w/2}" y1="{body_top}" x2="{cx + w/2}" y2="{body_bottom}" '
            f'stroke="{color}" stroke-width="1.5"/>'
        )

    # -- 双圆柱（Vector Store）--
    elif shape_type == "cylinder-dbl":
        # 后层圆柱（偏移）
        offset = 6
        svg_parts.append(
            f'<rect x="{cx - w/2 + offset}" y="{cy - h/2 + offset}" '
            f'width="{w}" height="{h}" rx="{rx}" fill="{COLORS["surface"]}" '
            f'stroke="{color}" stroke-width="0.8"/>'
        )
        # 前层圆柱
        ellipse_h = min(h * 0.15, 12)
        body_top = cy - h/2 + ellipse_h
        body_bottom = cy + h/2 - ellipse_h
        svg_parts.append(
            f'<ellipse cx="{cx}" cy="{body_bottom}" rx="{w/2}" ry="{ellipse_h}" '
            f'fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )
        svg_parts.append(
            f'<line x1="{cx - w/2}" y1="{body_top}" x2="{cx - w/2}" y2="{body_bottom}" '
            f'stroke="{color}" stroke-width="1.5"/>'
        )
        svg_parts.append(
            f'<line x1="{cx + w/2}" y1="{body_top}" x2="{cx + w/2}" y2="{body_bottom}" '
            f'stroke="{color}" stroke-width="1.5"/>'
        )
        svg_parts.append(
            f'<ellipse cx="{cx}" cy="{body_top}" rx="{w/2}" ry="{ellipse_h}" '
            f'fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )

    # -- 菱形（Decision / Cache）--
    elif shape_type == "diamond":
        points = f"{cx},{cy - h/2} {cx + w/2},{cy} {cx},{cy + h/2} {cx - w/2},{cy}"
        svg_parts.append(
            f'<polygon points="{points}" fill="{COLORS["white"]}" '
            f'stroke="{color}" stroke-width="1.5"/>'
        )

    # -- 管道（Queue）--
    elif shape_type == "pipe":
        svg_parts.append(
            f'<rect x="{cx - w/2}" y="{cy - h/2}" width="{w}" height="{h}" '
            f'rx="{h/2}" fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )
        # 内部竖线分段
        segments = 4
        seg_w = w / segments
        for i in range(1, segments):
            sx = cx - w/2 + seg_w * i
            svg_parts.append(
                f'<line x1="{sx}" y1="{cy - h/2 + 4}" x2="{sx}" y2="{cy + h/2 - 4}" '
                f'stroke="{color}" stroke-width="0.8" stroke-opacity="0.4"/>'
            )

    # -- 药丸形（Start/End）--
    elif shape_type == "pill":
        svg_parts.append(
            f'<rect x="{cx - w/2}" y="{cy - h/2}" width="{w}" height="{h}" '
            f'rx="{h/2}" fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )
    elif shape_type == "pill-fill":
        svg_parts.append(
            f'<rect x="{cx - w/2}" y="{cy - h/2}" width="{w}" height="{h}" '
            f'rx="{h/2}" fill="{color}" stroke="{color}" stroke-width="1.5"/>'
        )

    # -- 文档形（File/Document）--
    elif shape_type == "document":
        fold = min(w * 0.12, 14)
        svg_parts.append(
            f'<path d="M{cx - w/2},{cy - h/2} '
            f'L{cx + w/2 - fold},{cy - h/2} '
            f'L{cx + w/2},{cy - h/2 + fold} '
            f'L{cx + w/2},{cy + h/2} '
            f'L{cx - w/2},{cy + h/2} Z" '
            f'fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )
        # 折角
        svg_parts.append(
            f'<path d="M{cx + w/2 - fold},{cy - h/2} '
            f'L{cx + w/2 - fold},{cy - h/2 + fold} '
            f'L{cx + w/2},{cy - h/2 + fold}" '
            f'fill="none" stroke="{color}" stroke-width="1"/>'
        )

    # -- 齿轮矩形（Tool）--
    elif shape_type == "gear-rect":
        svg_parts.append(
            f'<rect x="{cx - w/2}" y="{cy - h/2}" width="{w}" height="{h}" '
            f'rx="{rx}" fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )
        # 右上角小齿轮标记
        gr = min(w, h) * 0.1
        gx = cx + w/2 - gr * 2
        gy = cy - h/2 + gr * 2
        svg_parts.append(
            f'<circle cx="{gx}" cy="{gy}" r="{gr}" '
            f'fill="none" stroke="{color}" stroke-width="1"/>'
        )
        svg_parts.append(
            f'<circle cx="{gx}" cy="{gy}" r="{gr * 0.4}" '
            f'fill="{color}"/>'
        )

    # -- 用户头像 --
    elif shape_type == "user-avatar":
        r = min(w, h) / 2
        # 头部
        head_r = r * 0.35
        svg_parts.append(
            f'<circle cx="{cx}" cy="{cy - r * 0.2}" r="{head_r}" '
            f'fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )
        # 身体弧线
        body_top = cy + r * 0.15
        svg_parts.append(
            f'<path d="M{cx - r * 0.6},{cy + r} '
            f'Q{cx - r * 0.6},{body_top} {cx},{body_top} '
            f'Q{cx + r * 0.6},{body_top} {cx + r * 0.6},{cy + r}" '
            f'fill="none" stroke="{color}" stroke-width="1.5"/>'
        )

    # -- 用户+盾牌（Admin）--
    elif shape_type == "user-shield":
        r = min(w, h) / 2
        head_r = r * 0.35
        svg_parts.append(
            f'<circle cx="{cx - r*0.15}" cy="{cy - r * 0.2}" r="{head_r}" '
            f'fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )
        # 小盾牌
        sx = cx + r * 0.4
        sy = cy + r * 0.1
        sr = r * 0.3
        svg_parts.append(
            f'<path d="M{sx},{sy - sr} L{sx + sr},{sy - sr*0.5} '
            f'L{sx + sr},{sy + sr*0.3} L{sx},{sy + sr} '
            f'L{sx - sr},{sy + sr*0.3} L{sx - sr},{sy - sr*0.5} Z" '
            f'fill="{color}" fill-opacity="0.2" stroke="{color}" stroke-width="1"/>'
        )

    # -- 多人（Team）--
    elif shape_type == "users":
        r = min(w, h) / 2
        offset = r * 0.4
        for dx in [-offset, offset]:
            svg_parts.append(
                f'<circle cx="{cx + dx}" cy="{cy - r * 0.2}" r="{r * 0.28}" '
                f'fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.2"/>'
            )

    # -- 云形（Cloud）--
    elif shape_type == "cloud":
        # 简化版云形：多个圆弧组合
        cr = min(w, h) * 0.25
        svg_parts.append(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{w*0.4}" ry="{h*0.35}" '
            f'fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )
        svg_parts.append(
            f'<ellipse cx="{cx - w*0.2}" cy="{cy - h*0.1}" rx="{cr}" ry="{cr}" '
            f'fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )
        svg_parts.append(
            f'<ellipse cx="{cx + w*0.15}" cy="{cy - h*0.15}" rx="{cr*1.2}" ry="{cr*1.1}" '
            f'fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )
        # 覆盖内部线条
        svg_parts.append(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{w*0.38}" ry="{h*0.33}" '
            f'fill="{COLORS["white"]}" stroke="none"/>'
        )

    # -- 盾牌（Gateway/Firewall）--
    elif shape_type == "shield":
        svg_parts.append(
            f'<path d="M{cx},{cy - h/2} '
            f'L{cx + w/2},{cy - h/4} '
            f'L{cx + w/2},{cy + h/6} '
            f'L{cx},{cy + h/2} '
            f'L{cx - w/2},{cy + h/6} '
            f'L{cx - w/2},{cy - h/4} Z" '
            f'fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )

    # -- 闪电（Event/Trigger）--
    elif shape_type == "lightning":
        svg_parts.append(
            f'<polygon points="'
            f'{cx - w*0.1},{cy - h/2} '
            f'{cx + w*0.25},{cy - h*0.05} '
            f'{cx + w*0.05},{cy - h*0.05} '
            f'{cx + w*0.15},{cy + h/2} '
            f'{cx - w*0.2},{cy + h*0.05} '
            f'{cx - w*0.02},{cy + h*0.05}" '
            f'fill="{color}" fill-opacity="0.15" stroke="{color}" stroke-width="1.5"/>'
        )

    # -- 圆形（Metric）--
    elif shape_type == "circle":
        r = min(w, h) / 2
        svg_parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" '
            f'fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )

    # -- 默认回退到矩形 --
    else:
        svg_parts.append(
            f'<rect x="{cx - w/2}" y="{cy - h/2}" width="{w}" height="{h}" '
            f'rx="{rx}" fill="{COLORS["white"]}" stroke="{color}" stroke-width="1.5"/>'
        )

    # -- 标签文字 --
    text_color = COLORS["near_black"] if shape_type != "pill-fill" else COLORS["white"]
    if sublabel_escaped:
        svg_parts.append(
            f'<text x="{cx}" y="{cy - 4}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="12" font-weight="bold" '
            f'fill="{text_color}">{label_escaped}</text>'
        )
        svg_parts.append(
            f'<text x="{cx}" y="{cy + 12}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="10" '
            f'fill="{COLORS["medium"]}">{sublabel_escaped}</text>'
        )
    else:
        svg_parts.append(
            f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="12" font-weight="bold" '
            f'fill="{text_color}">{label_escaped}</text>'
        )

    return "\n".join(svg_parts)


# =============================================================================
# Double-Rect Masking: 组件遮蔽绘制（箭头遮蔽技术）
# 解决半透明组件填充下箭头视觉穿透问题
# =============================================================================

def _draw_masked_component(x, y, w, h, fill_color, label,
                           bg_color="#FFFFFF", opacity=0.15, rx=4,
                           label_font_size=14, sublabel="",
                           component_id="") -> str:
    """Draw a component with double-rect masking for clean arrow occlusion.

    The technique uses two overlapping rects:
    1. An opaque background rect that hides arrows passing behind
    2. A semi-transparent colored rect for visual appearance

    This creates the illusion of arrows being cleanly occluded by components
    while maintaining the see-through aesthetic.

    Args:
        x, y, w, h: Component position and size
        fill_color: The component's semantic color (e.g., '#06b6d4' for frontend)
        label: Primary label text
        bg_color: Canvas background color (default white, supports CSS var())
        opacity: Fill opacity for the colored rect (0-1)
        rx: Border radius
        label_font_size: Font size for the label
        sublabel: Optional secondary label
        component_id: Optional SVG id attribute

    Returns: SVG string for the masked component
    """
    id_attr = f' id="{_escape(component_id)}"' if component_id else ""

    svg_parts = []

    # -- Layer 1: Opaque mask (hides arrows behind this component) --
    svg_parts.append(
        f'<!-- Opaque mask layer (hides arrows behind) -->'
    )
    svg_parts.append(
        f'<rect{id_attr} x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{bg_color}" stroke="none"/>'
    )

    # -- Layer 2: Visual layer (semi-transparent colored fill) --
    svg_parts.append(
        f'<!-- Visual layer (semi-transparent colored fill) -->'
    )
    svg_parts.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill_color}" fill-opacity="{opacity}" '
        f'stroke="{fill_color}" stroke-width="1"/>'
    )

    # -- Labels --
    label_escaped = _escape(label)
    text_x = x + w / 2

    if sublabel:
        sublabel_escaped = _escape(sublabel)
        # Primary label (shifted up slightly)
        svg_parts.append(
            f'<text x="{text_x}" y="{y + h/2 - 2}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="{label_font_size}" '
            f'font-weight="bold" fill="{fill_color}">{label_escaped}</text>'
        )
        # Sublabel (below primary)
        svg_parts.append(
            f'<text x="{text_x}" y="{y + h/2 + label_font_size}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="{label_font_size - 2}" '
            f'fill="{COLORS["medium"]}">{sublabel_escaped}</text>'
        )
    else:
        # Single centered label
        svg_parts.append(
            f'<text x="{text_x}" y="{y + h/2 + label_font_size * 0.35}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="{label_font_size}" '
            f'font-weight="bold" fill="{fill_color}">{label_escaped}</text>'
        )

    return "\n".join(svg_parts)


# =============================================================================
# 箭头绘制
# =============================================================================

def _draw_arrow(x1: float, y1: float, x2: float, y2: float,
                flow: str = "primary", label: str = "") -> str:
    """绘制带语义的箭头。使用 polygon 画箭头（PPTX兼容，禁止 marker-end）。"""
    sem = _get_arrow_semantics(flow)
    stroke = sem["stroke"]
    dash = sem["dash"]
    width = sem["width"]

    dash_attr = f' stroke-dasharray="{dash}"' if dash != "none" else ""

    # 计算箭头方向
    dx = x2 - x1
    dy = y2 - y1
    length = math.sqrt(dx*dx + dy*dy)
    if length < 1:
        return ""

    # 单位向量
    ux, uy = dx / length, dy / length
    # 箭头三角形（8px长，4px宽）
    arrow_len = 8
    arrow_half = 4
    # 箭头尖端
    tip_x, tip_y = x2, y2
    # 箭头两翼
    wing1_x = tip_x - arrow_len * ux + arrow_half * uy
    wing1_y = tip_y - arrow_len * uy - arrow_half * ux
    wing2_x = tip_x - arrow_len * ux - arrow_half * uy
    wing2_y = tip_y - arrow_len * uy + arrow_half * ux

    svg_parts = []
    # 线段（缩短到箭头起点）
    line_end_x = x2 - arrow_len * ux
    line_end_y = y2 - arrow_len * uy
    svg_parts.append(
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{line_end_x:.1f}" y2="{line_end_y:.1f}" '
        f'stroke="{stroke}" stroke-width="{width}"{dash_attr}/>'
    )
    # 箭头三角形（polygon，非 marker）
    svg_parts.append(
        f'<polygon points="{tip_x:.1f},{tip_y:.1f} {wing1_x:.1f},{wing1_y:.1f} '
        f'{wing2_x:.1f},{wing2_y:.1f}" fill="{stroke}"/>'
    )

    # 箭头标签
    if label:
        mid_x = (x1 + x2) / 2
        mid_y = (y1 + y2) / 2 - 8
        svg_parts.append(
            f'<text x="{mid_x:.1f}" y="{mid_y:.1f}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="9" fill="{COLORS["medium"]}">'
            f'{_escape(label)}</text>'
        )

    return "\n".join(svg_parts)


# =============================================================================
# 容器（Container/Cluster）绘制
# =============================================================================

def _draw_container(container: dict) -> str:
    """绘制容器/泳道/分组。"""
    x = container.get("x", 0)
    y = container.get("y", 0)
    w = container.get("w", 200)
    h = container.get("h", 150)
    label = container.get("label", "")
    style = container.get("style", "dashed")
    color = container.get("color", COLORS["border"])

    svg_parts = []

    if style == "dashed":
        svg_parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
            f'rx="{BORDER_RADIUS}" fill="none" stroke="{color}" '
            f'stroke-width="1" stroke-dasharray="6,4"/>'
        )
    elif style == "solid":
        svg_parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
            f'rx="{BORDER_RADIUS}" fill="none" stroke="{color}" stroke-width="1"/>'
        )
    elif style == "filled":
        svg_parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
            f'rx="{BORDER_RADIUS}" fill="{COLORS["surface"]}" stroke="{color}" '
            f'stroke-width="0.5"/>'
        )

    # 容器标签（左上角）
    if label:
        svg_parts.append(
            f'<text x="{x + 8}" y="{y + 16}" '
            f'font-family="{FONT_HEADING}" font-size="10" font-weight="bold" '
            f'fill="{COLORS["medium"]}" letter-spacing="1">{_escape(label)}</text>'
        )

    return "\n".join(svg_parts)


# =============================================================================
# 图例绘制
# =============================================================================

def _draw_legend(legend: list, x: float, y: float, w: float) -> str:
    """绘制图例。"""
    if not legend:
        return ""

    svg_parts = []
    item_w = min(120, w / len(legend))
    for i, item in enumerate(legend):
        ix = x + i * item_w
        kind = item.get("kind", "concept")
        label = item.get("label", "")
        info = SHAPE_VOCABULARY.get(kind, {"shape": "rect"})

        # 小色块
        color = SEMANTIC_COLORS.get("concept", COLORS["primary"])
        if kind in ("agent", "llm", "function", "tool", "subprocess"):
            color = SEMANTIC_COLORS["code"]
        elif kind in ("service", "gateway"):
            color = SEMANTIC_COLORS["service"]
        elif kind in ("database", "queue", "cache", "vector-store", "file"):
            color = SEMANTIC_COLORS["data"]
        elif kind in ("user", "admin", "team"):
            color = SEMANTIC_COLORS["human"]
        elif kind in ("cloud", "server", "network"):
            color = SEMANTIC_COLORS["infra"]

        svg_parts.append(
            f'<rect x="{ix}" y="{y}" width="12" height="12" rx="2" '
            f'fill="{color}" fill-opacity="0.2" stroke="{color}" stroke-width="1"/>'
        )
        svg_parts.append(
            f'<text x="{ix + 16}" y="{y + 10}" '
            f'font-family="{FONT_BODY}" font-size="10" fill="{COLORS["body"]}">'
            f'{_escape(label)}</text>'
        )

    return "\n".join(svg_parts)


# =============================================================================
# 节点位置索引（用于箭头连接）
# =============================================================================

def _build_node_positions(nodes: list, containers: list) -> dict:
    """构建节点中心坐标索引，供箭头连接使用。"""
    positions = {}
    # 容器偏移索引
    container_offsets = {}
    for c in containers:
        container_offsets[c["id"]] = (c.get("x", 0), c.get("y", 0))

    for node in nodes:
        nid = node["id"]
        nx = node.get("x", 0)
        ny = node.get("y", 0)
        # 如果节点在容器内，加上容器偏移
        container_id = node.get("container")
        if container_id and container_id in container_offsets:
            ox, oy = container_offsets[container_id]
            nx += ox
            ny += oy
        positions[nid] = (nx, ny)

    return positions


# =============================================================================
# 主渲染入口
# =============================================================================

def render_diagram(config: dict, theme: dict = None) -> str:
    """
    渲染结构化图表。

    Args:
        config: 图表配置 dict
        theme: 可选主题 token（来自 _loader.py）

    Returns:
        SVG 字符串

    Double-Rect Arrow Masking:
        Set config["arrow_masking"] = True to enable the double-rect masking
        technique. Arrows are drawn BEFORE nodes in SVG z-order, and each
        component gets an opaque background rect that hides arrows passing
        behind it, while the semi-transparent colored rect gives the visual
        appearance. Individual nodes can also opt in with node["masked"] = True.

        Additional config options:
        - config["mask_bg_color"]: Background color for the opaque mask layer
          (default: COLORS["white"]). Use "var(--bg)" for CSS variable support.
        - node["role"]: Semantic role key (e.g., "frontend", "backend") for
          automatic color selection from ARCHITECTURE_ROLE_COLORS.
        - node["opacity"]: Fill opacity for the colored rect (default: 0.15).
        - node["rx"]: Border radius override.
        - node["label_font_size"]: Font size override for masked labels.
    """
    global FONT_BODY, FONT_MONO, FONT_HEADING, BORDER_RADIUS

    # Save current state before applying per-render theme (v2.4 fix)
    _saved = None
    if theme:
        _saved = {
            "colors": dict(COLORS),
            "font_body": FONT_BODY,
            "font_mono": FONT_MONO,
            "font_heading": FONT_HEADING,
            "border_radius": BORDER_RADIUS,
            "semantic_colors": dict(SEMANTIC_COLORS),
        }
        apply_theme(theme)

    try:
        diagram_type = config.get("type", "architecture")
        width = config.get("width", 1200)
        height = config.get("height", 580)
        x_offset = config.get("x", 40)
        y_offset = config.get("y", 100)
        title = config.get("title", "")
        source = config.get("source", "")
        containers = config.get("containers", [])
        nodes = config.get("nodes", [])
        arrows = config.get("arrows", [])
        legend = config.get("legend", [])

        # -- Double-rect masking: detect if arrow masking is requested --
        # Active when config has arrow_masking: True OR any node has masked: True
        arrow_masking_global = config.get("arrow_masking", False)
        has_any_masked_node = any(n.get("masked", False) for n in nodes)
        use_arrow_masking = arrow_masking_global or has_any_masked_node

        # Background color for opaque mask layer (CSS var or hex)
        mask_bg_color = config.get("mask_bg_color", COLORS.get("white", "#FFFFFF"))

        svg_parts = []

        # -- 开始 SVG --
        # 注意：不包含外层 <svg> 标签，由 SlideWright 的版式骨架提供

        # -- 容器层（底层）--
        for container in containers:
            svg_parts.append(_draw_container(container))

        # -- 构建节点位置索引 --
        node_positions = _build_node_positions(nodes, containers)

        # -- Default node dimensions --
        default_node_w = 120
        default_node_h = 50

        # ==================================================================
        # Helper: draw all arrows (extracted for z-order reuse)
        # ==================================================================
        def _render_all_arrows():
            for arrow in arrows:
                from_id = arrow.get("from", "")
                to_id = arrow.get("to", "")
                flow = arrow.get("flow", "primary")
                arrow_label = arrow.get("label", "")

                if from_id in node_positions and to_id in node_positions:
                    from_pos = node_positions[from_id]
                    to_pos = node_positions[to_id]
                    from_node = next((n for n in nodes if n["id"] == from_id), {})
                    to_node = next((n for n in nodes if n["id"] == to_id), {})
                    fw = from_node.get("w", default_node_w)
                    fh = from_node.get("h", default_node_h)
                    tw = to_node.get("w", default_node_w)
                    th = to_node.get("h", default_node_h)

                    x1 = from_pos[0] + fw / 2
                    y1 = from_pos[1] + fh / 2
                    x2 = to_pos[0] + tw / 2
                    y2 = to_pos[1] + th / 2

                    svg_parts.append(_draw_arrow(x1, y1, x2, y2, flow, arrow_label))

        # ==================================================================
        # Helper: draw all nodes (extracted for z-order reuse)
        # ==================================================================
        def _render_all_nodes():
            for node in nodes:
                nid = node["id"]
                kind = node.get("kind", "concept")
                label = node.get("label", nid)
                sublabel = node.get("sublabel", "")
                nw = node.get("w", default_node_w)
                nh = node.get("h", default_node_h)
                color = node.get("color", None)
                is_masked = node.get("masked", False) or arrow_masking_global

                # 获取绝对坐标
                pos = node_positions.get(nid, (node.get("x", 0), node.get("y", 0)))
                cx, cy = pos[0] + nw / 2, pos[1] + nh / 2

                if is_masked and use_arrow_masking:
                    # -- Double-rect masking path --
                    # Resolve fill color: explicit > role-based > kind-based
                    node_role = node.get("role", "")
                    if color is None and node_role:
                        color = get_semantic_color(node_role)
                    elif color is None:
                        color = get_semantic_color(kind, COLORS.get("primary", "#708FA3"))

                    svg_parts.append(
                        _draw_masked_component(
                            x=pos[0], y=pos[1], w=nw, h=nh,
                            fill_color=color, label=label,
                            bg_color=mask_bg_color,
                            opacity=node.get("opacity", 0.15),
                            rx=node.get("rx", BORDER_RADIUS),
                            label_font_size=node.get("label_font_size", 14),
                            sublabel=sublabel,
                            component_id=nid,
                        )
                    )
                else:
                    # -- Standard shape path (original behavior) --
                    svg_parts.append(
                        _draw_shape(kind, cx, cy, nw, nh, label, sublabel, color)
                    )

        # ==================================================================
        # Z-order dispatch: arrows-before-nodes when masking is active
        # ==================================================================
        if use_arrow_masking:
            # Masking mode: arrows FIRST (bottom), then nodes (top with mask)
            _render_all_arrows()
            _render_all_nodes()
        else:
            # Legacy mode: nodes FIRST, then arrows (original behavior)
            _render_all_nodes()
            _render_all_arrows()

        # -- 图例层 --
        if legend:
            legend_y = height - 20
            svg_parts.append(_draw_legend(legend, 0, legend_y, width))

        # -- 来源标注 --
        if source:
            svg_parts.append(
                f'<text x="{width}" y="{height - 4}" text-anchor="end" '
                f'font-family="{FONT_BODY}" font-size="9" fill="{COLORS["light"]}">'
                f'来源：{_escape(source)}</text>'
            )

        return "\n".join(svg_parts)

    finally:
        if _saved is not None:
            # Restore to the state BEFORE per-render theme, not to hardcoded defaults
            COLORS.update(_saved["colors"])
            FONT_BODY = _saved["font_body"]
            FONT_MONO = _saved["font_mono"]
            FONT_HEADING = _saved["font_heading"]
            BORDER_RADIUS = _saved["border_radius"]
            SEMANTIC_COLORS.update(_saved["semantic_colors"])


# =============================================================================
# 便捷函数：获取可用的节点类型和箭头类型列表
# =============================================================================

def list_node_kinds() -> list:
    """返回所有可用的节点语义类型。"""
    return [{"kind": k, "desc": v["desc"], "shape": v["shape"]}
            for k, v in SHAPE_VOCABULARY.items()]


def list_arrow_flows() -> list:
    """返回所有可用的箭头流类型。"""
    return [{"flow": k, "desc": v["desc"], "dash": v["dash"], "width": v["width"]}
            for k, v in _ARROW_SEMANTICS_TEMPLATE.items()]


def list_diagram_types() -> list:
    """返回支持的图表类型。"""
    return [
        {"type": "architecture", "desc": "系统架构图（分层/微服务/组件）"},
        {"type": "flowchart", "desc": "流程图（业务流程/决策流程/实施步骤）"},
        {"type": "data-flow", "desc": "数据流图（ETL/数据管道/信息流）"},
        {"type": "agent-architecture", "desc": "Agent架构图（多Agent系统/工具链/LLM调用）"},
    ]
