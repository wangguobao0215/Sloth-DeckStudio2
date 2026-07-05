"""
Chart Renderer · 图表渲染引擎
生成符合 design-system.md 规范的SVG图表片段。

支持图表类型：柱状图、折线图、水平条形图、瀑布图、面积图、棒棒糖图、环形图、KPI指标卡、
              多系列折线图、堆叠柱状图、雷达图、漏斗图、散点图、仪表盘、瓦片图、甘特图
输出：SVG字符串（可直接嵌入到版式骨架中）

用法：
  from chart_renderer import render_chart
  svg_fragment = render_chart(chart_config)

主题支持：
  # 方式1：全局应用主题（推荐）
  from references.brand_presets_loader import apply_theme as load_theme
  tokens = load_theme("tech-keynote")
  apply_theme(tokens)
  svg = render_chart(config)
  
  # 方式2：单次渲染传入主题
  svg = render_chart(config, theme=tokens)

chart_config 格式（JSON/dict）：
{
  "type": "bar" | "line" | "horizontal_bar" | "waterfall" | "area" | "lollipop" | "donut" | "kpi_card" | "multi_line" | "stacked_bar" | "radar" | "funnel" | "scatter" | "gauge" | "waffle" | "gantt",
  "width": 600,          # 图表区宽度(px)
  "height": 400,         # 图表区高度(px)
  "x": 80,               # 图表区左上角x（嵌入到版式时）
  "y": 130,              # 图表区左上角y
  "title": "图表标题",
  "unit": "亿元",
  "source": "数据来源",
  "data": {
    "categories": ["2021", "2022", "2023", "2024", "2025"],
    "series": [
      {"name": "系列1", "values": [120, 180, 250, 310, 420]},
      {"name": "系列2", "values": [80, 110, 160, 200, 280]}
    ]
  }
}
"""

# ── 设计系统色板（与 design-system.md §1 保持一致） ──
# ⚠️ 同步约束：如修改 design-system.md 中的色值，必须同步更新此处。
#    本文件色值唯一来源为 references/design-system.md §1。

# ── 默认主题（consulting-classic）的备份，用于 reset_theme() ──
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

# 图表系列色顺序（design-system.md §1.4）
SERIES_COLORS = [
    COLORS["primary"],
    COLORS["secondary"],
    COLORS["accent"],
    COLORS["primary_lt"],
    COLORS["success"],
    COLORS["warning"],
]

FONT_BODY = "Microsoft YaHei, PingFang SC, sans-serif"
FONT_MONO = "Consolas, monospace"
FONT_HEADING = FONT_BODY  # heading font, updated by apply_theme
BORDER_RADIUS = 2  # default, updated by apply_theme

# ── 图表边距（由 rhythm token 控制，默认值对应 consulting-classic） ──
CHART_MARGIN_LEFT = 60
CHART_MARGIN_RIGHT = 20
CHART_MARGIN_TOP = 30
CHART_MARGIN_BOTTOM = 40

# ── 造型参数（由 shape token 控制） ──
ACCENT_LINE_WIDTH = 3
CARD_STROKE_WIDTH = 0.5
DECORATION = "none"

_DEFAULT_COLORS = dict(COLORS)
_DEFAULT_SERIES_COLORS = list(SERIES_COLORS)
_DEFAULT_FONT_BODY = FONT_BODY
_DEFAULT_FONT_MONO = FONT_MONO
_DEFAULT_FONT_HEADING = FONT_HEADING
_DEFAULT_BORDER_RADIUS = BORDER_RADIUS
_DEFAULT_CHART_MARGIN_LEFT = CHART_MARGIN_LEFT
_DEFAULT_CHART_MARGIN_RIGHT = CHART_MARGIN_RIGHT
_DEFAULT_CHART_MARGIN_TOP = CHART_MARGIN_TOP
_DEFAULT_CHART_MARGIN_BOTTOM = CHART_MARGIN_BOTTOM
_DEFAULT_ACCENT_LINE_WIDTH = ACCENT_LINE_WIDTH
_DEFAULT_CARD_STROKE_WIDTH = CARD_STROKE_WIDTH
_DEFAULT_DECORATION = DECORATION

# ── Semantic color system for data visualization ──
# Maps data meaning/role to colors, enabling meaning-aware chart coloring.
# Inspired by architecture-diagram's semantic color coding.
# This is an OPTIONAL enhancement: charts without semantic_colors in config
# render identically to before (100% backward compatible).
CHART_SEMANTIC_COLORS = {
    # Financial/Business
    "revenue":      "#10b981",  # Emerald - positive/income
    "income":       "#10b981",
    "profit":       "#f59e0b",  # Amber - result/bottom line
    "cost":         "#ef4444",  # Red - expense
    "expense":      "#ef4444",
    "loss":         "#dc2626",  # Dark red - negative
    "growth":       "#22c55e",  # Green - positive trend
    "decline":      "#ef4444",  # Red - negative trend

    # Performance
    "target":       "#3b82f6",  # Blue - goal
    "actual":       "#10b981",  # Green - achieved
    "benchmark":    "#64748b",  # Slate - reference
    "average":      "#94a3b8",  # Light slate - mean

    # Categories
    "primary":      "#3b82f6",  # Blue
    "secondary":    "#8b5cf6",  # Violet
    "tertiary":     "#06b6d4",  # Cyan
    "other":        "#94a3b8",  # Slate

    # Status
    "success":      "#10b981",  # Emerald
    "warning":      "#f59e0b",  # Amber
    "danger":       "#ef4444",  # Red
    "info":         "#3b82f6",  # Blue

    # Comparison
    "before":       "#94a3b8",  # Slate - past state
    "after":        "#10b981",  # Green - improved state
    "baseline":     "#64748b",  # Slate - reference
    "improved":     "#22c55e",  # Green

    # Time
    "past":         "#94a3b8",  # Slate
    "present":      "#3b82f6",  # Blue
    "future":       "#a855f7",  # Purple
    "forecast":     "#c084fc",  # Light purple
}

# Chinese label → English semantic role mapping
_CHINESE_SEMANTIC_MAP = {
    "收入": "revenue", "营收": "revenue", "销售额": "revenue",
    "成本": "cost", "费用": "expense", "支出": "expense",
    "利润": "profit", "净利": "profit",
    "增长": "growth", "下降": "decline", "降低": "decline",
    "目标": "target", "实际": "actual", "基准": "benchmark", "平均": "average",
    "成功": "success", "警告": "warning", "危险": "danger", "信息": "info",
    "之前": "before", "之后": "after", "基线": "baseline", "改善": "improved",
    "过去": "past", "现在": "present", "未来": "future", "预测": "forecast",
}

# Active semantic color overrides (None = disabled).
# When set, render_chart() temporarily applies these to SERIES_COLORS.
_ACTIVE_SEMANTIC_COLORS = None

# Default backup for reset_theme()
_DEFAULT_CHART_SEMANTIC_COLORS = dict(CHART_SEMANTIC_COLORS)
_DEFAULT_ACTIVE_SEMANTIC_COLORS = None


def apply_theme(theme_tokens: dict) -> None:
    """应用主题token覆盖默认色板、字体、节奏和造型。

    参数:
        theme_tokens: 由 brand-presets/_loader.py apply_theme() 返回的字典，
                     包含 chart_colors, series_colors, fonts, rhythm, shape 等键。

    用法:
        from brand_presets_loader import apply_theme as load_theme
        tokens = load_theme("tech-keynote")
        apply_theme(tokens)
        svg = render_chart(config)  # 使用主题色板渲染
    """
    global COLORS, SERIES_COLORS, FONT_BODY, FONT_MONO, FONT_HEADING, BORDER_RADIUS
    global CHART_MARGIN_LEFT, CHART_MARGIN_RIGHT, CHART_MARGIN_TOP, CHART_MARGIN_BOTTOM
    global ACCENT_LINE_WIDTH, CARD_STROKE_WIDTH, DECORATION
    global CHART_SEMANTIC_COLORS, _ACTIVE_SEMANTIC_COLORS

    if "chart_colors" in theme_tokens:
        COLORS.update(theme_tokens["chart_colors"])

    if "series_colors" in theme_tokens:
        SERIES_COLORS[:] = theme_tokens["series_colors"]

    # 语义色板 token → semantic color overrides
    if "semantic_colors" in theme_tokens:
        CHART_SEMANTIC_COLORS.update(theme_tokens["semantic_colors"])

    if "fonts" in theme_tokens:
        fonts = theme_tokens["fonts"]
        if "body" in fonts:
            val = fonts["body"]
            FONT_BODY = val["family"] if isinstance(val, dict) else val
        if "mono" in fonts:
            val = fonts["mono"]
            FONT_MONO = val["family"] if isinstance(val, dict) else val
        if "heading" in fonts:
            val = fonts["heading"]
            FONT_HEADING = val["family"] if isinstance(val, dict) else val

    # 节奏 token → 图表边距
    if "rhythm" in theme_tokens:
        r = theme_tokens["rhythm"]
        # content-padding 映射为图表左右边距的缩放因子
        cp = r.get("content_padding", 40)
        if cp != 40:
            scale = cp / 40.0
            CHART_MARGIN_LEFT = int(60 * scale)
            CHART_MARGIN_RIGHT = int(20 * scale)
            CHART_MARGIN_TOP = int(30 * scale)
            CHART_MARGIN_BOTTOM = int(40 * scale)

    # 造型 token → 装饰参数
    if "shape" in theme_tokens:
        shape = theme_tokens["shape"]
        if "border_radius" in shape:
            BORDER_RADIUS = int(shape["border_radius"])
        elif "border-radius" in shape:
            BORDER_RADIUS = int(shape["border-radius"])
        if "accent_line_width" in shape:
            ACCENT_LINE_WIDTH = int(shape["accent_line_width"])
        if "card_stroke_width" in shape:
            CARD_STROKE_WIDTH = float(shape["card_stroke_width"])
        if "decoration" in shape:
            DECORATION = str(shape["decoration"])

    # 节奏 token → 图表边距
    if "rhythm" in theme_tokens:
        r = theme_tokens["rhythm"]
        cp = r.get("content_padding", 40)
        if cp != 40:
            scale = cp / 40.0
            CHART_MARGIN_LEFT = int(60 * scale)
            CHART_MARGIN_RIGHT = int(20 * scale)
            CHART_MARGIN_TOP = int(30 * scale)
            CHART_MARGIN_BOTTOM = int(40 * scale)

    # 造型 token → 装饰参数
    if "shape" in theme_tokens:
        shape = theme_tokens["shape"]
        if "accent_line_width" in shape:
            ACCENT_LINE_WIDTH = int(shape["accent_line_width"])
        if "card_stroke_width" in shape:
            CARD_STROKE_WIDTH = float(shape["card_stroke_width"])
        if "decoration" in shape:
            DECORATION = str(shape["decoration"])


def reset_theme() -> None:
    """重置为默认主题（consulting-classic / 雾霁蓝）。"""
    global COLORS, SERIES_COLORS, FONT_BODY, FONT_MONO, FONT_HEADING, BORDER_RADIUS
    global CHART_MARGIN_LEFT, CHART_MARGIN_RIGHT, CHART_MARGIN_TOP, CHART_MARGIN_BOTTOM
    global ACCENT_LINE_WIDTH, CARD_STROKE_WIDTH, DECORATION
    global CHART_SEMANTIC_COLORS, _ACTIVE_SEMANTIC_COLORS
    COLORS.update(_DEFAULT_COLORS)
    SERIES_COLORS[:] = _DEFAULT_SERIES_COLORS
    FONT_BODY = _DEFAULT_FONT_BODY
    FONT_MONO = _DEFAULT_FONT_MONO
    FONT_HEADING = _DEFAULT_FONT_HEADING
    BORDER_RADIUS = _DEFAULT_BORDER_RADIUS
    CHART_MARGIN_LEFT = _DEFAULT_CHART_MARGIN_LEFT
    CHART_MARGIN_RIGHT = _DEFAULT_CHART_MARGIN_RIGHT
    CHART_MARGIN_TOP = _DEFAULT_CHART_MARGIN_TOP
    CHART_MARGIN_BOTTOM = _DEFAULT_CHART_MARGIN_BOTTOM
    ACCENT_LINE_WIDTH = _DEFAULT_ACCENT_LINE_WIDTH
    CARD_STROKE_WIDTH = _DEFAULT_CARD_STROKE_WIDTH
    DECORATION = _DEFAULT_DECORATION
    CHART_SEMANTIC_COLORS.clear()
    CHART_SEMANTIC_COLORS.update(_DEFAULT_CHART_SEMANTIC_COLORS)
    _ACTIVE_SEMANTIC_COLORS = _DEFAULT_ACTIVE_SEMANTIC_COLORS


def resolve_semantic_colors(data_labels: list, semantic_hints: dict = None) -> list:
    """Resolve colors for chart data series based on semantic meaning.

    Args:
        data_labels: List of data series labels (e.g., ["Revenue", "Cost", "Profit"])
        semantic_hints: Optional dict mapping label -> semantic role
                       (e.g., {"Revenue": "revenue", "Cost": "cost"})

    Returns: List of hex colors, one per label.
             Falls back to default palette (SERIES_COLORS) for unrecognized labels.

    Matching priority:
        1. semantic_hints[original_label] -> CHART_SEMANTIC_COLORS[role]
        2. lowercase(label) direct match in CHART_SEMANTIC_COLORS
        3. Chinese label lookup via _CHINESE_SEMANTIC_MAP
        4. Substring match against CHART_SEMANTIC_COLORS keys
        5. Fall back to SERIES_COLORS in order
    """
    resolved = []
    fallback_index = 0

    for label in data_labels:
        color = None
        label_str = str(label).strip()
        label_lower = label_str.lower()

        # 1. Check semantic_hints first (explicit mapping)
        if semantic_hints and label_str in semantic_hints:
            role = semantic_hints[label_str]
            color = CHART_SEMANTIC_COLORS.get(role)

        # 2. Direct match: lowercase label in semantic colors
        if color is None:
            color = CHART_SEMANTIC_COLORS.get(label_lower)

        # 3. Chinese label mapping
        if color is None:
            cn_role = _CHINESE_SEMANTIC_MAP.get(label_str)
            if cn_role:
                color = CHART_SEMANTIC_COLORS.get(cn_role)

        # 4. Substring match: check if any semantic key is contained in the label
        if color is None:
            for key, val in CHART_SEMANTIC_COLORS.items():
                if key in label_lower:
                    color = val
                    break
            # Also check Chinese keys via substring
            if color is None:
                for cn_text, cn_role in _CHINESE_SEMANTIC_MAP.items():
                    if cn_text in label_str:
                        color = CHART_SEMANTIC_COLORS.get(cn_role)
                        if color:
                            break

        # 5. Fall back to default palette (only consume a fallback slot for unmatched)
        if color is None:
            color = SERIES_COLORS[fallback_index % len(SERIES_COLORS)]
            fallback_index += 1

        resolved.append(color)

    return resolved


def _extract_data_labels(config: dict) -> list:
    """Extract data series/category labels from chart config.

    Handles different chart data structures:
    - Standard charts (bar, line, etc.): series names
    - Donut: category names
    - Waffle: category labels
    - Funnel/Gauge/Gantt/KPI: returns empty (semantic colors not applicable)

    Returns: List of label strings, or empty list if not applicable.
    """
    chart_type = config.get("type", "bar")

    # Charts that use SERIES_COLORS by category/arc index
    if chart_type == "donut":
        return list(config.get("data", {}).get("categories", []))

    if chart_type == "waffle":
        return [c.get("label", "") for c in config.get("categories", [])]

    # Charts that don't use SERIES_COLORS (semantic colors not applicable)
    if chart_type in ("funnel", "gauge", "gantt", "kpi_card", "waterfall"):
        return []

    # Standard data-series charts
    data = config.get("data", {})
    series_list = data.get("series", [])
    if series_list:
        return [s.get("name", "") for s in series_list]

    return []


def _escape(text: str) -> str:
    """转义SVG特殊字符"""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _nice_max(value: float) -> float:
    """计算Y轴最大值（向上取整到美观数值）"""
    if value <= 0:
        return 10
    magnitude = 10 ** len(str(int(value))) // 10
    nice = (value // magnitude + 1) * magnitude
    return nice


def _format_number(value: float) -> str:
    """格式化数字显示"""
    if value >= 10000:
        return f"{value:,.0f}"
    elif value >= 100:
        return f"{value:,.0f}"
    elif value >= 1:
        return f"{value:,.1f}" if value != int(value) else f"{value:,.0f}"
    else:
        return f"{value:.2f}"


# NOTE: rgba() CSS is PPTX-incompatible. Use fill-opacity/stroke-opacity attributes instead.


# ── 配置校验与空数据防护（v2.4 新增）──

_KPI_CARD_KEYS = {"kpis"}
_STANDARD_DATA_KEYS = {"data"}


def _validate_config(config, chart_type):
    """Validate chart config structure. Returns error SVG or None if valid."""
    if not isinstance(config, dict):
        return _error_svg("chart config must be a dict")

    # KPI card has a different data structure
    if chart_type == "kpi_card":
        if "kpis" not in config:
            return _error_svg("kpi_card config missing 'kpis' key")
        return None

    # Standard charts require 'data'
    if "data" not in config:
        return _error_svg(f"{chart_type} config missing 'data' key")

    data = config["data"]
    if not isinstance(data, dict):
        return _error_svg(f"{chart_type}: 'data' must be a dict")

    if "categories" not in data and chart_type not in ("scatter", "gauge"):
        return _error_svg(f"{chart_type}: 'data' missing 'categories' key")

    if "series" not in data and chart_type not in ("scatter",):
        return _error_svg(f"{chart_type}: 'data' missing 'series' key")

    # Check for empty data
    categories = data.get("categories", [])
    series_list = data.get("series", [])
    if not categories and chart_type not in ("scatter", "gauge"):
        return _empty_data_svg(chart_type, "no categories")
    if not series_list and chart_type not in ("scatter",):
        return _empty_data_svg(chart_type, "no series")

    return None


def _error_svg(message):
    """Return a red error SVG fragment for invalid configs."""
    escaped = message.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return (
        f'<g class="chart-error">'
        f'<rect x="80" y="130" width="400" height="60" rx="4" '
        f'fill="{COLORS["surface"]}" stroke="{COLORS["danger"]}" stroke-width="1"/>'
        f'<text x="100" y="155" font-family="{FONT_BODY}" font-size="12" '
        f'fill="{COLORS["danger"]}">Chart Error</text>'
        f'<text x="100" y="175" font-family="{FONT_MONO}" font-size="10" '
        f'fill="{COLORS["medium"]}">{escaped}</text>'
        f'</g>'
    )


def _empty_data_svg(chart_type, reason):
    """Return a graceful fallback SVG for empty data."""
    return (
        f'<g class="chart-empty">'
        f'<rect x="80" y="130" width="400" height="200" rx="4" '
        f'fill="{COLORS["surface"]}" stroke="{COLORS["border"]}" stroke-width="0.5" '
        f'stroke-dasharray="4,4"/>'
        f'<text x="280" y="220" text-anchor="middle" '
        f'font-family="{FONT_BODY}" font-size="14" fill="{COLORS["light"]}">'
        f'No data available ({chart_type}: {reason})</text>'
        f'</g>'
    )


def render_chart(config: dict, theme: dict = None) -> str:
    """主入口：根据配置生成SVG图表片段。

    参数:
        config: 图表配置字典
        theme: 可选主题token（由 _loader.py apply_theme() 返回）。
               传入时临时应用主题，渲染后自动恢复默认。
               不传则使用当前已应用的色板。
    """
    global COLORS, SERIES_COLORS, FONT_BODY, FONT_MONO, FONT_HEADING, BORDER_RADIUS
    global CHART_MARGIN_LEFT, CHART_MARGIN_RIGHT, CHART_MARGIN_TOP, CHART_MARGIN_BOTTOM
    global ACCENT_LINE_WIDTH, CARD_STROKE_WIDTH, DECORATION

    chart_type = config.get("type", "bar")

    # ── 配置校验（v2.4 新增）──
    error_svg = _validate_config(config, chart_type)
    if error_svg:
        return error_svg

    renderers = {
        "bar": _render_bar,
        "line": _render_line,
        "horizontal_bar": _render_horizontal_bar,
        "waterfall": _render_waterfall,
        "area": _render_area,
        "lollipop": _render_lollipop,
        "donut": _render_donut,
        "kpi_card": _render_kpi_card,
        "multi_line": _render_multi_line,
        "stacked_bar": _render_stacked_bar,
        "radar": _render_radar,
        "funnel": _render_funnel,
        "scatter": _render_scatter,
        "gauge": _render_gauge,
        "waffle": _render_waffle,
        "gantt": _render_gantt,
    }
    renderer = renderers.get(chart_type)
    if not renderer:
        return f'<text x="100" y="100" font-family="{FONT_BODY}" font-size="14" fill="{COLORS["danger"]}">不支持的图表类型: {_escape(chart_type)}</text>'

    # Save current state before applying per-render theme
    _saved = None
    if theme:
        _saved = {
            "colors": dict(COLORS),
            "series": list(SERIES_COLORS),
            "font_body": FONT_BODY,
            "font_mono": FONT_MONO,
            "font_heading": FONT_HEADING,
            "border_radius": BORDER_RADIUS,
            "margin_left": CHART_MARGIN_LEFT,
            "margin_right": CHART_MARGIN_RIGHT,
            "margin_top": CHART_MARGIN_TOP,
            "margin_bottom": CHART_MARGIN_BOTTOM,
            "accent_line_width": ACCENT_LINE_WIDTH,
            "card_stroke_width": CARD_STROKE_WIDTH,
            "decoration": DECORATION,
        }
        apply_theme(theme)

    # ── Semantic color override (applied after theme, before renderer) ──
    _semantic_override = None
    semantic_cfg = config.get("semantic_colors")
    if semantic_cfg:
        labels = _extract_data_labels(config)
        if labels:
            hints = semantic_cfg if isinstance(semantic_cfg, dict) else None
            resolved = resolve_semantic_colors(labels, hints)
            if resolved:
                _semantic_override = list(SERIES_COLORS)
                SERIES_COLORS[:] = resolved

    try:
        result = renderer(config)
    finally:
        # Restore semantic color override first
        if _semantic_override is not None:
            SERIES_COLORS[:] = _semantic_override
        if _saved is not None:
            # Restore to the state BEFORE per-render theme, not to hardcoded defaults
            COLORS.update(_saved["colors"])
            SERIES_COLORS[:] = _saved["series"]
            FONT_BODY = _saved["font_body"]
            FONT_MONO = _saved["font_mono"]
            FONT_HEADING = _saved["font_heading"]
            BORDER_RADIUS = _saved["border_radius"]
            CHART_MARGIN_LEFT = _saved["margin_left"]
            CHART_MARGIN_RIGHT = _saved["margin_right"]
            CHART_MARGIN_TOP = _saved["margin_top"]
            CHART_MARGIN_BOTTOM = _saved["margin_bottom"]
            ACCENT_LINE_WIDTH = _saved["accent_line_width"]
            CARD_STROKE_WIDTH = _saved["card_stroke_width"]
            DECORATION = _saved["decoration"]

    return result


def _render_bar(config: dict) -> str:
    """柱状图"""
    data = config["data"]
    categories = data["categories"]
    series_list = data["series"]
    n_cat = len(categories)
    n_ser = len(series_list)

    # 图表区域
    W = config.get("width", 600)
    H = config.get("height", 400)
    ox = config.get("x", 80)
    oy = config.get("y", 130)

    # 留白
    margin_left = CHART_MARGIN_LEFT
    margin_bottom = CHART_MARGIN_BOTTOM
    margin_top = CHART_MARGIN_TOP
    margin_right = CHART_MARGIN_RIGHT
    chart_w = W - margin_left - margin_right
    chart_h = H - margin_top - margin_bottom
    cx = ox + margin_left
    cy = oy + margin_top

    # 数据范围
    all_values = [v for s in series_list for v in s["values"]]
    if not all_values:
        return ""  # 空数据保护
    y_max = _nice_max(max(all_values))
    y_min = 0

    # 柱子尺寸
    group_width = chart_w / n_cat
    bar_gap = 4
    total_bar_width = group_width * 0.6
    bar_width = (total_bar_width - (n_ser - 1) * bar_gap) / n_ser

    parts = []

    # Y轴网格线和标签
    n_ticks = 5
    for i in range(n_ticks + 1):
        tick_val = y_min + (y_max - y_min) * i / n_ticks
        tick_y = cy + chart_h - (chart_h * i / n_ticks)
        parts.append(
            f'<line x1="{cx}" y1="{tick_y}" x2="{cx + chart_w}" y2="{tick_y}" '
            f'stroke="{COLORS["border"]}" stroke-width="0.5" stroke-dasharray="4,4"/>'
        )
        parts.append(
            f'<text x="{cx - 8}" y="{tick_y + 4}" text-anchor="end" '
            f'font-family="{FONT_MONO}" font-size="10" fill="{COLORS["light"]}">'
            f'{_format_number(tick_val)}</text>'
        )

    # 柱子
    for si, series in enumerate(series_list):
        color = SERIES_COLORS[si % len(SERIES_COLORS)]
        for ci, val in enumerate(series["values"]):
            bar_h = (val - y_min) / (y_max - y_min) * chart_h
            bar_x = cx + ci * group_width + (group_width - total_bar_width) / 2 + si * (bar_width + bar_gap)
            bar_y = cy + chart_h - bar_h
            parts.append(
                f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_width:.1f}" '
                f'height="{bar_h:.1f}" rx="{BORDER_RADIUS}" fill="{color}"/>'
            )
            # 数据标签
            parts.append(
                f'<text x="{bar_x + bar_width / 2:.1f}" y="{bar_y - 6:.1f}" text-anchor="middle" '
                f'font-family="{FONT_MONO}" font-size="10" fill="{COLORS["body"]}">'
                f'{_format_number(val)}</text>'
            )

    # X轴标签
    for ci, cat in enumerate(categories):
        label_x = cx + ci * group_width + group_width / 2
        label_y = cy + chart_h + 20
        parts.append(
            f'<text x="{label_x:.1f}" y="{label_y}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="11" fill="{COLORS["medium"]}">'
            f'{_escape(cat)}</text>'
        )

    # X轴线
    parts.append(
        f'<line x1="{cx}" y1="{cy + chart_h}" x2="{cx + chart_w}" y2="{cy + chart_h}" '
        f'stroke="{COLORS["border"]}" stroke-width="0.5"/>'
    )

    # 图例（直接标注在柱子上方，不用独立图例）
    if n_ser > 1:
        for si, series in enumerate(series_list):
            legend_x = cx + si * 120
            legend_y = oy + 15
            color = SERIES_COLORS[si % len(SERIES_COLORS)]
            parts.append(
                f'<rect x="{legend_x}" y="{legend_y - 8}" width="12" height="8" rx="1" fill="{color}"/>'
            )
            parts.append(
                f'<text x="{legend_x + 16}" y="{legend_y}" '
                f'font-family="{FONT_BODY}" font-size="10" fill="{COLORS["body"]}">'
                f'{_escape(series["name"])}</text>'
            )

    # 单位标注
    if config.get("unit"):
        parts.append(
            f'<text x="{cx}" y="{cy - 8}" '
            f'font-family="{FONT_BODY}" font-size="10" fill="{COLORS["light"]}">'
            f'单位：{_escape(config["unit"])}</text>'
        )

    return "\n".join(parts)


def _render_line(config: dict) -> str:
    """折线图"""
    data = config["data"]
    categories = data["categories"]
    series_list = data["series"]
    n_cat = len(categories)

    if n_cat <= 1:
        # 单数据点：画一条水平线
        W = config.get("width", 600)
        H = config.get("height", 400)
        ox = config.get("x", 80)
        oy = config.get("y", 130)
        margin_left = CHART_MARGIN_LEFT
        margin_top = CHART_MARGIN_TOP
        margin_right = CHART_MARGIN_RIGHT
        chart_w = W - margin_left - margin_right
        chart_h = H - margin_top - CHART_MARGIN_BOTTOM
        chart_left = ox + margin_left
        all_values = [v for s in series_list for v in s["values"]]
        y_val = all_values[0] if all_values else 0
        y_min_val = min(0, y_val)
        y_max_val = _nice_max(max(all_values)) if all_values else 10
        y_range = y_max_val - y_min_val
        y_pos = oy + margin_top + chart_h - (y_val - y_min_val) / max(y_range, 1) * chart_h
        return f'<line x1="{chart_left}" y1="{y_pos:.1f}" x2="{chart_left + chart_w}" y2="{y_pos:.1f}" stroke="{COLORS["primary"]}" stroke-width="2"/>'

    W = config.get("width", 600)
    H = config.get("height", 400)
    ox = config.get("x", 80)
    oy = config.get("y", 130)

    margin_left = CHART_MARGIN_LEFT
    margin_bottom = CHART_MARGIN_BOTTOM
    margin_top = CHART_MARGIN_TOP
    margin_right = CHART_MARGIN_RIGHT
    chart_w = W - margin_left - margin_right
    chart_h = H - margin_top - margin_bottom
    cx = ox + margin_left
    cy = oy + margin_top

    all_values = [v for s in series_list for v in s["values"]]
    y_max = _nice_max(max(all_values))
    y_min = min(0, min(all_values))

    parts = []

    # Y轴网格
    n_ticks = 5
    for i in range(n_ticks + 1):
        tick_val = y_min + (y_max - y_min) * i / n_ticks
        tick_y = cy + chart_h - (chart_h * i / n_ticks)
        parts.append(
            f'<line x1="{cx}" y1="{tick_y}" x2="{cx + chart_w}" y2="{tick_y}" '
            f'stroke="{COLORS["border"]}" stroke-width="0.5" stroke-dasharray="4,4"/>'
        )
        parts.append(
            f'<text x="{cx - 8}" y="{tick_y + 4}" text-anchor="end" '
            f'font-family="{FONT_MONO}" font-size="10" fill="{COLORS["light"]}">'
            f'{_format_number(tick_val)}</text>'
        )

    # X轴标签
    for ci, cat in enumerate(categories):
        label_x = cx + ci * chart_w / (n_cat - 1)
        label_y = cy + chart_h + 20
        parts.append(
            f'<text x="{label_x:.1f}" y="{label_y}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="11" fill="{COLORS["medium"]}">'
            f'{_escape(cat)}</text>'
        )

    # 折线 + 数据点
    for si, series in enumerate(series_list):
        color = SERIES_COLORS[si % len(SERIES_COLORS)]
        points = []
        for ci, val in enumerate(series["values"]):
            px = cx + ci * chart_w / (n_cat - 1)
            py = cy + chart_h - (val - y_min) / (y_max - y_min) * chart_h
            points.append(f"{px:.1f},{py:.1f}")

        # 折线
        parts.append(
            f'<polyline points="{" ".join(points)}" '
            f'fill="none" stroke="{color}" stroke-width="2"/>'
        )

        # 数据点
        for ci, val in enumerate(series["values"]):
            px = cx + ci * chart_w / (n_cat - 1)
            py = cy + chart_h - (val - y_min) / (y_max - y_min) * chart_h
            parts.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{color}"/>'
            )
            parts.append(
                f'<text x="{px:.1f}" y="{py - 10:.1f}" text-anchor="middle" '
                f'font-family="{FONT_MONO}" font-size="10" fill="{COLORS["body"]}">'
                f'{_format_number(val)}</text>'
            )

    # X轴线
    parts.append(
        f'<line x1="{cx}" y1="{cy + chart_h}" x2="{cx + chart_w}" y2="{cy + chart_h}" '
        f'stroke="{COLORS["border"]}" stroke-width="0.5"/>'
    )

    # 单位
    if config.get("unit"):
        parts.append(
            f'<text x="{cx}" y="{cy - 8}" '
            f'font-family="{FONT_BODY}" font-size="10" fill="{COLORS["light"]}">'
            f'单位：{_escape(config["unit"])}</text>'
        )

    return "\n".join(parts)


def _render_horizontal_bar(config: dict) -> str:
    """水平条形图"""
    data = config["data"]
    categories = data["categories"]
    values = data["series"][0]["values"]  # 水平条形图只取第一个系列
    n = len(categories)

    W = config.get("width", 600)
    H = config.get("height", 400)
    ox = config.get("x", 80)
    oy = config.get("y", 130)

    margin_left = CHART_MARGIN_LEFT * 2       # 120 base, wider for labels
    margin_bottom = CHART_MARGIN_BOTTOM // 2   # 20 base
    margin_top = int(CHART_MARGIN_TOP * 0.67)  # 20 base
    margin_right = CHART_MARGIN_RIGHT * 3      # 60 base, wider for values
    chart_w = W - margin_left - margin_right
    chart_h = H - margin_top - margin_bottom
    cx = ox + margin_left
    cy = oy + margin_top

    max_val = _nice_max(max(values))
    bar_height = min(40, (chart_h - (n - 1) * 8) / n)
    bar_gap = 8

    parts = []

    for i in range(n):
        bar_w = values[i] / max_val * chart_w
        bar_y = cy + i * (bar_height + bar_gap)

        # 背景条
        parts.append(
            f'<rect x="{cx}" y="{bar_y}" width="{chart_w}" height="{bar_height}" '
            f'rx="{BORDER_RADIUS}" fill="{COLORS["surface"]}"/>'
        )

        # 数据条
        parts.append(
            f'<rect x="{cx}" y="{bar_y}" width="{bar_w:.1f}" height="{bar_height}" '
            f'rx="{BORDER_RADIUS}" fill="{COLORS["primary"]}"/>'
        )

        # 类别标签（左侧）
        parts.append(
            f'<text x="{cx - 8}" y="{bar_y + bar_height / 2 + 4}" text-anchor="end" '
            f'font-family="{FONT_BODY}" font-size="12" fill="{COLORS["body"]}">'
            f'{_escape(categories[i])}</text>'
        )

        # 数值标签（条形右侧）
        parts.append(
            f'<text x="{cx + bar_w + 8:.1f}" y="{bar_y + bar_height / 2 + 4}" '
            f'font-family="{FONT_MONO}" font-size="12" fill="{COLORS["body"]}">'
            f'{_format_number(values[i])}</text>'
        )

    # 单位
    if config.get("unit"):
        parts.append(
            f'<text x="{ox}" y="{oy + 10}" '
            f'font-family="{FONT_BODY}" font-size="10" fill="{COLORS["light"]}">'
            f'单位：{_escape(config["unit"])}</text>'
        )

    return "\n".join(parts)


def _render_waterfall(config: dict) -> str:
    """瀑布图"""
    data = config["data"]
    categories = data["categories"]
    values = data["series"][0]["values"]  # 瀑布图只取一个系列（增减值）
    n = len(categories)

    W = config.get("width", 600)
    H = config.get("height", 400)
    ox = config.get("x", 80)
    oy = config.get("y", 130)

    margin_left = CHART_MARGIN_LEFT
    margin_bottom = CHART_MARGIN_BOTTOM
    margin_top = CHART_MARGIN_TOP
    margin_right = CHART_MARGIN_RIGHT
    chart_w = W - margin_left - margin_right
    chart_h = H - margin_top - margin_bottom
    cx = ox + margin_left
    cy = oy + margin_top

    # 计算累计值
    cumulative = [0]
    for v in values:
        cumulative.append(cumulative[-1] + v)

    y_min_val = min(cumulative)
    y_max_val = max(cumulative)
    y_range = _nice_max(y_max_val - min(0, y_min_val))

    bar_width = chart_w / n * 0.5
    bar_gap = chart_w / n * 0.5

    parts = []

    # Y轴网格
    n_ticks = 5
    for i in range(n_ticks + 1):
        tick_val = y_min_val + y_range * i / n_ticks
        tick_y = cy + chart_h - (chart_h * i / n_ticks)
        parts.append(
            f'<line x1="{cx}" y1="{tick_y}" x2="{cx + chart_w}" y2="{tick_y}" '
            f'stroke="{COLORS["border"]}" stroke-width="0.5" stroke-dasharray="4,4"/>'
        )

    # 瀑布柱子
    for i in range(n):
        start_val = cumulative[i]
        end_val = cumulative[i + 1]
        delta = values[i]

        if i == 0:
            # 起始柱（蓝色）
            color = COLORS["primary"]
            bar_bottom = cy + chart_h - (start_val - min(0, y_min_val)) / y_range * chart_h
            bar_top = cy + chart_h - (end_val - min(0, y_min_val)) / y_range * chart_h
        elif i == n - 1:
            # 合计柱（深蓝）
            color = COLORS["primary_dk"]
            bar_bottom = cy + chart_h
            bar_top = cy + chart_h - (end_val - min(0, y_min_val)) / y_range * chart_h
        else:
            # 增减柱（绿色正/红色负）
            color = COLORS["success"] if delta >= 0 else COLORS["danger"]
            if delta >= 0:
                bar_bottom = cy + chart_h - (start_val - min(0, y_min_val)) / y_range * chart_h
                bar_top = cy + chart_h - (end_val - min(0, y_min_val)) / y_range * chart_h
            else:
                bar_bottom = cy + chart_h - (end_val - min(0, y_min_val)) / y_range * chart_h
                bar_top = cy + chart_h - (start_val - min(0, y_min_val)) / y_range * chart_h

        bar_x = cx + i * (bar_width + bar_gap) + bar_gap / 2
        bar_h = abs(bar_bottom - bar_top)

        parts.append(
            f'<rect x="{bar_x:.1f}" y="{min(bar_top, bar_bottom):.1f}" '
            f'width="{bar_width:.1f}" height="{bar_h:.1f}" rx="{BORDER_RADIUS}" fill="{color}"/>'
        )

        # 连接线（从前一根柱子顶部到当前柱子起始）
        if i > 0 and i < n - 1:
            prev_x = cx + (i - 1) * (bar_width + bar_gap) + bar_gap / 2 + bar_width
            prev_y = cy + chart_h - (cumulative[i] - min(0, y_min_val)) / y_range * chart_h
            curr_x = bar_x
            parts.append(
                f'<line x1="{prev_x:.1f}" y1="{prev_y:.1f}" '
                f'x2="{curr_x:.1f}" y2="{prev_y:.1f}" '
                f'stroke="{COLORS["border"]}" stroke-width="0.5" stroke-dasharray="4,4"/>'
            )

        # 数据标签
        label_y = min(bar_top, bar_bottom) - 8
        parts.append(
            f'<text x="{bar_x + bar_width / 2:.1f}" y="{label_y:.1f}" text-anchor="middle" '
            f'font-family="{FONT_MONO}" font-size="11" fill="{COLORS["body"]}">'
            f'{_format_number(abs(delta)) if i < n - 1 else _format_number(end_val)}</text>'
        )

        # X轴标签
        parts.append(
            f'<text x="{bar_x + bar_width / 2:.1f}" y="{cy + chart_h + 20}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="11" fill="{COLORS["medium"]}">'
            f'{_escape(categories[i])}</text>'
        )

    # X轴线
    parts.append(
        f'<line x1="{cx}" y1="{cy + chart_h}" x2="{cx + chart_w}" y2="{cy + chart_h}" '
        f'stroke="{COLORS["border"]}" stroke-width="0.5"/>'
    )

    return "\n".join(parts)


def _render_area(config: dict) -> str:
    """面积图"""
    data = config["data"]
    categories = data["categories"]
    series_list = data["series"]
    n_cat = len(categories)

    if n_cat <= 1:
        # 单数据点：画一条水平线
        y_val = series_list[0]["values"][0] if series_list and series_list[0]["values"] else 0
        chart_left = config.get("x", 80) + 60
        chart_w = config.get("width", 600) - 60 - 20
        y_pos = config.get("y", 130) + 30 + (config.get("height", 400) - 30 - 40) / 2
        return f'<line x1="{chart_left}" y1="{y_pos:.1f}" x2="{chart_left + chart_w}" y2="{y_pos:.1f}" stroke="{COLORS["primary"]}" stroke-width="2"/>'

    W = config.get("width", 600)
    H = config.get("height", 400)
    ox = config.get("x", 80)
    oy = config.get("y", 130)

    margin_left = CHART_MARGIN_LEFT
    margin_bottom = CHART_MARGIN_BOTTOM
    margin_top = CHART_MARGIN_TOP
    margin_right = CHART_MARGIN_RIGHT
    chart_w = W - margin_left - margin_right
    chart_h = H - margin_top - margin_bottom
    cx = ox + margin_left
    cy = oy + margin_top

    all_values = [v for s in series_list for v in s["values"]]
    y_max = _nice_max(max(all_values))
    y_min = 0

    parts = []

    # Y轴网格
    n_ticks = 5
    for i in range(n_ticks + 1):
        tick_val = y_min + (y_max - y_min) * i / n_ticks
        tick_y = cy + chart_h - (chart_h * i / n_ticks)
        parts.append(
            f'<line x1="{cx}" y1="{tick_y}" x2="{cx + chart_w}" y2="{tick_y}" '
            f'stroke="{COLORS["border"]}" stroke-width="0.5" stroke-dasharray="4,4"/>'
        )
        parts.append(
            f'<text x="{cx - 8}" y="{tick_y + 4}" text-anchor="end" '
            f'font-family="{FONT_MONO}" font-size="10" fill="{COLORS["light"]}">'
            f'{_format_number(tick_val)}</text>'
        )

    # 面积（从后往前绘制，确保前面的系列在上层）
    for si in range(len(series_list) - 1, -1, -1):
        series = series_list[si]
        color = SERIES_COLORS[si % len(SERIES_COLORS)]

        # 构建面积路径
        points_top = []
        for ci, val in enumerate(series["values"]):
            px = cx + ci * chart_w / (n_cat - 1)
            py = cy + chart_h - (val - y_min) / (y_max - y_min) * chart_h
            points_top.append(f"{px:.1f},{py:.1f}")

        # 面积多边形
        baseline = f"{cx + chart_w:.1f},{cy + chart_h:.1f} {cx:.1f},{cy + chart_h:.1f}"
        polygon_points = " ".join(points_top) + " " + baseline
        parts.append(
            f'<polygon points="{polygon_points}" fill="{color}" fill-opacity="0.3"/>'
        )

        # 顶部线
        parts.append(
            f'<polyline points="{" ".join(points_top)}" '
            f'fill="none" stroke="{color}" stroke-width="2"/>'
        )

    # X轴标签
    for ci, cat in enumerate(categories):
        label_x = cx + ci * chart_w / (n_cat - 1)
        label_y = cy + chart_h + 20
        parts.append(
            f'<text x="{label_x:.1f}" y="{label_y}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="11" fill="{COLORS["medium"]}">'
            f'{_escape(cat)}</text>'
        )

    # X轴线
    parts.append(
        f'<line x1="{cx}" y1="{cy + chart_h}" x2="{cx + chart_w}" y2="{cy + chart_h}" '
        f'stroke="{COLORS["border"]}" stroke-width="0.5"/>'
    )

    # 单位
    if config.get("unit"):
        parts.append(
            f'<text x="{cx}" y="{cy - 8}" '
            f'font-family="{FONT_BODY}" font-size="10" fill="{COLORS["light"]}">'
            f'单位：{_escape(config["unit"])}</text>'
        )

    return "\n".join(parts)


# ── Phase 1 扩展图表类型 ────────────────────────────────────────


def _render_lollipop(config: dict) -> str:
    """棒棒糖图 (Lollipop Chart)

    用垂直细线(stem) + 顶部圆点(circle)替代柱状图，适合比较 ≤8 个项目的排名和差距。
    输入格式同柱状图：categories + series（支持多系列）。
    输出：SVG片段，包含Y轴网格线、茎线、圆点、数值标签和类别标签。
    """
    data = config["data"]
    categories = data["categories"]
    series_list = data["series"]
    n_cat = len(categories)
    n_ser = len(series_list)

    W = config.get("width", 600)
    H = config.get("height", 400)
    ox = config.get("x", 80)
    oy = config.get("y", 130)

    margin_left = CHART_MARGIN_LEFT
    margin_bottom = CHART_MARGIN_BOTTOM
    margin_top = CHART_MARGIN_TOP
    margin_right = CHART_MARGIN_RIGHT
    chart_w = W - margin_left - margin_right
    chart_h = H - margin_top - margin_bottom
    cx = ox + margin_left
    cy = oy + margin_top

    all_values = [v for s in series_list for v in s["values"]]
    y_max = _nice_max(max(all_values))
    y_min = 0

    group_width = chart_w / n_cat
    stem_width = 2.5
    circle_r = 15

    parts = []

    # Y轴网格线和标签
    n_ticks = 5
    for i in range(n_ticks + 1):
        tick_val = y_min + (y_max - y_min) * i / n_ticks
        tick_y = cy + chart_h - (chart_h * i / n_ticks)
        parts.append(
            f'<line x1="{cx}" y1="{tick_y}" x2="{cx + chart_w}" y2="{tick_y}" '
            f'stroke="{COLORS["border"]}" stroke-width="0.5" stroke-dasharray="4,4"/>'
        )
        parts.append(
            f'<text x="{cx - 8}" y="{tick_y + 4}" text-anchor="end" '
            f'font-family="{FONT_MONO}" font-size="10" fill="{COLORS["light"]}">'
            f'{_format_number(tick_val)}</text>'
        )

    # 棒棒糖：茎线 + 圆点 + 数值标签
    for si, series in enumerate(series_list):
        color = SERIES_COLORS[si % len(SERIES_COLORS)]
        stem_color = color
        for ci, val in enumerate(series["values"]):
            stem_x = (
                cx
                + ci * group_width
                + group_width / 2
                + (si - (n_ser - 1) / 2) * (circle_r * 2 + 6)
            )
            stem_bottom = cy + chart_h
            stem_top = cy + chart_h - (val - y_min) / (y_max - y_min) * chart_h

            # 茎线（半透明）
            parts.append(
                f'<line x1="{stem_x:.1f}" y1="{stem_bottom:.1f}" '
                f'x2="{stem_x:.1f}" y2="{stem_top:.1f}" '
                f'stroke="{stem_color}" stroke-opacity="0.4" stroke-width="{stem_width}"/>'
            )

            # 圆点（实心，系列色）
            parts.append(
                f'<circle cx="{stem_x:.1f}" cy="{stem_top:.1f}" r="{circle_r}" '
                f'fill="{color}"/>'
            )

            # 数值标签（白色文字，圆内居中）
            parts.append(
                f'<text x="{stem_x:.1f}" y="{stem_top + 4:.1f}" text-anchor="middle" '
                f'font-family="{FONT_MONO}" font-size="11" fill="{COLORS["white"]}">'
                f'{_format_number(val)}</text>'
            )

    # X轴类别标签
    for ci, cat in enumerate(categories):
        label_x = cx + ci * group_width + group_width / 2
        label_y = cy + chart_h + 20
        parts.append(
            f'<text x="{label_x:.1f}" y="{label_y}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="11" fill="{COLORS["medium"]}">'
            f'{_escape(cat)}</text>'
        )

    # X轴线
    parts.append(
        f'<line x1="{cx}" y1="{cy + chart_h}" x2="{cx + chart_w}" y2="{cy + chart_h}" '
        f'stroke="{COLORS["border"]}" stroke-width="0.5"/>'
    )

    # 多系列图例
    if n_ser > 1:
        for si, series in enumerate(series_list):
            legend_x = cx + si * 120
            legend_y = oy + 15
            color = SERIES_COLORS[si % len(SERIES_COLORS)]
            parts.append(
                f'<circle cx="{legend_x + 5}" cy="{legend_y - 4}" r="5" fill="{color}"/>'
            )
            parts.append(
                f'<text x="{legend_x + 16}" y="{legend_y}" '
                f'font-family="{FONT_BODY}" font-size="10" fill="{COLORS["body"]}">'
                f'{_escape(series["name"])}</text>'
            )

    # 单位标注
    if config.get("unit"):
        parts.append(
            f'<text x="{cx}" y="{cy - 8}" '
            f'font-family="{FONT_BODY}" font-size="10" fill="{COLORS["light"]}">'
            f'单位：{_escape(config["unit"])}</text>'
        )

    return "\n".join(parts)


def _render_donut(config: dict) -> str:
    """环形图 (Donut Chart)

    显示 3-6 个部分的比例构成，中心镂空显示合计数字。
    注意：这不是饼图（pie chart 已禁用），donut 有中空圆心。
    输入格式：categories + 单一系列（值代表比例）。
    输出：SVG片段，包含弧段(path)、中心总数、外围类别+百分比标签及引导线。
    """
    import math

    data = config["data"]
    categories = data["categories"]
    values = data["series"][0]["values"]
    n = len(categories)

    W = config.get("width", 600)
    H = config.get("height", 400)
    ox = config.get("x", 80)
    oy = config.get("y", 130)

    total = sum(values)

    # 圆心和半径（基于可用区域的较小维度）
    margin = 80
    available = min(W - margin * 2, H - margin * 2)
    outer_r = available / 2 * 0.72
    inner_r = outer_r * 0.6
    center_x = ox + W / 2
    center_y = oy + H / 2

    # 角度计算：从12点钟方向开始，顺时针（-PI/2 起始）
    start_angle = -math.pi / 2
    arcs = []
    for i in range(n):
        proportion = values[i] / total if total > 0 else 0
        sweep = proportion * 2 * math.pi
        # 限制最大弧度，避免SVG弧线退化
        if sweep > 2 * math.pi * 0.999:
            sweep = 2 * math.pi * 0.999
        arcs.append({
            "start": start_angle,
            "end": start_angle + sweep,
            "proportion": proportion,
            "index": i,
        })
        start_angle += sweep

    parts = []

    # 绘制弧段
    for arc in arcs:
        color = SERIES_COLORS[arc["index"] % len(SERIES_COLORS)]
        x1 = center_x + outer_r * math.cos(arc["start"])
        y1 = center_y + outer_r * math.sin(arc["start"])
        x2 = center_x + outer_r * math.cos(arc["end"])
        y2 = center_y + outer_r * math.sin(arc["end"])
        x3 = center_x + inner_r * math.cos(arc["end"])
        y3 = center_y + inner_r * math.sin(arc["end"])
        x4 = center_x + inner_r * math.cos(arc["start"])
        y4 = center_y + inner_r * math.sin(arc["start"])

        large_arc = 1 if (arc["end"] - arc["start"]) > math.pi else 0

        path = (
            f"M {x1:.2f},{y1:.2f} "
            f"A {outer_r:.2f},{outer_r:.2f} 0 {large_arc},1 {x2:.2f},{y2:.2f} "
            f"L {x3:.2f},{y3:.2f} "
            f"A {inner_r:.2f},{inner_r:.2f} 0 {large_arc},0 {x4:.2f},{y4:.2f} "
            f"Z"
        )
        parts.append(f'<path d="{path}" fill="{color}"/>')

    # 中心白色圆底 + 总数
    parts.append(
        f'<circle cx="{center_x:.1f}" cy="{center_y:.1f}" r="{inner_r - 6:.1f}" '
        f'fill="{COLORS["white"]}"/>'
    )
    parts.append(
        f'<text x="{center_x:.1f}" y="{center_y - 4:.1f}" text-anchor="middle" '
        f'font-family="{FONT_MONO}" font-size="28" font-weight="bold" '
        f'fill="{COLORS["near_black"]}">{_format_number(total)}</text>'
    )
    parts.append(
        f'<text x="{center_x:.1f}" y="{center_y + 16:.1f}" text-anchor="middle" '
        f'font-family="{FONT_BODY}" font-size="12" fill="{COLORS["medium"]}">合计</text>'
    )

    # 外围标签（引导线 + 类别名 + 百分比）
    label_r = outer_r + 12
    text_r = outer_r + 32

    for arc in arcs:
        mid_angle = (arc["start"] + arc["end"]) / 2
        is_right = math.cos(mid_angle) >= 0

        # 弧边点
        px = center_x + outer_r * math.cos(mid_angle)
        py = center_y + outer_r * math.sin(mid_angle)
        # 拐点
        bx = center_x + label_r * math.cos(mid_angle)
        by = center_y + label_r * math.sin(mid_angle)
        # 文本锚点（水平延伸）
        tx = center_x + text_r * math.cos(mid_angle)
        ty = center_y + text_r * math.sin(mid_angle)
        # 水平尾段
        hx = tx + (18 if is_right else -18)

        anchor = "start" if is_right else "end"
        text_x = hx + (4 if is_right else -4)

        # 引导线
        parts.append(
            f'<polyline points="{px:.1f},{py:.1f} {bx:.1f},{by:.1f} {hx:.1f},{by:.1f}" '
            f'fill="none" stroke="{COLORS["light"]}" stroke-width="1"/>'
        )
        # 弧边小圆点
        parts.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2" '
            f'fill="{SERIES_COLORS[arc["index"] % len(SERIES_COLORS)]}"/>'
        )
        # 类别名
        parts.append(
            f'<text x="{text_x:.1f}" y="{by - 1:.1f}" text-anchor="{anchor}" '
            f'font-family="{FONT_BODY}" font-size="11" fill="{COLORS["body"]}">'
            f'{_escape(categories[arc["index"]])}</text>'
        )
        # 百分比
        pct = f"{arc['proportion'] * 100:.1f}%"
        parts.append(
            f'<text x="{text_x:.1f}" y="{by + 13:.1f}" text-anchor="{anchor}" '
            f'font-family="{FONT_MONO}" font-size="10" fill="{COLORS["medium"]}">'
            f'{pct}</text>'
        )

    return "\n".join(parts)


def _render_kpi_card(config: dict) -> str:
    """KPI指标卡 (KPI Card)

    显示 1-4 个关键绩效指标，包含大字号数值、标签和趋势箭头。
    输入格式：config["kpis"] 列表，每项含 label/value/change/direction。
    示例: {"type": "kpi_card", "kpis": [
        {"label": "Revenue", "value": "¥2.4B", "change": "+12%", "direction": "up"}
    ]}
    输出：SVG片段，1-4 个KPI水平排列，含趋势箭头和百分比标注。
    """
    kpis = config.get("kpis", [])
    n = len(kpis)
    if n == 0:
        return ""

    W = config.get("width", 600)
    H = config.get("height", 400)
    ox = config.get("x", 80)
    oy = config.get("y", 130)

    # 水平等分
    card_w = W / n

    parts = []

    for i, kpi in enumerate(kpis):
        card_cx = ox + i * card_w + card_w / 2
        card_cy = oy + H / 2

        label = kpi.get("label", "")
        value = kpi.get("value", "")
        change = kpi.get("change", "")
        direction = kpi.get("direction", "up")

        # 卡片间分隔线（第一张卡片之前不画）
        if i > 0:
            sep_x = ox + i * card_w
            parts.append(
                f'<line x1="{sep_x:.1f}" y1="{oy + 30:.1f}" '
                f'x2="{sep_x:.1f}" y2="{oy + H - 30:.1f}" '
                f'stroke="{COLORS["border"]}" stroke-width="0.5"/>'
            )

        # 数值（大字号，深色，居中偏上）
        val_font = 54 if n <= 2 else 48
        parts.append(
            f'<text x="{card_cx:.1f}" y="{card_cy - 12:.1f}" text-anchor="middle" '
            f'font-family="{FONT_MONO}" font-size="{val_font}" font-weight="bold" '
            f'fill="{COLORS["near_black"]}">{_escape(value)}</text>'
        )

        # 标签（灰色，数值下方）
        parts.append(
            f'<text x="{card_cx:.1f}" y="{card_cy + 18:.1f}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="14" fill="{COLORS["medium"]}">'
            f'{_escape(label)}</text>'
        )

        # 趋势指示器（箭头 + 百分比）
        if change:
            if direction == "up":
                arrow_color = COLORS["success"]
                arrow = "\u25B2"  # ▲
            else:
                arrow_color = COLORS["danger"]
                arrow = "\u25BC"  # ▼

            parts.append(
                f'<text x="{card_cx:.1f}" y="{card_cy + 42:.1f}" text-anchor="middle" '
                f'font-family="{FONT_MONO}" font-size="14" fill="{arrow_color}">'
                f'{arrow} {_escape(change)}</text>'
            )

    return "\n".join(parts)


# ── Phase 2 扩展图表类型 ────────────────────────────────────────


def _render_multi_line(config: dict) -> str:
    """多系列折线图 (Multi-series Line Chart)

    专为 2-5 个系列的对比优化，每个系列使用不同颜色和可选虚线样式。
    输入格式同折线图：categories + series（2-5个系列）。
    输出：SVG片段，包含Y轴网格线、X轴类别标签、多条折线、数据点和右上角图例。
    """
    data = config["data"]
    categories = data["categories"]
    series_list = data["series"]
    n_cat = len(categories)

    if n_cat <= 1:
        # 单数据点：画一条水平线
        y_val = series_list[0]["values"][0] if series_list and series_list[0]["values"] else 0
        chart_left = config.get("x", 80) + 60
        chart_w = config.get("width", 600) - 60 - 120
        y_pos = config.get("y", 130) + 40 + (config.get("height", 400) - 40 - 40) / 2
        return f'<line x1="{chart_left}" y1="{y_pos:.1f}" x2="{chart_left + chart_w}" y2="{y_pos:.1f}" stroke="{COLORS["primary"]}" stroke-width="2"/>'

    W = config.get("width", 600)
    H = config.get("height", 400)
    ox = config.get("x", 80)
    oy = config.get("y", 130)

    margin_left = CHART_MARGIN_LEFT
    margin_bottom = CHART_MARGIN_BOTTOM
    margin_top = int(CHART_MARGIN_TOP * 1.33)  # 40 base, extra space for title
    margin_right = CHART_MARGIN_RIGHT * 6      # 120 base, legend space
    chart_w = W - margin_left - margin_right
    chart_h = H - margin_top - margin_bottom
    cx = ox + margin_left
    cy = oy + margin_top

    all_values = [v for s in series_list for v in s["values"]]
    y_max = _nice_max(max(all_values))
    y_min = min(0, min(all_values))

    # 虚线样式（可选）
    dash_patterns = ["", "8,4", "4,4", "8,4,2,4", "2,2"]

    parts = []

    # Y轴网格
    n_ticks = 5
    for i in range(n_ticks + 1):
        tick_val = y_min + (y_max - y_min) * i / n_ticks
        tick_y = cy + chart_h - (chart_h * i / n_ticks)
        parts.append(
            f'<line x1="{cx}" y1="{tick_y}" x2="{cx + chart_w}" y2="{tick_y}" '
            f'stroke="{COLORS["border"]}" stroke-width="0.5" stroke-dasharray="4,4"/>'
        )
        parts.append(
            f'<text x="{cx - 8}" y="{tick_y + 4}" text-anchor="end" '
            f'font-family="{FONT_MONO}" font-size="10" fill="{COLORS["light"]}">'
            f'{_format_number(tick_val)}</text>'
        )

    # X轴标签
    for ci, cat in enumerate(categories):
        label_x = cx + ci * chart_w / (n_cat - 1)
        label_y = cy + chart_h + 20
        parts.append(
            f'<text x="{label_x:.1f}" y="{label_y}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="11" fill="{COLORS["medium"]}">'
            f'{_escape(cat)}</text>'
        )

    # 折线 + 数据点
    for si, series in enumerate(series_list):
        color = SERIES_COLORS[si % len(SERIES_COLORS)]
        dash = dash_patterns[si % len(dash_patterns)] if config.get("dash") else ""
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""

        points = []
        for ci, val in enumerate(series["values"]):
            px = cx + ci * chart_w / (n_cat - 1)
            py = cy + chart_h - (val - y_min) / (y_max - y_min) * chart_h
            points.append(f"{px:.1f},{py:.1f}")

        # 折线
        parts.append(
            f'<polyline points="{" ".join(points)}" '
            f'fill="none" stroke="{color}" stroke-width="2"{dash_attr}/>'
        )

        # 数据点
        for ci, val in enumerate(series["values"]):
            px = cx + ci * chart_w / (n_cat - 1)
            py = cy + chart_h - (val - y_min) / (y_max - y_min) * chart_h
            parts.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{color}"/>'
            )

    # X轴线
    parts.append(
        f'<line x1="{cx}" y1="{cy + chart_h}" x2="{cx + chart_w}" y2="{cy + chart_h}" '
        f'stroke="{COLORS["border"]}" stroke-width="0.5"/>'
    )

    # 图例（右上角）
    for si, series in enumerate(series_list):
        legend_x = cx + chart_w + 10
        legend_y = cy + si * 20
        color = SERIES_COLORS[si % len(SERIES_COLORS)]
        parts.append(
            f'<line x1="{legend_x}" y1="{legend_y}" x2="{legend_x + 20}" y2="{legend_y}" '
            f'stroke="{color}" stroke-width="2"/>'
        )
        parts.append(
            f'<circle cx="{legend_x + 10}" cy="{legend_y}" r="3" fill="{color}"/>'
        )
        parts.append(
            f'<text x="{legend_x + 26}" y="{legend_y + 4}" '
            f'font-family="{FONT_BODY}" font-size="10" fill="{COLORS["body"]}">'
            f'{_escape(series["name"])}</text>'
        )

    # 单位
    if config.get("unit"):
        parts.append(
            f'<text x="{cx}" y="{cy - 8}" '
            f'font-family="{FONT_BODY}" font-size="10" fill="{COLORS["light"]}">'
            f'单位：{_escape(config["unit"])}</text>'
        )

    return "\n".join(parts)


def _render_stacked_bar(config: dict) -> str:
    """堆叠柱状图 (Stacked Bar Chart)

    垂直堆叠柱状图，显示各系列的组成比例。
    输入格式：categories + series（多个系列）。
    输出：SVG片段，包含Y轴累计值、堆叠柱段、图例和可选百分比模式。
    """
    data = config["data"]
    categories = data["categories"]
    series_list = data["series"]
    n_cat = len(categories)
    n_ser = len(series_list)

    W = config.get("width", 600)
    H = config.get("height", 400)
    ox = config.get("x", 80)
    oy = config.get("y", 130)

    margin_left = CHART_MARGIN_LEFT
    margin_bottom = CHART_MARGIN_BOTTOM
    margin_top = CHART_MARGIN_TOP
    margin_right = CHART_MARGIN_RIGHT * 6  # 120 base, legend space
    chart_w = W - margin_left - margin_right
    chart_h = H - margin_top - margin_bottom
    cx = ox + margin_left
    cy = oy + margin_top

    percentage_mode = config.get("percentage", False)

    # 计算每个类别的累计值
    cumulative_values = []
    for ci in range(n_cat):
        total = sum(s["values"][ci] for s in series_list)
        cumulative_values.append(total)

    y_max = _nice_max(max(cumulative_values)) if not percentage_mode else 100
    y_min = 0

    group_width = chart_w / n_cat
    bar_width = group_width * 0.6

    parts = []

    # Y轴网格线和标签
    n_ticks = 5
    for i in range(n_ticks + 1):
        tick_val = y_min + (y_max - y_min) * i / n_ticks
        tick_y = cy + chart_h - (chart_h * i / n_ticks)
        parts.append(
            f'<line x1="{cx}" y1="{tick_y}" x2="{cx + chart_w}" y2="{tick_y}" '
            f'stroke="{COLORS["border"]}" stroke-width="0.5" stroke-dasharray="4,4"/>'
        )
        parts.append(
            f'<text x="{cx - 8}" y="{tick_y + 4}" text-anchor="end" '
            f'font-family="{FONT_MONO}" font-size="10" fill="{COLORS["light"]}">'
            f'{_format_number(tick_val)}{"%" if percentage_mode else ""}</text>'
        )

    # 堆叠柱段
    for ci in range(n_cat):
        bar_x = cx + ci * group_width + (group_width - bar_width) / 2
        current_y = cy + chart_h

        for si, series in enumerate(series_list):
            val = series["values"][ci]
            if percentage_mode:
                total = cumulative_values[ci]
                val_pct = (val / total * 100) if total > 0 else 0
                bar_h = val_pct / 100 * chart_h
            else:
                bar_h = (val - y_min) / (y_max - y_min) * chart_h

            color = SERIES_COLORS[si % len(SERIES_COLORS)]
            bar_y = current_y - bar_h

            parts.append(
                f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_width:.1f}" '
                f'height="{bar_h:.1f}" fill="{color}"/>'
            )

            # 数值标签（仅在柱段足够大时显示）
            if bar_h > 15:
                parts.append(
                    f'<text x="{bar_x + bar_width / 2:.1f}" y="{bar_y + bar_h / 2 + 4:.1f}" '
                    f'text-anchor="middle" font-family="{FONT_MONO}" font-size="10" '
                    f'fill="{COLORS["white"]}">{_format_number(val)}</text>'
                )

            current_y = bar_y

    # X轴标签
    for ci, cat in enumerate(categories):
        label_x = cx + ci * group_width + group_width / 2
        label_y = cy + chart_h + 20
        parts.append(
            f'<text x="{label_x:.1f}" y="{label_y}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="11" fill="{COLORS["medium"]}">'
            f'{_escape(cat)}</text>'
        )

    # X轴线
    parts.append(
        f'<line x1="{cx}" y1="{cy + chart_h}" x2="{cx + chart_w}" y2="{cy + chart_h}" '
        f'stroke="{COLORS["border"]}" stroke-width="0.5"/>'
    )

    # 图例（右侧）
    for si, series in enumerate(series_list):
        legend_x = cx + chart_w + 10
        legend_y = cy + si * 20
        color = SERIES_COLORS[si % len(SERIES_COLORS)]
        parts.append(
            f'<rect x="{legend_x}" y="{legend_y - 6}" width="12" height="12" rx="1" fill="{color}"/>'
        )
        parts.append(
            f'<text x="{legend_x + 18}" y="{legend_y + 4}" '
            f'font-family="{FONT_BODY}" font-size="10" fill="{COLORS["body"]}">'
            f'{_escape(series["name"])}</text>'
        )

    # 单位标注
    if config.get("unit") and not percentage_mode:
        parts.append(
            f'<text x="{cx}" y="{cy - 8}" '
            f'font-family="{FONT_BODY}" font-size="10" fill="{COLORS["light"]}">'
            f'单位：{_escape(config["unit"])}</text>'
        )

    return "\n".join(parts)


def _render_radar(config: dict) -> str:
    """雷达图 (Radar/Spider Chart)

    4-8 个轴从中心辐射，每个系列用半透明填充多边形表示。
    输入格式：config["data"] = {"axes": ["A","B","C","D","E"], "series": [{"name":"S1","values":[80,60,90,70,85]}]}
    输出：SVG片段，包含网格环、轴线、轴标签和数据多边形。
    """
    import math

    data = config["data"]
    axes = data["axes"]
    series_list = data["series"]
    n_axes = len(axes)
    n_ser = min(len(series_list), 3)  # 最多3个系列

    W = config.get("width", 600)
    H = config.get("height", 400)
    ox = config.get("x", 80)
    oy = config.get("y", 130)

    # 圆心和半径
    margin = 80
    available = min(W - margin * 2, H - margin * 2)
    radius = available / 2 * 0.7
    center_x = ox + W / 2
    center_y = oy + H / 2

    # 角度（从顶部开始，顺时针）
    angle_step = 2 * math.pi / n_axes
    angles = [-math.pi / 2 + i * angle_step for i in range(n_axes)]

    parts = []

    # 网格环（25%/50%/75%/100%）
    for pct in [0.25, 0.5, 0.75, 1.0]:
        r = radius * pct
        polygon_points = []
        for angle in angles:
            px = center_x + r * math.cos(angle)
            py = center_y + r * math.sin(angle)
            polygon_points.append(f"{px:.1f},{py:.1f}")
        parts.append(
            f'<polygon points="{" ".join(polygon_points)}" '
            f'fill="none" stroke="{COLORS["border"]}" stroke-width="0.5"/>'
        )

    # 轴线和标签
    for i, (angle, axis_label) in enumerate(zip(angles, axes)):
        # 轴线
        end_x = center_x + radius * math.cos(angle)
        end_y = center_y + radius * math.sin(angle)
        parts.append(
            f'<line x1="{center_x:.1f}" y1="{center_y:.1f}" '
            f'x2="{end_x:.1f}" y2="{end_y:.1f}" '
            f'stroke="{COLORS["border"]}" stroke-width="0.5"/>'
        )

        # 轴标签
        label_r = radius + 15
        label_x = center_x + label_r * math.cos(angle)
        label_y = center_y + label_r * math.sin(angle)
        anchor = "middle"
        if math.cos(angle) > 0.1:
            anchor = "start"
        elif math.cos(angle) < -0.1:
            anchor = "end"
        parts.append(
            f'<text x="{label_x:.1f}" y="{label_y + 4:.1f}" text-anchor="{anchor}" '
            f'font-family="{FONT_BODY}" font-size="11" fill="{COLORS["body"]}">'
            f'{_escape(axis_label)}</text>'
        )

    # 数据多边形
    max_val = 100  # 假设最大值为100
    for si in range(n_ser):
        series = series_list[si]
        values = series["values"]
        color = SERIES_COLORS[si % len(SERIES_COLORS)]

        polygon_points = []
        for i, (angle, val) in enumerate(zip(angles, values)):
            r = (val / max_val) * radius
            px = center_x + r * math.cos(angle)
            py = center_y + r * math.sin(angle)
            polygon_points.append(f"{px:.1f},{py:.1f}")

        # 填充多边形（半透明）
        parts.append(
            f'<polygon points="{" ".join(polygon_points)}" '
            f'fill="{color}" fill-opacity="0.2" stroke="{color}" stroke-width="2"/>'
        )

        # 数据点
        for i, (angle, val) in enumerate(zip(angles, values)):
            r = (val / max_val) * radius
            px = center_x + r * math.cos(angle)
            py = center_y + r * math.sin(angle)
            parts.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{color}"/>'
            )

    # 图例（顶部）
    if n_ser > 1:
        for si in range(n_ser):
            legend_x = ox + si * 120
            legend_y = oy + 15
            color = SERIES_COLORS[si % len(SERIES_COLORS)]
            parts.append(
                f'<rect x="{legend_x}" y="{legend_y - 6}" width="12" height="12" rx="1" fill="{color}"/>'
            )
            parts.append(
                f'<text x="{legend_x + 18}" y="{legend_y + 4}" '
                f'font-family="{FONT_BODY}" font-size="10" fill="{COLORS["body"]}">'
                f'{_escape(series_list[si]["name"])}</text>'
            )

    return "\n".join(parts)


def _render_funnel(config: dict) -> str:
    """漏斗图 (Funnel Chart)

    水平梯形从上到下逐渐变窄，显示各阶段的转化。
    输入格式：config["stages"] = [{"label":"Visit","value":10000}, {"label":"Sign up","value":5000}, ...]
    输出：SVG片段，包含梯形、左侧标签和右侧数值。
    """
    stages = config.get("stages", [])
    n = len(stages)
    if n == 0:
        return ""

    W = config.get("width", 600)
    H = config.get("height", 400)
    ox = config.get("x", 80)
    oy = config.get("y", 130)

    margin_left = CHART_MARGIN_LEFT * 2    # 120 base, centering
    margin_right = CHART_MARGIN_RIGHT * 5  # 100 base
    margin_top = int(CHART_MARGIN_TOP * 0.67)   # 20 base
    margin_bottom = CHART_MARGIN_BOTTOM // 2    # 20 base
    chart_w = W - margin_left - margin_right
    chart_h = H - margin_top - margin_bottom
    cx = ox + margin_left
    cy = oy + margin_top

    max_val = stages[0]["value"]
    stage_height = chart_h / n * 0.85
    stage_gap = chart_h / n * 0.15

    parts = []

    for i, stage in enumerate(stages):
        label = stage["label"]
        value = stage["value"]

        # 计算梯形宽度（从上到下递减）
        top_width = chart_w * (stages[i]["value"] / max_val)
        bottom_width = chart_w * (stages[i + 1]["value"] / max_val) if i < n - 1 else top_width * 0.8

        # 颜色渐变（从主色到强调色）
        color_ratio = i / (n - 1) if n > 1 else 0
        r1, g1, b1 = int(COLORS["primary"][1:3], 16), int(COLORS["primary"][3:5], 16), int(COLORS["primary"][5:7], 16)
        r2, g2, b2 = int(COLORS["accent"][1:3], 16), int(COLORS["accent"][3:5], 16), int(COLORS["accent"][5:7], 16)
        r = int(r1 + (r2 - r1) * color_ratio)
        g = int(g1 + (g2 - g1) * color_ratio)
        b = int(b1 + (b2 - b1) * color_ratio)
        color = f"#{r:02x}{g:02x}{b:02x}"

        # 梯形坐标
        stage_y = cy + i * (stage_height + stage_gap)
        top_left = cx + (chart_w - top_width) / 2
        top_right = cx + (chart_w + top_width) / 2
        bottom_left = cx + (chart_w - bottom_width) / 2
        bottom_right = cx + (chart_w + bottom_width) / 2

        # 绘制梯形
        path = (
            f"M {top_left:.1f},{stage_y:.1f} "
            f"L {top_right:.1f},{stage_y:.1f} "
            f"L {bottom_right:.1f},{stage_y + stage_height:.1f} "
            f"L {bottom_left:.1f},{stage_y + stage_height:.1f} Z"
        )
        parts.append(f'<path d="{path}" fill="{color}"/>')

        # 左侧标签
        parts.append(
            f'<text x="{cx - 10}" y="{stage_y + stage_height / 2 + 4:.1f}" text-anchor="end" '
            f'font-family="{FONT_BODY}" font-size="12" fill="{COLORS["body"]}">'
            f'{_escape(label)}</text>'
        )

        # 右侧数值
        parts.append(
            f'<text x="{cx + chart_w + 10}" y="{stage_y + stage_height / 2 + 4:.1f}" '
            f'font-family="{FONT_MONO}" font-size="12" fill="{COLORS["body"]}">'
            f'{_format_number(value)}</text>'
        )

    return "\n".join(parts)


def _render_scatter(config: dict) -> str:
    """散点图 (Scatter Plot)

    X-Y坐标点显示为圆形，可选趋势线和多系列。
    输入格式：config["data"] = {"series": [{"name":"Group A", "points": [[10,20],[30,40],...]}]}
    输出：SVG片段，包含网格、轴标签、数据点和可选趋势线。
    """
    data = config["data"]
    series_list = data["series"]

    W = config.get("width", 600)
    H = config.get("height", 400)
    ox = config.get("x", 80)
    oy = config.get("y", 130)

    margin_left = CHART_MARGIN_LEFT
    margin_bottom = CHART_MARGIN_BOTTOM
    margin_top = CHART_MARGIN_TOP
    margin_right = CHART_MARGIN_RIGHT
    chart_w = W - margin_left - margin_right
    chart_h = H - margin_top - margin_bottom
    cx = ox + margin_left
    cy = oy + margin_top

    # 计算数据范围
    all_x = [p[0] for s in series_list for p in s["points"]]
    all_y = [p[1] for s in series_list for p in s["points"]]
    x_min, x_max = min(all_x), max(all_x)
    y_min, y_max = min(all_y), max(all_y)

    # 扩展范围
    x_range = x_max - x_min if x_max > x_min else 1
    y_range = y_max - y_min if y_max > y_min else 1
    x_min -= x_range * 0.1
    x_max += x_range * 0.1
    y_min -= y_range * 0.1
    y_max += y_range * 0.1

    parts = []

    # Y轴网格
    n_ticks = 5
    for i in range(n_ticks + 1):
        tick_val = y_min + (y_max - y_min) * i / n_ticks
        tick_y = cy + chart_h - (chart_h * i / n_ticks)
        parts.append(
            f'<line x1="{cx}" y1="{tick_y}" x2="{cx + chart_w}" y2="{tick_y}" '
            f'stroke="{COLORS["border"]}" stroke-width="0.5" stroke-dasharray="4,4"/>'
        )
        parts.append(
            f'<text x="{cx - 8}" y="{tick_y + 4}" text-anchor="end" '
            f'font-family="{FONT_MONO}" font-size="10" fill="{COLORS["light"]}">'
            f'{_format_number(tick_val)}</text>'
        )

    # X轴网格
    for i in range(n_ticks + 1):
        tick_val = x_min + (x_max - x_min) * i / n_ticks
        tick_x = cx + (chart_w * i / n_ticks)
        parts.append(
            f'<line x1="{tick_x}" y1="{cy}" x2="{tick_x}" y2="{cy + chart_h}" '
            f'stroke="{COLORS["border"]}" stroke-width="0.5" stroke-dasharray="4,4"/>'
        )
        parts.append(
            f'<text x="{tick_x:.1f}" y="{cy + chart_h + 20}" text-anchor="middle" '
            f'font-family="{FONT_MONO}" font-size="10" fill="{COLORS["light"]}">'
            f'{_format_number(tick_val)}</text>'
        )

    # 数据点
    for si, series in enumerate(series_list):
        color = SERIES_COLORS[si % len(SERIES_COLORS)]
        points = series["points"]

        for point in points:
            px = cx + (point[0] - x_min) / (x_max - x_min) * chart_w
            py = cy + chart_h - (point[1] - y_min) / (y_max - y_min) * chart_h
            parts.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" '
                f'fill="{color}" fill-opacity="0.7" stroke="{color}" stroke-width="1"/>'
            )

        # 趋势线（可选）
        if config.get("trend_line") and len(points) > 1:
            # 简单线性回归
            n_pts = len(points)
            sum_x = sum(p[0] for p in points)
            sum_y = sum(p[1] for p in points)
            sum_xy = sum(p[0] * p[1] for p in points)
            sum_x2 = sum(p[0] ** 2 for p in points)

            denom = n_pts * sum_x2 - sum_x ** 2
            if denom != 0:
                slope = (n_pts * sum_xy - sum_x * sum_y) / denom
                intercept = (sum_y - slope * sum_x) / n_pts

                # 绘制趋势线
                x1, x2 = x_min, x_max
                y1 = slope * x1 + intercept
                y2 = slope * x2 + intercept

                px1 = cx + (x1 - x_min) / (x_max - x_min) * chart_w
                py1 = cy + chart_h - (y1 - y_min) / (y_max - y_min) * chart_h
                px2 = cx + (x2 - x_min) / (x_max - x_min) * chart_w
                py2 = cy + chart_h - (y2 - y_min) / (y_max - y_min) * chart_h

                parts.append(
                    f'<line x1="{px1:.1f}" y1="{py1:.1f}" x2="{px2:.1f}" y2="{py2:.1f}" '
                    f'stroke="{color}" stroke-width="2" stroke-dasharray="6,3"/>'
                )

    # 轴线
    parts.append(
        f'<line x1="{cx}" y1="{cy + chart_h}" x2="{cx + chart_w}" y2="{cy + chart_h}" '
        f'stroke="{COLORS["border"]}" stroke-width="0.5"/>'
    )
    parts.append(
        f'<line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy + chart_h}" '
        f'stroke="{COLORS["border"]}" stroke-width="0.5"/>'
    )

    # 图例（多系列时）
    if len(series_list) > 1:
        for si, series in enumerate(series_list):
            legend_x = cx + chart_w - 100
            legend_y = cy + si * 20 + 10
            color = SERIES_COLORS[si % len(SERIES_COLORS)]
            parts.append(
                f'<circle cx="{legend_x}" cy="{legend_y}" r="5" fill="{color}"/>'
            )
            parts.append(
                f'<text x="{legend_x + 12}" y="{legend_y + 4}" '
                f'font-family="{FONT_BODY}" font-size="10" fill="{COLORS["body"]}">'
                f'{_escape(series["name"])}</text>'
            )

    return "\n".join(parts)


def _render_gauge(config: dict) -> str:
    """仪表盘 (Gauge/Meter Chart)

    半圆弧（180°）配合指针或填充弧，显示当前值。
    输入格式：config = {"value": 73, "min": 0, "max": 100, "target": 80, "label": "Completion"}
    输出：SVG片段，包含半圆弧、刻度、指针、当前值和可选目标标记。
    """
    import math

    value = config.get("value", 0)
    min_val = config.get("min", 0)
    max_val = config.get("max", 100)
    target = config.get("target")
    label = config.get("label", "")

    W = config.get("width", 600)
    H = config.get("height", 400)
    ox = config.get("x", 80)
    oy = config.get("y", 130)

    # 圆心和半径
    center_x = ox + W / 2
    center_y = oy + H * 0.6
    radius = min(W, H) * 0.35

    # 角度范围（从180°到0°，即从左到右）
    start_angle = math.pi  # 180°
    end_angle = 0  # 0°

    # 当前值对应的角度
    value_ratio = (value - min_val) / (max_val - min_val) if max_val > min_val else 0
    value_angle = start_angle - value_ratio * (start_angle - end_angle)

    parts = []

    # 背景弧（灰色）
    arc_path = f"M {center_x - radius:.1f},{center_y:.1f} "
    arc_path += f"A {radius:.1f},{radius:.1f} 0 0,1 {center_x + radius:.1f},{center_y:.1f}"
    parts.append(
        f'<path d="{arc_path}" fill="none" stroke="{COLORS["surface"]}" stroke-width="20"/>'
    )

    # 填充弧（主色）
    if value_ratio > 0:
        x1 = center_x - radius
        y1 = center_y
        x2 = center_x + radius * math.cos(value_angle)
        y2 = center_y - radius * math.sin(value_angle)
        large_arc = 1 if value_ratio > 0.5 else 0
        fill_path = f"M {x1:.1f},{y1:.1f} A {radius:.1f},{radius:.1f} 0 {large_arc},1 {x2:.1f},{y2:.1f}"
        parts.append(
            f'<path d="{fill_path}" fill="none" stroke="{COLORS["primary"]}" stroke-width="20"/>'
        )

    # 刻度和标签
    for i in range(5):
        ratio = i / 4
        angle = start_angle - ratio * (start_angle - end_angle)
        tick_r1 = radius - 25
        tick_r2 = radius - 15
        label_r = radius - 35

        x1 = center_x + tick_r1 * math.cos(angle)
        y1 = center_y - tick_r1 * math.sin(angle)
        x2 = center_x + tick_r2 * math.cos(angle)
        y2 = center_y - tick_r2 * math.sin(angle)
        lx = center_x + label_r * math.cos(angle)
        ly = center_y - label_r * math.sin(angle)

        parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{COLORS["light"]}" stroke-width="2"/>'
        )

        tick_val = min_val + (max_val - min_val) * ratio
        parts.append(
            f'<text x="{lx:.1f}" y="{ly + 4:.1f}" text-anchor="middle" '
            f'font-family="{FONT_MONO}" font-size="10" fill="{COLORS["medium"]}">'
            f'{_format_number(tick_val)}</text>'
        )

    # 指针
    needle_length = radius - 30
    needle_x = center_x + needle_length * math.cos(value_angle)
    needle_y = center_y - needle_length * math.sin(value_angle)
    parts.append(
        f'<line x1="{center_x:.1f}" y1="{center_y:.1f}" '
        f'x2="{needle_x:.1f}" y2="{needle_y:.1f}" '
        f'stroke="{COLORS["near_black"]}" stroke-width="3" stroke-linecap="round"/>'
    )
    parts.append(
        f'<circle cx="{center_x:.1f}" cy="{center_y:.1f}" r="8" fill="{COLORS["near_black"]}"/>'
    )

    # 当前值显示
    parts.append(
        f'<text x="{center_x:.1f}" y="{center_y + 40:.1f}" text-anchor="middle" '
        f'font-family="{FONT_MONO}" font-size="32" font-weight="bold" '
        f'fill="{COLORS["near_black"]}">{_format_number(value)}</text>'
    )

    # 标签
    if label:
        parts.append(
            f'<text x="{center_x:.1f}" y="{center_y + 60:.1f}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="14" fill="{COLORS["medium"]}">'
            f'{_escape(label)}</text>'
        )

    # 目标标记（可选）
    if target is not None:
        target_ratio = (target - min_val) / (max_val - min_val) if max_val > min_val else 0
        target_angle = start_angle - target_ratio * (start_angle - end_angle)
        target_r1 = radius - 10
        target_r2 = radius + 10
        tx1 = center_x + target_r1 * math.cos(target_angle)
        ty1 = center_y - target_r1 * math.sin(target_angle)
        tx2 = center_x + target_r2 * math.cos(target_angle)
        ty2 = center_y - target_r2 * math.sin(target_angle)
        parts.append(
            f'<line x1="{tx1:.1f}" y1="{ty1:.1f}" x2="{tx2:.1f}" y2="{ty2:.1f}" '
            f'stroke="{COLORS["danger"]}" stroke-width="3"/>'
        )
        parts.append(
            f'<text x="{tx2:.1f}" y="{ty2 - 8:.1f}" text-anchor="middle" '
            f'font-family="{FONT_MONO}" font-size="10" fill="{COLORS["danger"]}">'
            f'目标: {_format_number(target)}</text>'
        )

    return "\n".join(parts)


def _render_waffle(config: dict) -> str:
    """瓦片图 (Waffle Chart)

    10×10 网格（100个方格），填充方格数表示百分比。
    输入格式：config["categories"] = [{"label":"Completed","value":65},{"label":"In Progress","value":20},{"label":"Not Started","value":15}]
    输出：SVG片段，包含10×10网格、填充色块和图例。
    """
    categories = config.get("categories", [])
    if not categories:
        return ""

    W = config.get("width", 600)
    H = config.get("height", 400)
    ox = config.get("x", 80)
    oy = config.get("y", 130)

    # 网格参数
    grid_size = 10
    cell_size = min((W - 160) / grid_size, (H - 80) / grid_size)
    grid_w = cell_size * grid_size
    grid_h = cell_size * grid_size
    grid_x = ox + (W - grid_w) / 2
    grid_y = oy + 20

    parts = []

    # 计算每个类别的方格数
    total_squares = grid_size * grid_size
    filled_counts = []
    for cat in categories:
        count = int(cat["value"] * total_squares / 100)
        filled_counts.append(count)

    # 绘制网格
    square_index = 0
    for row in range(grid_size):
        for col in range(grid_size):
            cell_x = grid_x + col * cell_size
            cell_y = grid_y + row * cell_size

            # 确定当前方格属于哪个类别
            color = COLORS["surface"]  # 默认背景色
            cumulative = 0
            for i, count in enumerate(filled_counts):
                cumulative += count
                if square_index < cumulative:
                    color = SERIES_COLORS[i % len(SERIES_COLORS)]
                    break

            parts.append(
                f'<rect x="{cell_x:.1f}" y="{cell_y:.1f}" '
                f'width="{cell_size - 2:.1f}" height="{cell_size - 2:.1f}" '
                f'rx="{BORDER_RADIUS}" fill="{color}"/>'
            )
            square_index += 1

    # 图例（下方或右侧）
    legend_y = grid_y + grid_h + 30
    for i, cat in enumerate(categories):
        legend_x = ox + i * 150
        color = SERIES_COLORS[i % len(SERIES_COLORS)]
        parts.append(
            f'<rect x="{legend_x}" y="{legend_y}" width="12" height="12" rx="1" fill="{color}"/>'
        )
        parts.append(
            f'<text x="{legend_x + 18}" y="{legend_y + 10}" '
            f'font-family="{FONT_BODY}" font-size="11" fill="{COLORS["body"]}">'
            f'{_escape(cat["label"])}: {cat["value"]}%</text>'
        )

    return "\n".join(parts)


def _render_gantt(config: dict) -> str:
    """甘特图 (Gantt Chart)

    水平条形显示项目时间线，任务标签在左侧，日期/阶段在顶部。
    输入格式：config["tasks"] = [{"name":"Research","start":0,"duration":3,"status":"completed"},...]
              config["phases"] = ["Week 1","Week 2",...]
              config["milestones"] = [{"name":"M1","time":5},...]
    输出：SVG片段，包含任务条、里程碑菱形和状态颜色编码。
    """
    tasks = config.get("tasks", [])
    phases = config.get("phases", [])
    milestones = config.get("milestones", [])

    if not tasks:
        return ""

    W = config.get("width", 600)
    H = config.get("height", 400)
    ox = config.get("x", 80)
    oy = config.get("y", 130)

    margin_left = CHART_MARGIN_LEFT * 2    # 120 base, task labels
    margin_top = int(CHART_MARGIN_TOP * 1.33)  # 40 base
    margin_right = CHART_MARGIN_RIGHT
    margin_bottom = CHART_MARGIN_BOTTOM // 2  # 20 base
    chart_w = W - margin_left - margin_right
    chart_h = H - margin_top - margin_bottom
    cx = ox + margin_left
    cy = oy + margin_top

    n_tasks = len(tasks)
    task_height = min(30, (chart_h - (n_tasks - 1) * 8) / n_tasks)
    task_gap = 8

    # 计算时间范围
    max_time = max(t["start"] + t["duration"] for t in tasks)
    if phases:
        max_time = max(max_time, len(phases))

    # 状态颜色
    status_colors = {
        "completed": COLORS["success"],
        "in_progress": COLORS["warning"],
        "planned": COLORS["primary_lt"],
    }

    parts = []

    # 阶段标签（顶部）
    if phases:
        phase_width = chart_w / len(phases)
        for i, phase in enumerate(phases):
            phase_x = cx + i * phase_width + phase_width / 2
            parts.append(
                f'<text x="{phase_x:.1f}" y="{cy - 10}" text-anchor="middle" '
                f'font-family="{FONT_BODY}" font-size="11" fill="{COLORS["medium"]}">'
                f'{_escape(phase)}</text>'
            )

            # 垂直网格线
            grid_x = cx + i * phase_width
            parts.append(
                f'<line x1="{grid_x:.1f}" y1="{cy}" x2="{grid_x:.1f}" y2="{cy + chart_h}" '
                f'stroke="{COLORS["border"]}" stroke-width="0.5" stroke-dasharray="4,4"/>'
            )

    # 任务条
    for i, task in enumerate(tasks):
        task_y = cy + i * (task_height + task_gap)
        task_name = task["name"]
        start = task["start"]
        duration = task["duration"]
        status = task.get("status", "planned")

        # 任务条位置
        bar_x = cx + (start / max_time) * chart_w
        bar_w = (duration / max_time) * chart_w

        color = status_colors.get(status, COLORS["primary"])

        # 背景条（浅色）
        parts.append(
            f'<rect x="{cx}" y="{task_y}" width="{chart_w}" height="{task_height}" '
            f'rx="{BORDER_RADIUS}" fill="{COLORS["surface"]}"/>'
        )

        # 任务条
        parts.append(
            f'<rect x="{bar_x:.1f}" y="{task_y}" width="{bar_w:.1f}" height="{task_height}" '
            f'rx="{BORDER_RADIUS}" fill="{color}"/>'
        )

        # 任务名称（左侧）
        parts.append(
            f'<text x="{cx - 8}" y="{task_y + task_height / 2 + 4:.1f}" text-anchor="end" '
            f'font-family="{FONT_BODY}" font-size="11" fill="{COLORS["body"]}">'
            f'{_escape(task_name)}</text>'
        )

    # 里程碑（菱形）
    for milestone in milestones:
        time = milestone["time"]
        name = milestone["name"]
        mx = cx + (time / max_time) * chart_w
        my = cy + chart_h + 10

        # 菱形
        diamond_size = 6
        parts.append(
            f'<polygon points="{mx:.1f},{my - diamond_size:.1f} '
            f'{mx + diamond_size:.1f},{my:.1f} '
            f'{mx:.1f},{my + diamond_size:.1f} '
            f'{mx - diamond_size:.1f},{my:.1f}" '
            f'fill="{COLORS["accent"]}"/>'
        )
        parts.append(
            f'<text x="{mx:.1f}" y="{my + diamond_size + 15:.1f}" text-anchor="middle" '
            f'font-family="{FONT_BODY}" font-size="10" fill="{COLORS["body"]}">'
            f'{_escape(name)}</text>'
        )

    return "\n".join(parts)


# ── 快速测试 ──

if __name__ == "__main__":
    test_config = {
        "type": "bar",
        "width": 600,
        "height": 350,
        "x": 80,
        "y": 130,
        "title": "市场规模趋势",
        "unit": "亿元",
        "source": "行业研究报告 2025",
        "data": {
            "categories": ["2021", "2022", "2023", "2024", "2025"],
            "series": [
                {"name": "中国市场", "values": [120, 180, 250, 310, 420]},
                {"name": "全球市场", "values": [380, 420, 510, 580, 690]},
            ],
        },
    }

    svg = render_chart(test_config)
    print(svg)
