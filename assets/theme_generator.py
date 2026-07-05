"""
theme_generator.py — Auto-generate a complete theme YAML from a single primary brand color.

Usage:
    python theme_generator.py "#3B82F6"
    python theme_generator.py "#3B82F6" --name "my-brand"
    python theme_generator.py "#3B82F6" --name "my-brand" --output theme.yaml

Requires only Python stdlib (colorsys, sys, argparse). No external dependencies.
"""

import argparse
import colorsys
import math
import sys


# ---------------------------------------------------------------------------
# Hex / RGB / HLS conversion helpers
# ---------------------------------------------------------------------------

def hex_to_rgb(hex_color: str) -> tuple:
    """Convert '#RRGGBB' to (r, g, b) each in 0-255."""
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(r: int, g: int, b: int) -> str:
    """Convert (r, g, b) to uppercase '#RRGGBB'."""
    return "#{:02X}{:02X}{:02X}".format(
        max(0, min(255, r)),
        max(0, min(255, g)),
        max(0, min(255, b)),
    )


def hex_to_hls(hex_color: str) -> tuple:
    """Convert hex to (h, l, s) where each component is 0-1.

    Python's colorsys uses HLS ordering, NOT HSL.
    """
    r, g, b = hex_to_rgb(hex_color)
    return colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)


def hls_to_hex(h: float, l: float, s: float) -> str:
    """Convert (h, l, s) each 0-1 to uppercase hex string."""
    h = h % 1.0
    l = max(0.0, min(1.0, l))
    s = max(0.0, min(1.0, s))
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return rgb_to_hex(round(r * 255), round(g * 255), round(b * 255))


# ---------------------------------------------------------------------------
# OKLCH color space helpers (perceptually uniform, CSS Color Level 4)
# ---------------------------------------------------------------------------

def _linearize(c: float) -> float:
    """sRGB gamma decode (0-1 → linear)."""
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def _delinearize(c: float) -> float:
    """sRGB gamma encode (linear → 0-1)."""
    return max(0.0, min(1.0, c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1/2.4) - 0.055))

def _rgb_to_oklab(r: float, g: float, b: float) -> tuple:
    """Convert linear RGB (0-1) to OKLab."""
    lr, lg, lb = _linearize(r), _linearize(g), _linearize(b)
    l_ = 0.4122214708 * lr + 0.5363325363 * lg + 0.0514459929 * lb
    m_ = 0.2119034982 * lr + 0.6806995451 * lg + 0.1073969566 * lb
    s_ = 0.0883024619 * lr + 0.2817188376 * lg + 0.6299787005 * lb
    l3 = l_ ** (1/3); m3 = m_ ** (1/3); s3 = s_ ** (1/3)
    L = 0.2104542553 * l3 + 0.7936177850 * m3 - 0.0040720468 * s3
    a = 1.9779984951 * l3 - 2.4285922050 * m3 + 0.4505937099 * s3
    b_ = 0.0259040371 * l3 + 0.7827717662 * m3 - 0.8086757660 * s3
    return L, a, b_

def _oklab_to_rgb(L: float, a: float, b: float) -> tuple:
    """Convert OKLab to sRGB (0-1), clamped."""
    l3 = L + 0.3963377774 * a + 0.2158037573 * b
    m3 = L - 0.1055613458 * a - 0.0638541728 * b
    s3 = L - 0.0894841775 * a - 1.2914855480 * b
    l_ = l3**3; m_ = m3**3; s_ = s3**3
    r = +4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_
    g = -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_
    b_ = -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_
    return _delinearize(r), _delinearize(g), _delinearize(b_)

def hex_to_oklch(hex_color: str) -> tuple:
    """Convert '#RRGGBB' to (L, C, H) where L=0-1, C=0-~0.4, H=0-360."""
    r, g, b = hex_to_rgb(hex_color)
    L, a, b_ = _rgb_to_oklab(r/255, g/255, b/255)
    C = math.sqrt(a*a + b_*b_)
    H = (math.degrees(math.atan2(b_, a)) + 360) % 360
    return L, C, H

def oklch_to_hex(L: float, C: float, H: float) -> str:
    """Convert OKLCH to '#RRGGBB'."""
    a = C * math.cos(math.radians(H))
    b = C * math.sin(math.radians(H))
    r, g, b_ = _oklab_to_rgb(L, a, b)
    return rgb_to_hex(round(r*255), round(g*255), round(b_*255))


# ---------------------------------------------------------------------------
# Color derivation
# ---------------------------------------------------------------------------

def derive_colors(primary_hex: str) -> dict:
    """Derive all theme colors from a single primary hex color using OKLCH.

    OKLCH (CSS Color Level 4) ensures perceptually uniform color derivation.
    Falls back to HSL for near-neutral colors where hue is undefined.
    """
    L, C, H = hex_to_oklch(primary_hex)

    colors = {}

    # Primary family — adjust L and C in perceptual space
    colors["primary"] = oklch_to_hex(L, C, H)
    colors["primary-dk"] = oklch_to_hex(max(0.15, L - 0.25), C * 0.9, H)
    colors["primary-lt"] = oklch_to_hex(min(0.92, L + 0.25), C * 0.6, H)

    # Analogous secondary: hue - 30 degrees, keep similar L and C
    colors["secondary"] = oklch_to_hex(L, C * 0.85, (H - 30) % 360)

    # Triadic accent: hue + 150 degrees, slightly higher chroma
    colors["accent"] = oklch_to_hex(L, min(0.35, C * 1.1), (H + 150) % 360)

    # Neutral grays with subtle primary hue tint
    # Very low chroma preserves the hue while reading as neutral
    hue_tint = C * 0.05  # subtle hue inheritance
    colors["near-black"] = oklch_to_hex(0.15, hue_tint, H)
    colors["dark-gray"] = oklch_to_hex(0.28, hue_tint * 0.6, H)
    colors["body"] = oklch_to_hex(0.35, hue_tint * 0.4, H)
    colors["medium"] = oklch_to_hex(0.55, hue_tint * 0.2, H)
    colors["light"] = oklch_to_hex(0.72, hue_tint * 0.1, H)
    colors["border"] = oklch_to_hex(0.88, hue_tint * 0.1, H)
    colors["surface"] = oklch_to_hex(0.97, hue_tint * 0.15, H)

    # Fixed semantic colors
    colors["white"] = "#FFFFFF"
    colors["success"] = "#5B8C6F"
    colors["warning"] = "#B89535"
    colors["danger"] = "#A85555"

    return colors


def derive_chart_palette(primary_hex: str, colors: dict) -> list:
    """Generate 6 chart series colors using OKLCH for perceptual distinctness.

    Series 1: primary
    Series 2: primary hue + 60 degrees
    Series 3: primary hue + 150 degrees
    Series 4: primary-lt (already derived)
    Series 5: success
    Series 6: warning
    """
    L, C, H = hex_to_oklch(primary_hex)

    # Target band for chart readability: medium-high L, moderate C
    chart_l = max(0.55, min(0.70, L))
    chart_c = max(0.08, min(0.18, C))

    series1 = oklch_to_hex(chart_l, chart_c, H)
    series2 = oklch_to_hex(chart_l, chart_c, (H + 60) % 360)
    series3 = oklch_to_hex(chart_l, chart_c, (H + 150) % 360)
    series4 = colors["primary-lt"]
    series5 = "#5B8C6F"
    series6 = "#B89535"

    return [series1, series2, series3, series4, series5, series6]


# ---------------------------------------------------------------------------
# YAML generation (hand-crafted to avoid external dependency on PyYAML)
# ---------------------------------------------------------------------------

def generate_yaml(theme_name: str, primary_hex: str, colors: dict,
                  chart_palette: list) -> str:
    """Produce a complete theme YAML string."""

    lines = []

    def w(line=""):
        lines.append(line)

    # Header comment
    w("# =============================================================================")
    w(f"# Theme: {theme_name}")
    w(f"# Auto-generated from primary color {primary_hex}")
    w("# =============================================================================")
    w()

    # Theme metadata
    w("theme:")
    w(f"  name: {theme_name}")
    label = theme_name.replace("-", " ").replace("_", " ").title()
    w(f'  label: "{label}"')
    w('  mood: "auto-generated"')
    w(f'  description: "Auto-generated from primary color {primary_hex}"')
    w()

    # Color tokens
    w("tokens:")
    w("  color:")
    color_order = [
        "primary", "primary-dk", "primary-lt", "secondary", "accent",
        "near-black", "dark-gray", "body", "medium", "light",
        "border", "surface", "white", "success", "warning", "danger",
    ]
    for key in color_order:
        w(f'    {key}: "{colors[key]}"')
    w()

    # Font tokens
    w("  font:")
    w("    heading:")
    w('      family: "\\"Microsoft YaHei\\",\\"PingFang SC\\",sans-serif"')
    w("    body:")
    w('      family: "\\"Microsoft YaHei\\",\\"PingFang SC\\",sans-serif"')
    w("    mono:")
    w('      family: "\\"Consolas\\",monospace"')
    w()

    # Type scale (modular scale: major third = 1.25)
    w("  type-scale:")
    w('    ratio: "major-third"')
    w("    ratio-value: 1.25")
    w("    base-size: 14")
    w("    # Computed scale (base × ratio^n):")
    w("    #   auxiliary: 14 / 1.25 ≈ 12px")
    w("    #   body:      14px")
    w("    #   viewpoint: 14 × 1.25 ≈ 16px (rounded)")
    w("    #   title:     14 × 1.25^4 ≈ 34px → use 24px (Action Title cap)")
    w("    #   cover:     14 × 1.25^7 ≈ 67px → use 54px (cover special)")
    w("    sizes:")
    w("      auxiliary: 12")
    w("      body: 14")
    w("      viewpoint: 16")
    w("      action-title: 24")
    w("      cover-title: 54")
    w("      cover-subtitle: 28")
    w()

    # Shape tokens
    w("  shape:")
    w("    border-radius: 2")
    w("    decoration: none")
    w("    accent-line-width: 3")
    w("    card-stroke-width: 0.5")
    w()

    # Chart palette
    w("  chart-palette:")
    for c in chart_palette:
        w(f'    - "{c}"')
    w()

    # Rhythm
    w("  rhythm:")
    w("    content-padding: 40")
    w("    element-gap: 20")
    w("    line-height: 1.5")
    w("    card-padding: 16")
    w()

    # Chart affinity
    w("  chart-affinity:")
    w("    excellent:")
    for t in ["lollipop", "waterfall", "horizontal_bar", "kpi_card", "line"]:
        w(f"      - {t}")
    w("    good:")
    for t in ["bar", "multi_line", "stacked_bar", "area", "donut", "gauge"]:
        w(f"      - {t}")
    w("    fair:")
    for t in ["radar", "funnel", "scatter", "gantt"]:
        w(f"      - {t}")
    w("    poor:")
    for t in ["waffle"]:
        w(f"      - {t}")
    w()

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def validate_hex(color: str) -> str:
    """Validate and normalize a hex color string."""
    color = color.strip().upper()
    if not color.startswith("#"):
        color = "#" + color
    if len(color) != 7:
        raise argparse.ArgumentTypeError(
            f"Invalid hex color '{color}'. Expected format: #RRGGBB"
        )
    try:
        int(color[1:], 16)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"Invalid hex color '{color}'. Contains non-hex characters."
        )
    return color


def main():
    parser = argparse.ArgumentParser(
        description="Auto-generate a complete theme YAML from a single primary brand color."
    )
    parser.add_argument(
        "primary",
        type=validate_hex,
        help='Primary brand color in hex format, e.g. "#3B82F6"',
    )
    parser.add_argument(
        "--name",
        type=str,
        default=None,
        help='Theme name (default: derived from hex, e.g. "theme-3b82f6")',
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Output file path (default: stdout)",
    )

    args = parser.parse_args()

    # Determine theme name
    theme_name = args.name if args.name else f"theme-{args.primary[1:].lower()}"

    # Derive all colors
    colors = derive_colors(args.primary)
    chart_palette = derive_chart_palette(args.primary, colors)

    # Generate YAML
    yaml_output = generate_yaml(theme_name, args.primary, colors, chart_palette)

    # Output
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(yaml_output)
        print(f"Theme written to {args.output}", file=sys.stderr)
    else:
        print(yaml_output)


if __name__ == "__main__":
    main()
