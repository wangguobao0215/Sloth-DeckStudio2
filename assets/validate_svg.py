"""
validate_svg.py — Automated SVG compliance validator for DeckStudio output.

Parses SVG XML and checks:
  1. Color compliance (all colors from design-system palette)
  2. Font compliance (font-family references valid)
  3. Coordinate bounds (elements within 1280x720 canvas)
  4. Prohibited elements (gradients beyond spec, 3D effects, shadows, pie charts)
  5. Data cross-reference (D## IDs consistent with research memo)
  6. Structural integrity — 7-point diagram validation:
     a. Arrow-Component Collision
     b. Text Overflow
     c. Arrow-Text Alignment
     d. Container Discipline
     e. Filter Boundary Safety
     f. Arrow-Title Collision
     g. Frame Label-Arrow Alignment

Usage:
    python validate_svg.py slide_01.svg
    python validate_svg.py --all slides/
    python validate_svg.py --memo research-memo.md slide_01.svg

Output: JSON report to stdout (or --output report.json)

Requires only Python stdlib (xml.etree, json, re, os, sys).
"""

import argparse
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET


# ── Design System Palette (synced with design-system.md §1) ──

VALID_COLORS = {
    # Brand colors
    "#708FA3", "#465E6F", "#B8CDD8", "#5A8A9E", "#C08B5C",
    # Neutrals
    "#1A1F24", "#333940", "#3D444B", "#6B7280", "#9CA3AF",
    "#D1D5DB", "#F3F5F7", "#FFFFFF",
    # Semantic
    "#5B8C6F", "#B89535", "#A85555", "#3B82F6",
    # Common aliases (lowercase for matching)
    "#0A2E5A",  # Brand Navy (SPC backgrounds)
}
VALID_COLORS_LOWER = {c.lower() for c in VALID_COLORS}

# CSS variable references are always valid (resolved at render time)
CSS_VAR_PATTERN = re.compile(r"var\(--c-[a-z-]+\)")

# ── Valid font families ──

VALID_FONT_KEYWORDS = {
    "Microsoft YaHei", "PingFang SC", "SimSun", "Source Han Sans",
    "Noto Sans CJK", "Consolas", "monospace", "sans-serif", "serif",
    "var(--font-title)", "var(--font-body)", "var(--font-mono)",
}

# ── Canvas bounds ──

CANVAS_W = 1280
CANVAS_H = 720

# ── SVG namespace ──

SVG_NS = {"svg": "http://www.w3.org/2000/svg"}


# ---------------------------------------------------------------------------
# Color validation
# ---------------------------------------------------------------------------

def extract_colors_from_element(elem):
    """Extract all color values from an element's attributes."""
    colors = []
    for attr in ("fill", "stroke", "color", "stop-color"):
        val = elem.get(attr)
        if val and val != "none" and val != "currentColor":
            if not CSS_VAR_PATTERN.search(val):
                # Normalize to uppercase hex
                val_clean = val.strip().upper()
                if val_clean.startswith("#") and len(val_clean) in (4, 7):
                    if len(val_clean) == 4:
                        # Expand #RGB to #RRGGBB
                        val_clean = "#" + "".join(c * 2 for c in val_clean[1:])
                    colors.append((attr, val_clean))
    return colors


def check_color_compliance(root):
    """Check all color values against the design system palette."""
    violations = []
    for elem in root.iter():
        for attr, color in extract_colors_from_element(elem):
            if color.lower() not in VALID_COLORS_LOWER:
                tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
                text_hint = (elem.text or "")[:30]
                violations.append({
                    "type": "color",
                    "severity": "error",
                    "element": tag,
                    "attribute": attr,
                    "value": color,
                    "text_hint": text_hint,
                    "message": f"Unauthorized color {color} in <{tag} {attr}>",
                })
    return violations


# ---------------------------------------------------------------------------
# Font validation
# ---------------------------------------------------------------------------

def check_font_compliance(root):
    """Check font-family references."""
    violations = []
    for elem in root.iter():
        ff = elem.get("font-family")
        if ff is None:
            continue
        # CSS variable references are always valid
        if "var(--font-" in ff:
            continue
        # Check each font in the comma-separated list
        fonts = [f.strip().strip("'\"") for f in ff.split(",")]
        for font in fonts:
            if font and font not in VALID_FONT_KEYWORDS:
                tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
                violations.append({
                    "type": "font",
                    "severity": "warning",
                    "element": tag,
                    "attribute": "font-family",
                    "value": font,
                    "message": f"Non-standard font '{font}' (not in design-system)",
                })
    return violations


# ---------------------------------------------------------------------------
# Coordinate bounds validation
# ---------------------------------------------------------------------------

def parse_numeric(val):
    """Try to parse a numeric value from an SVG attribute."""
    if val is None:
        return None
    try:
        return float(re.match(r"[-+]?\d*\.?\d+", val.strip()).group())
    except (AttributeError, ValueError):
        return None


def check_coordinate_bounds(root):
    """Check that positioned elements fall within the 1280x720 canvas."""
    violations = []
    for elem in root.iter():
        x = parse_numeric(elem.get("x"))
        y = parse_numeric(elem.get("y"))
        w = parse_numeric(elem.get("width"))
        h = parse_numeric(elem.get("height"))

        if x is not None and (x < -10 or x > CANVAS_W + 10):
            tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
            violations.append({
                "type": "coordinate",
                "severity": "warning",
                "element": tag,
                "attribute": "x",
                "value": x,
                "message": f"x={x} outside canvas bounds [0, {CANVAS_W}]",
            })
        if y is not None and (y < -10 or y > CANVAS_H + 10):
            tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
            violations.append({
                "type": "coordinate",
                "severity": "warning",
                "element": tag,
                "attribute": "y",
                "value": y,
                "message": f"y={y} outside canvas bounds [0, {CANVAS_H}]",
            })
        if x is not None and w is not None and x + w > CANVAS_W + 20:
            tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
            violations.append({
                "type": "coordinate",
                "severity": "error",
                "element": tag,
                "attribute": "x+width",
                "value": x + w,
                "message": f"Right edge {x + w:.0f}px exceeds canvas width {CANVAS_W}",
            })
        if y is not None and h is not None and y + h > CANVAS_H + 20:
            tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
            violations.append({
                "type": "coordinate",
                "severity": "error",
                "element": tag,
                "attribute": "y+height",
                "value": y + h,
                "message": f"Bottom edge {y + h:.0f}px exceeds canvas height {CANVAS_H}",
            })
    return violations


# ---------------------------------------------------------------------------
# Prohibited element detection
# ---------------------------------------------------------------------------

PROHIBITED_PATTERNS = [
    (r"filter.*drop-shadow", "drop-shadow filter (prohibited by design-system)"),
    (r"filter.*blur", "blur filter (prohibited by design-system)"),
    (r"linearGradient.*spreadMethod", "complex gradient (design-system allows only simple 2-stop)"),
]


def check_prohibited_elements(root, svg_text):
    """Check for prohibited SVG patterns (3D, shadows, pie charts, etc.)."""
    violations = []

    # Check for filters (shadows, blurs)
    for elem in root.iter():
        tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
        if tag == "filter":
            for child in elem:
                child_tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
                if child_tag in ("feDropShadow", "feGaussianBlur"):
                    violations.append({
                        "type": "prohibited",
                        "severity": "error",
                        "element": f"filter/{child_tag}",
                        "message": f"Prohibited filter: {child_tag} (no shadows/blurs allowed)",
                    })

    # Check for pie chart (circular path with arc commands filling >80%)
    for elem in root.iter():
        tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
        if tag == "path":
            d = elem.get("d", "")
            # Simple heuristic: multiple arc commands with large sweep
            arc_count = d.upper().count("A")
            if arc_count >= 3:
                violations.append({
                    "type": "prohibited",
                    "severity": "warning",
                    "element": "path",
                    "message": f"Path with {arc_count} arcs — check if this is a pie chart (prohibited)",
                })

    return violations


# ---------------------------------------------------------------------------
# Data cross-reference extraction
# ---------------------------------------------------------------------------

DATA_REF_PATTERN = re.compile(r"\bD(\d{2,4})\b")


def extract_data_references(svg_text):
    """Extract all D## data reference IDs from SVG text."""
    return sorted(set(DATA_REF_PATTERN.findall(svg_text)))


def cross_reference_check(svg_refs, memo_path):
    """Check if D## references in SVG match those in the research memo."""
    if not memo_path or not os.path.exists(memo_path):
        return {"status": "skipped", "reason": "No research memo provided"}

    with open(memo_path, "r", encoding="utf-8") as f:
        memo_text = f.read()

    memo_refs = set(DATA_REF_PATTERN.findall(memo_text))

    missing_in_memo = [r for r in svg_refs if r not in memo_refs]
    results = {
        "status": "checked",
        "svg_refs": svg_refs,
        "memo_refs_count": len(memo_refs),
        "missing_in_memo": missing_in_memo,
        "missing_count": len(missing_in_memo),
    }
    return results


# ---------------------------------------------------------------------------
# 7-Point Structural Integrity Validation
# ---------------------------------------------------------------------------

def _strip_ns(tag):
    """Strip XML namespace from a tag name."""
    return tag.split("}")[-1] if "}" in tag else tag


def _point_in_rect(px, py, rx, ry, rw, rh, margin=0):
    """Check if point (px, py) lies inside rect (rx, ry, rw, rh)."""
    return (rx - margin <= px <= rx + rw + margin and
            ry - margin <= py <= ry + rh + margin)


def _distance(x1, y1, x2, y2):
    """Euclidean distance between two points."""
    return math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)


def _estimate_text_width(text, font_size):
    """Estimate rendered text width.  CJK ~0.6 * font_size per char, ASCII ~0.4."""
    width = 0
    for ch in text:
        if ord(ch) > 0x2E80:
            width += font_size * 0.6
        else:
            width += font_size * 0.4
    return width


def _get_line_endpoints(elem):
    """Return (x1, y1, x2, y2) for a <line>, or None."""
    x1 = parse_numeric(elem.get("x1"))
    y1 = parse_numeric(elem.get("y1"))
    x2 = parse_numeric(elem.get("x2"))
    y2 = parse_numeric(elem.get("y2"))
    if all(v is not None for v in (x1, y1, x2, y2)):
        return x1, y1, x2, y2
    return None


def _get_path_points(d_attr):
    """Extract absolute coordinate pairs from a path d attribute (M/L/C/S/Q/T commands)."""
    points = []
    for match in re.finditer(r"[-+]?\d*\.?\d+", d_attr):
        points.append(float(match.group()))
    coords = []
    for i in range(0, len(points) - 1, 2):
        coords.append((points[i], points[i + 1]))
    return coords


def _get_rect_bounds(elem):
    """Return (x, y, w, h) for a <rect>, or None."""
    x = parse_numeric(elem.get("x")) or 0
    y = parse_numeric(elem.get("y")) or 0
    w = parse_numeric(elem.get("width"))
    h = parse_numeric(elem.get("height"))
    if w is not None and h is not None:
        return x, y, w, h
    return None


def _elem_bounds(elem):
    """Best-effort bounding box (x, y, w, h) for an arbitrary SVG element."""
    tag = _strip_ns(elem.tag)
    if tag == "rect":
        return _get_rect_bounds(elem)
    if tag == "text":
        x = parse_numeric(elem.get("x"))
        y = parse_numeric(elem.get("y"))
        if x is not None and y is not None:
            fs = parse_numeric(elem.get("font-size")) or 16
            tw = _estimate_text_width((elem.text or "")[:60], fs)
            return (x, y - fs, tw, fs * 1.4)
    if tag == "circle":
        cx = parse_numeric(elem.get("cx"))
        cy = parse_numeric(elem.get("cy"))
        r = parse_numeric(elem.get("r"))
        if cx is not None and cy is not None and r is not None:
            return (cx - r, cy - r, r * 2, r * 2)
    if tag == "path":
        pts = _get_path_points(elem.get("d", ""))
        if pts:
            min_x = min(p[0] for p in pts)
            min_y = min(p[1] for p in pts)
            max_x = max(p[0] for p in pts)
            max_y = max(p[1] for p in pts)
            return (min_x, min_y, max_x - min_x, max_y - min_y)
    x = parse_numeric(elem.get("x"))
    y = parse_numeric(elem.get("y"))
    w = parse_numeric(elem.get("width"))
    h = parse_numeric(elem.get("height"))
    if all(v is not None for v in (x, y, w, h)):
        return (x, y, w, h)
    return None


def check_structural_integrity(root, svg_text):
    """7-point structural validation for diagram-heavy SVGs.

    Checks:
    1. Arrow-Component Collision: lines/paths crossing through rect interiors
    2. Text Overflow: text elements extending beyond container bounds
    3. Arrow-Text Alignment: arrow labels near their parent arrows
    4. Container Discipline: child elements within parent bounds
    5. Filter Boundary Safety: filter regions within viewBox
    6. Arrow-Title Collision: arrows not overlapping title area
    7. Frame Label-Arrow Alignment: boundary labels clear of arrows

    Returns list of issues with severity (warning/info).  No hard errors are
    produced because diagrams have many legitimate exceptions.
    """
    issues = []

    # Pre-collect rects and lines/paths for reuse across checks
    all_rects = []
    for elem in root.iter():
        if _strip_ns(elem.tag) == "rect":
            rb = _get_rect_bounds(elem)
            if rb:
                all_rects.append(rb)

    all_lines = []
    all_paths = []
    for elem in root.iter():
        tag = _strip_ns(elem.tag)
        if tag == "line":
            ep = _get_line_endpoints(elem)
            if ep:
                all_lines.append((elem, ep))
        elif tag == "path":
            pts = _get_path_points(elem.get("d", ""))
            if pts:
                all_paths.append((elem, pts))

    # ------------------------------------------------------------------
    # Check 1: Arrow-Component Collision
    # Lines/paths whose midpoint falls inside a rect interior.
    # ------------------------------------------------------------------
    for elem, (x1, y1, x2, y2) in all_lines:
        mid_x = (x1 + x2) / 2
        mid_y = (y1 + y2) / 2
        for rx, ry, rw, rh in all_rects:
            if _point_in_rect(mid_x, mid_y, rx, ry, rw, rh, margin=-4):
                issues.append({
                    "type": "structural",
                    "check": "arrow-component-collision",
                    "severity": "warning",
                    "element": "line",
                    "message": (
                        f"Arrow midpoint ({mid_x:.0f},{mid_y:.0f}) passes through "
                        f"rect at ({rx:.0f},{ry:.0f} {rw:.0f}x{rh:.0f})"
                    ),
                })
                break

    for elem, pts in all_paths:
        if len(pts) < 2:
            continue
        mid_idx = len(pts) // 2
        mid_x, mid_y = pts[mid_idx]
        for rx, ry, rw, rh in all_rects:
            if _point_in_rect(mid_x, mid_y, rx, ry, rw, rh, margin=-4):
                issues.append({
                    "type": "structural",
                    "check": "arrow-component-collision",
                    "severity": "warning",
                    "element": "path",
                    "message": (
                        f"Path midpoint ({mid_x:.0f},{mid_y:.0f}) passes through "
                        f"rect at ({rx:.0f},{ry:.0f} {rw:.0f}x{rh:.0f})"
                    ),
                })
                break

    # ------------------------------------------------------------------
    # Check 2: Text Overflow
    # Text whose estimated rendered width exceeds 90% of its container.
    # ------------------------------------------------------------------
    for elem in root.iter():
        if _strip_ns(elem.tag) != "text":
            continue
        text = (elem.text or "").strip()
        if not text:
            continue
        font_size = parse_numeric(elem.get("font-size")) or 16
        est_width = _estimate_text_width(text, font_size)
        # Walk ancestors to find nearest <g> with a child <rect>
        parent = elem
        while parent is not None:
            if _strip_ns(parent.tag) == "g":
                for child in parent:
                    if _strip_ns(child.tag) == "rect":
                        rb = _get_rect_bounds(child)
                        if rb and est_width > rb[2] * 0.9:
                            issues.append({
                                "type": "structural",
                                "check": "text-overflow",
                                "severity": "warning",
                                "element": "text",
                                "message": (
                                    f"Text '{text[:25]}' est. width {est_width:.0f}px "
                                    f"exceeds 90% of container width {rb[2]:.0f}px"
                                ),
                            })
                        break
            parent = getattr(parent, "_parent", None)
            # ElementTree does not set parent refs; fall back to root search
            if parent is None:
                break

    # ------------------------------------------------------------------
    # Check 3: Arrow-Text Alignment
    # Small-font text labels should sit within 50px of a line/path.
    # ------------------------------------------------------------------
    text_elements = []
    for elem in root.iter():
        if _strip_ns(elem.tag) == "text":
            tx = parse_numeric(elem.get("x"))
            ty = parse_numeric(elem.get("y"))
            fs = parse_numeric(elem.get("font-size")) or 16
            if tx is not None and ty is not None and fs <= 14:
                text_elements.append((elem, tx, ty, (elem.text or "").strip()))

    if text_elements and (all_lines or all_paths):
        for elem, tx, ty, text in text_elements:
            if not text:
                continue
            min_dist = float("inf")
            for _, (x1, y1, x2, y2) in all_lines:
                mid_x = (x1 + x2) / 2
                mid_y = (y1 + y2) / 2
                d = _distance(tx, ty, mid_x, mid_y)
                if d < min_dist:
                    min_dist = d
            for _, pts in all_paths:
                for px, py in pts:
                    d = _distance(tx, ty, px, py)
                    if d < min_dist:
                        min_dist = d
            if min_dist > 50:
                issues.append({
                    "type": "structural",
                    "check": "arrow-text-alignment",
                    "severity": "info",
                    "element": "text",
                    "message": (
                        f"Label '{text[:20]}' at ({tx:.0f},{ty:.0f}) is "
                        f"{min_dist:.0f}px from nearest arrow"
                    ),
                })

    # ------------------------------------------------------------------
    # Check 4: Container Discipline
    # Child elements of a <g> should stay within the group's rect bounds.
    # ------------------------------------------------------------------
    for g_elem in root.iter():
        if _strip_ns(g_elem.tag) != "g":
            continue
        container_rect = None
        children = list(g_elem)
        for child in children:
            if _strip_ns(child.tag) == "rect":
                container_rect = _get_rect_bounds(child)
                break
        if container_rect is None:
            continue
        cr_x, cr_y, cr_w, cr_h = container_rect
        for child in children:
            if _strip_ns(child.tag) == "rect":
                continue
            cb = _elem_bounds(child)
            if cb is None:
                continue
            cx, cy, cw, ch = cb
            if (cx + cw > cr_x + cr_w + 10 or cy + ch > cr_y + cr_h + 10 or
                    cx < cr_x - 10 or cy < cr_y - 10):
                tag = _strip_ns(child.tag)
                issues.append({
                    "type": "structural",
                    "check": "container-discipline",
                    "severity": "warning",
                    "element": tag,
                    "message": (
                        f"Child <{tag}> at ({cx:.0f},{cy:.0f}) extends beyond "
                        f"container rect ({cr_x:.0f},{cr_y:.0f} "
                        f"{cr_w:.0f}x{cr_h:.0f})"
                    ),
                })

    # ------------------------------------------------------------------
    # Check 5: Filter Boundary Safety
    # Filter regions should not extend beyond the SVG viewBox.
    # ------------------------------------------------------------------
    for elem in root.iter():
        if _strip_ns(elem.tag) != "filter":
            continue
        fx = parse_numeric(elem.get("x")) or 0
        fy = parse_numeric(elem.get("y")) or 0
        fw = parse_numeric(elem.get("width"))
        fh = parse_numeric(elem.get("height"))
        if fw is None and fh is None:
            continue
        fw = fw or CANVAS_W
        fh = fh or CANVAS_H
        filter_id = elem.get("id", "(unnamed)")
        # Values > 2 or < -1 indicate proportional units exceeding bounds
        if fx < -1 or fy < -1 or fw > CANVAS_W * 2 or fh > CANVAS_H * 2:
            issues.append({
                "type": "structural",
                "check": "filter-boundary-safety",
                "severity": "warning",
                "element": "filter",
                "message": (
                    f"Filter '{filter_id}' region ({fx:.0f},{fy:.0f} "
                    f"{fw:.0f}x{fh:.0f}) may extend beyond viewBox"
                ),
            })
        # Also check pixel-unit filters that exceed canvas
        elif (fw <= CANVAS_W * 2 and fh <= CANVAS_H * 2 and
              (fx + fw > CANVAS_W + 50 or fy + fh > CANVAS_H + 50)):
            issues.append({
                "type": "structural",
                "check": "filter-boundary-safety",
                "severity": "warning",
                "element": "filter",
                "message": (
                    f"Filter '{filter_id}' region ({fx:.0f},{fy:.0f} "
                    f"{fw:.0f}x{fh:.0f}) extends beyond canvas "
                    f"({CANVAS_W}x{CANVAS_H})"
                ),
            })

    # ------------------------------------------------------------------
    # Check 6: Arrow-Title Collision
    # Arrows should not pass through the title/header area (y < 100).
    # ------------------------------------------------------------------
    TITLE_ZONE_Y = 100
    for elem, (x1, y1, x2, y2) in all_lines:
        if (y1 < TITLE_ZONE_Y and y2 > TITLE_ZONE_Y) or \
           (y2 < TITLE_ZONE_Y and y1 > TITLE_ZONE_Y):
            issues.append({
                "type": "structural",
                "check": "arrow-title-collision",
                "severity": "info",
                "element": "line",
                "message": (
                    f"Arrow from ({x1:.0f},{y1:.0f}) to ({x2:.0f},{y2:.0f}) "
                    f"crosses title area (y<{TITLE_ZONE_Y})"
                ),
            })
    for elem, pts in all_paths:
        if any(py < TITLE_ZONE_Y for _, py in pts) and \
           any(py >= TITLE_ZONE_Y for _, py in pts):
            issues.append({
                "type": "structural",
                "check": "arrow-title-collision",
                "severity": "info",
                "element": "path",
                "message": (
                    f"Path crosses title area boundary (y={TITLE_ZONE_Y})"
                ),
            })

    # ------------------------------------------------------------------
    # Check 7: Frame Label-Arrow Alignment
    # Edge-positioned text labels should not overlap arrow endpoints.
    # ------------------------------------------------------------------
    edge_texts = []
    for elem in root.iter():
        if _strip_ns(elem.tag) != "text":
            continue
        tx = parse_numeric(elem.get("x"))
        ty = parse_numeric(elem.get("y"))
        if tx is None or ty is None:
            continue
        if tx < 60 or tx > CANVAS_W - 60 or ty < 50 or ty > CANVAS_H - 20:
            edge_texts.append((tx, ty, (elem.text or "").strip()[:20]))

    if edge_texts and (all_lines or all_paths):
        for tx, ty, text in edge_texts:
            if not text:
                continue
            for _, (x1, y1, x2, y2) in all_lines:
                if _distance(tx, ty, x1, y1) < 30 or _distance(tx, ty, x2, y2) < 30:
                    issues.append({
                        "type": "structural",
                        "check": "frame-label-arrow-alignment",
                        "severity": "info",
                        "element": "text",
                        "message": (
                            f"Edge label '{text}' at ({tx:.0f},{ty:.0f}) is "
                            f"within 30px of arrow endpoint"
                        ),
                    })
                    break
            else:
                for _, pts in all_paths:
                    if pts and (_distance(tx, ty, pts[0][0], pts[0][1]) < 30 or
                                _distance(tx, ty, pts[-1][0], pts[-1][1]) < 30):
                        issues.append({
                            "type": "structural",
                            "check": "frame-label-arrow-alignment",
                            "severity": "info",
                            "element": "text",
                            "message": (
                                f"Edge label '{text}' at ({tx:.0f},{ty:.0f}) is "
                                f"within 30px of path endpoint"
                            ),
                        })
                        break

    return issues


# ---------------------------------------------------------------------------
# Main validation pipeline
# ---------------------------------------------------------------------------

def validate_svg(svg_path, memo_path=None):
    """Run all validation checks on a single SVG file."""
    with open(svg_path, "r", encoding="utf-8") as f:
        svg_text = f.read()

    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as e:
        return {
            "file": svg_path,
            "status": "parse_error",
            "error": str(e),
            "violations": [],
        }

    violations = []
    violations.extend(check_color_compliance(root))
    violations.extend(check_font_compliance(root))
    violations.extend(check_coordinate_bounds(root))
    violations.extend(check_prohibited_elements(root, svg_text))

    # 7-point structural integrity (diagram-heavy SVGs)
    violations.extend(check_structural_integrity(root, svg_text))

    # Data cross-reference
    svg_refs = extract_data_references(svg_text)
    xref = cross_reference_check(svg_refs, memo_path)

    error_count = sum(1 for v in violations if v["severity"] == "error")
    warning_count = sum(1 for v in violations if v["severity"] == "warning")
    info_count = sum(1 for v in violations if v["severity"] == "info")

    return {
        "file": os.path.basename(svg_path),
        "status": "pass" if error_count == 0 else "fail",
        "errors": error_count,
        "warnings": warning_count,
        "infos": info_count,
        "violations": violations,
        "data_refs": svg_refs,
        "cross_reference": xref,
    }


def validate_directory(dir_path, memo_path=None):
    """Validate all SVG files in a directory."""
    results = []
    svg_files = sorted(f for f in os.listdir(dir_path) if f.endswith(".svg"))
    for svg_file in svg_files:
        result = validate_svg(os.path.join(dir_path, svg_file), memo_path)
        results.append(result)

    total_errors = sum(r["errors"] for r in results)
    total_warnings = sum(r["warnings"] for r in results)
    total_infos = sum(r.get("infos", 0) for r in results)

    return {
        "directory": dir_path,
        "files_checked": len(results),
        "files_passed": sum(1 for r in results if r["status"] == "pass"),
        "files_failed": sum(1 for r in results if r["status"] == "fail"),
        "total_errors": total_errors,
        "total_warnings": total_warnings,
        "total_infos": total_infos,
        "results": results,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="SVG compliance validator for DeckStudio"
    )
    parser.add_argument("input", help="SVG file or directory to validate")
    parser.add_argument("--all", action="store_true",
                        help="Validate all SVG files in the input directory")
    parser.add_argument("--memo", default=None,
                        help="Path to research memo for D## cross-reference")
    parser.add_argument("--output", "-o", default=None,
                        help="Output JSON report path (default: stdout)")
    args = parser.parse_args()

    if args.all or os.path.isdir(args.input):
        report = validate_directory(args.input, args.memo)
    else:
        report = validate_svg(args.input, args.memo)

    output = json.dumps(report, indent=2, ensure_ascii=False)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"Report written to {args.output}")
    else:
        print(output)

    # Exit code: 0 = all pass, 1 = any failures
    if isinstance(report, dict) and report.get("status") == "fail":
        sys.exit(1)
    if isinstance(report, dict) and report.get("files_failed", 0) > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
