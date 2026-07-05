"""
accessibility_check.py — WCAG accessibility audit for DeckStudio SVG output.

Checks:
  1. Text-background contrast ratios (WCAG AA / AAA thresholds)
  2. Minimum font size for projected viewing
  3. Color blindness simulation (protanopia / deuteranopia / tritanopia)

Usage:
    python accessibility_check.py slide_01.svg
    python accessibility_check.py --all slides/
    python accessibility_check.py --level AA slides/   (default: AA)

Output: JSON report to stdout (or --output report.json)

Requires only Python stdlib (xml.etree, json, re, os, sys, math).
"""

import argparse
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET


# ── WCAG thresholds ──

WCAG_AA_NORMAL = 4.5    # Normal text (< 18pt or < 14pt bold)
WCAG_AA_LARGE = 3.0     # Large text (>= 18pt or >= 14pt bold)
WCAG_AAA_NORMAL = 7.0
WCAG_AAA_LARGE = 4.5

# ── Minimum font sizes for projected viewing ──

MIN_FONT_BODY = 11       # px — body text should be >= 11px
MIN_FONT_TITLE = 14      # px — titles should be >= 14px
MIN_FONT_ANNOTATION = 9  # px — annotations / source labels

# ── Design system default colors (for resolving CSS variables) ──

DEFAULT_PALETTE = {
    "--c-primary":    "#708FA3",
    "--c-primary-dk": "#465E6F",
    "--c-primary-lt": "#B8CDD8",
    "--c-secondary":  "#5A8A9E",
    "--c-accent":     "#C08B5C",
    "--c-near-black": "#1A1F24",
    "--c-dark-gray":  "#333940",
    "--c-body":       "#3D444B",
    "--c-medium":     "#6B7280",
    "--c-light":      "#9CA3AF",
    "--c-border":     "#D1D5DB",
    "--c-surface":    "#F3F5F7",
    "--c-white":      "#FFFFFF",
    "--c-success":    "#5B8C6F",
    "--c-warning":    "#B89535",
    "--c-danger":     "#A85555",
}


# ---------------------------------------------------------------------------
# Color math (WCAG 2.1 relative luminance)
# ---------------------------------------------------------------------------

def hex_to_srgb(hex_color):
    """Convert '#RRGGBB' to (r, g, b) each in 0-1 (sRGB)."""
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4))


def srgb_to_linear(c):
    """Convert sRGB component to linear RGB."""
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_color):
    """Compute WCAG relative luminance (Y) for a hex color."""
    r, g, b = hex_to_srgb(hex_color)
    rl = srgb_to_linear(r)
    gl = srgb_to_linear(g)
    bl = srgb_to_linear(b)
    return 0.2126 * rl + 0.7152 * gl + 0.0722 * bl


def contrast_ratio(hex1, hex2):
    """Compute WCAG contrast ratio between two colors."""
    l1 = relative_luminance(hex1)
    l2 = relative_luminance(hex2)
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


# ---------------------------------------------------------------------------
# Color blindness simulation (simplified Machado et al. matrices)
# ---------------------------------------------------------------------------

def simulate_protanopia(r, g, b):
    """Simulate protanopia (red-blind) — ~1% of males."""
    return (
        0.567 * r + 0.433 * g + 0.000 * b,
        0.558 * r + 0.442 * g + 0.000 * b,
        0.000 * r + 0.242 * g + 0.758 * b,
    )


def simulate_deuteranopia(r, g, b):
    """Simulate deuteranopia (green-blind) — ~1% of males."""
    return (
        0.625 * r + 0.375 * g + 0.000 * b,
        0.700 * r + 0.300 * g + 0.000 * b,
        0.000 * r + 0.300 * g + 0.700 * b,
    )


def simulate_tritanopia(r, g, b):
    """Simulate tritanopia (blue-blind) — rare (~0.01%)."""
    return (
        0.950 * r + 0.050 * g + 0.000 * b,
        0.000 * r + 0.433 * g + 0.567 * b,
        0.000 * r + 0.475 * g + 0.525 * b,
    )


def color_blind_confusable(hex1, hex2, threshold=0.05):
    """Check if two colors are confusable under color blindness simulations.

    Returns list of CVD types where the simulated colors are too similar.
    """
    r1, g1, b1 = hex_to_srgb(hex1)
    r2, g2, b2 = hex_to_srgb(hex2)

    confusable = []
    for cvd_name, sim_fn in [
        ("protanopia", simulate_protanopia),
        ("deuteranopia", simulate_deuteranopia),
        ("tritanopia", simulate_tritanopia),
    ]:
        sr1, sg1, sb1 = sim_fn(r1, g1, b1)
        sr2, sg2, sb2 = sim_fn(r2, g2, b2)
        # Euclidean distance in simulated RGB space
        dist = math.sqrt(
            (sr1 - sr2) ** 2 + (sg1 - sg2) ** 2 + (sb1 - sb2) ** 2
        )
        if dist < threshold:
            confusable.append(cvd_name)
    return confusable


# ---------------------------------------------------------------------------
# SVG parsing helpers
# ---------------------------------------------------------------------------

CSS_VAR_RE = re.compile(r"var\((--c-[a-z-]+)\)")


def resolve_color(value):
    """Resolve a color value to hex, using default palette for CSS vars."""
    if value is None:
        return None
    value = value.strip()
    if value in ("none", "currentColor", "transparent", ""):
        return None
    m = CSS_VAR_RE.match(value)
    if m:
        return DEFAULT_PALETTE.get(m.group(1))
    if value.startswith("#"):
        h = value.lstrip("#")
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        if len(h) == 6:
            return "#" + h.upper()
    return None


def extract_text_elements(root):
    """Extract all text elements with their properties."""
    elements = []
    for elem in root.iter():
        tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
        if tag in ("text", "tspan"):
            fill_hex = resolve_color(elem.get("fill"))
            font_size = _parse_float(elem.get("font-size"))
            font_weight = elem.get("font-weight", "normal")
            text_content = (elem.text or "").strip()
            elements.append({
                "tag": tag,
                "fill": fill_hex,
                "font_size": font_size,
                "font_weight": font_weight,
                "text": text_content[:50],
            })
    return elements


def _parse_float(val):
    if val is None:
        return None
    try:
        return float(re.match(r"[-+]?\d*\.?\d+", val.strip()).group())
    except (AttributeError, ValueError):
        return None


def extract_background_colors(root):
    """Extract background rect fills (heuristic: large rects are backgrounds)."""
    bgs = []
    for elem in root.iter():
        tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
        if tag == "rect":
            w = _parse_float(elem.get("width"))
            h = _parse_float(elem.get("height"))
            fill = resolve_color(elem.get("fill"))
            if fill and w and h and w > 200 and h > 100:
                bgs.append(fill)
    # Always assume white as a potential background
    if "#FFFFFF" not in bgs:
        bgs.append("#FFFFFF")
    return bgs


# ---------------------------------------------------------------------------
# Main checks
# ---------------------------------------------------------------------------

def check_contrast(root, level="AA"):
    """Check text-background contrast ratios."""
    issues = []
    text_elems = extract_text_elements(root)
    backgrounds = extract_background_colors(root)

    threshold_normal = WCAG_AA_NORMAL if level == "AA" else WCAG_AAA_NORMAL
    threshold_large = WCAG_AA_LARGE if level == "AA" else WCAG_AAA_LARGE

    for te in text_elems:
        if te["fill"] is None:
            continue
        font_size = te["font_size"] or 14  # default assumption
        is_bold = te["font_weight"] in ("bold", "700", "800", "900")
        is_large = font_size >= 24 or (font_size >= 18.66 and is_bold)
        threshold = threshold_large if is_large else threshold_normal

        for bg in backgrounds:
            ratio = contrast_ratio(te["fill"], bg)
            if ratio < threshold:
                issues.append({
                    "type": "contrast",
                    "severity": "error" if ratio < threshold_normal else "warning",
                    "text": te["text"][:30],
                    "fg": te["fill"],
                    "bg": bg,
                    "ratio": round(ratio, 2),
                    "required": threshold,
                    "font_size": font_size,
                    "message": (
                        f"Contrast {ratio:.1f}:1 ({te['fill']} on {bg}) "
                        f"< {threshold}:1 required for {level} "
                        f"({'large' if is_large else 'normal'} text)"
                    ),
                })
                break  # Only report once per text element (worst case)
    return issues


def check_font_sizes(root):
    """Check minimum font sizes for projected viewing."""
    issues = []
    text_elems = extract_text_elements(root)

    for te in text_elems:
        if te["font_size"] is None:
            continue
        size = te["font_size"]
        if size < MIN_FONT_ANNOTATION:
            issues.append({
                "type": "font_size",
                "severity": "warning",
                "text": te["text"][:30],
                "font_size": size,
                "minimum": MIN_FONT_ANNOTATION,
                "message": f"Font size {size}px < {MIN_FONT_ANNOTATION}px minimum for annotations",
            })
        elif size < MIN_FONT_BODY and not te["text"].startswith("来源") and not te["text"].startswith("Source"):
            issues.append({
                "type": "font_size",
                "severity": "warning",
                "text": te["text"][:30],
                "font_size": size,
                "minimum": MIN_FONT_BODY,
                "message": f"Font size {size}px < {MIN_FONT_BODY}px minimum for body text",
            })
    return issues


def check_color_blind_friendly(root):
    """Check if the chart series colors are distinguishable under CVD."""
    issues = []
    # Use the design system series colors
    series_hex = ["#708FA3", "#5A8A9E", "#C08B5C", "#B8CDD8", "#5B8C6F", "#B89535"]

    for i in range(len(series_hex)):
        for j in range(i + 1, len(series_hex)):
            confusable = color_blind_confusable(series_hex[i], series_hex[j])
            if confusable:
                issues.append({
                    "type": "color_blind",
                    "severity": "warning",
                    "color_1": series_hex[i],
                    "color_2": series_hex[j],
                    "cvd_types": confusable,
                    "message": (
                        f"Chart series colors {series_hex[i]} and {series_hex[j]} "
                        f"may be confusable under {', '.join(confusable)}"
                    ),
                })

    # Also check text colors against backgrounds
    text_elems = extract_text_elements(root)
    backgrounds = extract_background_colors(root)
    for te in text_elems:
        if te["fill"] is None:
            continue
        for bg in backgrounds:
            confusable = color_blind_confusable(te["fill"], bg)
            if confusable:
                issues.append({
                    "type": "color_blind_text",
                    "severity": "warning",
                    "text": te["text"][:20],
                    "fg": te["fill"],
                    "bg": bg,
                    "cvd_types": confusable,
                    "message": (
                        f"Text '{te['text'][:20]}' ({te['fill']}) may blend with "
                        f"background ({bg}) under {', '.join(confusable)}"
                    ),
                })
                break
    return issues


# ---------------------------------------------------------------------------
# Main audit pipeline
# ---------------------------------------------------------------------------

def audit_svg(svg_path, level="AA"):
    """Run all accessibility checks on a single SVG file."""
    with open(svg_path, "r", encoding="utf-8") as f:
        svg_text = f.read()

    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as e:
        return {
            "file": svg_path,
            "status": "parse_error",
            "error": str(e),
            "issues": [],
        }

    issues = []
    issues.extend(check_contrast(root, level))
    issues.extend(check_font_sizes(root))
    issues.extend(check_color_blind_friendly(root))

    error_count = sum(1 for i in issues if i["severity"] == "error")
    warning_count = sum(1 for i in issues if i["severity"] == "warning")

    return {
        "file": os.path.basename(svg_path),
        "status": "pass" if error_count == 0 else "fail",
        "errors": error_count,
        "warnings": warning_count,
        "issues": issues,
    }


def audit_directory(dir_path, level="AA"):
    """Audit all SVG files in a directory."""
    results = []
    svg_files = sorted(f for f in os.listdir(dir_path) if f.endswith(".svg"))
    for svg_file in svg_files:
        result = audit_svg(os.path.join(dir_path, svg_file), level)
        results.append(result)

    return {
        "directory": dir_path,
        "level": level,
        "files_checked": len(results),
        "files_passed": sum(1 for r in results if r["status"] == "pass"),
        "files_failed": sum(1 for r in results if r["status"] == "fail"),
        "total_errors": sum(r["errors"] for r in results),
        "total_warnings": sum(r["warnings"] for r in results),
        "results": results,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="WCAG accessibility audit for DeckStudio SVG output"
    )
    parser.add_argument("input", help="SVG file or directory to audit")
    parser.add_argument("--all", action="store_true",
                        help="Audit all SVG files in directory")
    parser.add_argument("--level", default="AA", choices=["AA", "AAA"],
                        help="WCAG conformance level (default: AA)")
    parser.add_argument("--output", "-o", default=None,
                        help="Output JSON report path (default: stdout)")
    args = parser.parse_args()

    if args.all or os.path.isdir(args.input):
        report = audit_directory(args.input, args.level)
    else:
        report = audit_svg(args.input, args.level)

    output = json.dumps(report, indent=2, ensure_ascii=False)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"Report written to {args.output}")
    else:
        print(output)

    if isinstance(report, dict) and report.get("status") == "fail":
        sys.exit(1)
    if isinstance(report, dict) and report.get("files_failed", 0) > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
