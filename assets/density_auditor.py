#!/usr/bin/env python3
"""
density_auditor.py — SVG Information Density Auditor
DeckStudio-Den · v1.0.0

Analyzes SVG slide files and measures information density:
  - Text element / tspan / group counts
  - Character count and fill-rate estimation
  - Over-sparse / over-dense / wall-of-text detection
  - Per-slide pass/warning/fail verdict

Pure stdlib — no external dependencies.

CLI
---
  python density_auditor.py audit  slides/slide_01.svg [--mode hybrid]
  python density_auditor.py batch  slides/             [--mode hybrid] [-o density-report.json]

Modes: presenting | hybrid | reading
"""

import argparse
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET

# Optional: import aesthetic scorer for enhanced metrics
try:
    from aesthetic_scorer import score_collision, score_whitespace, score_imbalance, _get_bboxes
    HAS_AESTHETIC = True
except ImportError:
    HAS_AESTHETIC = False

__version__ = "1.1.0"

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SVG_NS = "{http://www.w3.org/2000/svg}"

# Standard DeckStudio content area (px)
CONTENT_AREA = {"x": 40, "y": 100, "w": 1200, "h": 590}
CONTENT_AREA_PX = CONTENT_AREA["w"] * CONTENT_AREA["h"]  # 708 000

# Default font size when not specified
DEFAULT_FONT_SIZE = 14.0

# Y-coordinate grouping tolerance (px)
Y_GROUP_TOLERANCE = 8

# Density thresholds per delivery mode
DENSITY_RULES = {
    "presenting": {
        "min_chars": 20,
        "max_chars": 150,
        "min_groups": 2,
        "max_groups": 8,
        "target_fill": (0.20, 0.50),
        "label": "演示模式（低密度）",
    },
    "hybrid": {
        "min_chars": 40,
        "max_chars": 400,
        "min_groups": 3,
        "max_groups": 12,
        "target_fill": (0.40, 0.70),
        "label": "混合模式（中密度）",
    },
    "reading": {
        "min_chars": 80,
        "max_chars": 800,
        "min_groups": 4,
        "max_groups": 20,
        "target_fill": (0.60, 0.90),
        "label": "阅读模式（高密度）",
    },
}

# ---------------------------------------------------------------------------
# SVG Parsing Helpers
# ---------------------------------------------------------------------------


def _tag(local: str) -> str:
    """Return namespaced SVG tag."""
    return f"{SVG_NS}{local}"


def _parse_float(value: str | None, default: float = 0.0) -> float:
    """Parse a numeric string, stripping units."""
    if value is None:
        return default
    m = re.match(r"[-+]?\d*\.?\d+", str(value).strip())
    return float(m.group()) if m else default


def _extract_font_size(el: ET.Element, inherited: float = DEFAULT_FONT_SIZE) -> float:
    """Get font-size from element attributes or style."""
    # Direct attribute
    fs = el.get("font-size")
    if fs:
        return _parse_float(fs, inherited)
    # Style attribute
    style = el.get("style", "")
    m = re.search(r"font-size\s*:\s*([\d.]+)", style)
    if m:
        return float(m.group(1))
    return inherited


def _text_content(el: ET.Element) -> str:
    """Get all text content from an element and its children."""
    parts = []
    if el.text:
        parts.append(el.text)
    for child in el:
        parts.append(_text_content(child))
        if child.tail:
            parts.append(child.tail)
    return "".join(parts)


def _group_by_y(elements: list[dict]) -> list[list[dict]]:
    """Group text elements by y-coordinate (within tolerance)."""
    if not elements:
        return []
    sorted_els = sorted(elements, key=lambda e: e["y"])
    groups: list[list[dict]] = [[sorted_els[0]]]
    for el in sorted_els[1:]:
        if abs(el["y"] - groups[-1][0]["y"]) <= Y_GROUP_TOLERANCE:
            groups[-1].append(el)
        else:
            groups.append([el])
    return groups


def parse_svg(svg_path: str) -> dict:
    """Parse an SVG file and extract text metrics.

    Returns
    -------
    dict with keys:
        text_elements : list of {text, x, y, font_size, char_count, has_tspan}
        tspan_count   : int
        total_chars   : int (non-whitespace)
        total_chars_raw : int (with whitespace)
        groups        : list of lists (y-grouped elements)
        group_count   : int (distinct y-groups)
        svg_width     : float
        svg_height    : float
        parse_error   : str | None
    """
    result = {
        "text_elements": [],
        "tspan_count": 0,
        "total_chars": 0,
        "total_chars_raw": 0,
        "groups": [],
        "group_count": 0,
        "svg_width": 1280.0,
        "svg_height": 720.0,
        "parse_error": None,
    }

    try:
        tree = ET.parse(svg_path)
    except ET.ParseError as exc:
        result["parse_error"] = f"XML parse error: {exc}"
        return result
    except FileNotFoundError:
        result["parse_error"] = f"File not found: {svg_path}"
        return result
    except Exception as exc:
        result["parse_error"] = str(exc)
        return result

    root = tree.getroot()

    # SVG dimensions
    result["svg_width"] = _parse_float(root.get("width"), 1280.0)
    result["svg_height"] = _parse_float(root.get("height"), 720.0)

    # Also check viewBox
    vb = root.get("viewBox")
    if vb:
        parts = vb.split()
        if len(parts) == 4:
            result["svg_width"] = _parse_float(parts[2], result["svg_width"])
            result["svg_height"] = _parse_float(parts[3], result["svg_height"])

    # Find all <text> elements (recursive)
    for text_el in root.iter(_tag("text")):
        x = _parse_float(text_el.get("x"), 0)
        y = _parse_float(text_el.get("y"), 0)
        fs = _extract_font_size(text_el)
        content = _text_content(text_el).strip()

        # Count tspans
        tspans = list(text_el.iter(_tag("tspan")))
        result["tspan_count"] += len(tspans)

        if not content:
            continue

        char_count = len(content)
        raw_count = len(_text_content(text_el))

        result["text_elements"].append({
            "text": content[:80] + ("…" if len(content) > 80 else ""),
            "x": x,
            "y": y,
            "font_size": fs,
            "char_count": char_count,
            "has_tspan": len(tspans) > 0,
        })
        result["total_chars"] += char_count
        result["total_chars_raw"] += raw_count

    # Group by y
    result["groups"] = _group_by_y(result["text_elements"])
    result["group_count"] = len(result["groups"])

    # Extract bounding boxes for aesthetic scoring (if available)
    if HAS_AESTHETIC:
        result["bboxes"] = _get_bboxes(root)
    else:
        result["bboxes"] = []

    return result


# ---------------------------------------------------------------------------
# Density Analysis
# ---------------------------------------------------------------------------


def _estimate_text_area(elements: list[dict]) -> float:
    """Estimate total text area in pixels."""
    area = 0.0
    for el in elements:
        # Approximate: char_count × font_size × 0.6 (monospace-ish)
        char_w = el["font_size"] * 0.6
        line_h = el["font_size"] * 1.4
        el_area = el["char_count"] * char_w * line_h / max(el["char_count"], 1)
        # Simplify: each char occupies roughly font_size × 0.6 × font_size × 1.4
        el_area = el["char_count"] * char_w * line_h
        area += el_area
    return area


def _detect_issues(parsed: dict, rules: dict) -> list[dict]:
    """Detect density issues for a single SVG.

    Returns list of {severity, category, message}.
    """
    issues = []
    chars = parsed["total_chars"]
    groups = parsed["group_count"]
    elements = parsed["text_elements"]

    min_chars = rules["min_chars"]
    max_chars = rules["max_chars"]
    min_groups = rules["min_groups"]
    max_groups = rules["max_groups"]
    fill_lo, fill_hi = rules["target_fill"]

    # --- Over-sparse ---
    if chars < min_chars:
        issues.append({
            "severity": "warning" if chars >= min_chars * 0.5 else "fail",
            "category": "over-sparse",
            "message": f"字符数过少：{chars} < {min_chars}（{rules['label']}最低要求）",
        })

    # Few text elements
    body_elements = [e for e in elements if e["char_count"] > 2]
    if len(body_elements) < 3:
        issues.append({
            "severity": "warning",
            "category": "over-sparse",
            "message": f"文本元素过少：仅 {len(body_elements)} 个有效文本元素",
        })

    # Short text elements (excluding titles)
    for el in elements:
        if el["char_count"] < 5 and el["font_size"] < 24:
            issues.append({
                "severity": "warning",
                "category": "over-sparse",
                "message": f"过短文本：'{el['text']}'（{el['char_count']}字，非标题）",
            })

    # --- Over-dense ---
    if chars > max_chars:
        issues.append({
            "severity": "warning" if chars <= max_chars * 1.3 else "fail",
            "category": "over-dense",
            "message": f"字符数过多：{chars} > {max_chars}（{rules['label']}上限）",
        })

    if groups > max_groups:
        issues.append({
            "severity": "warning",
            "category": "over-dense",
            "message": f"文本组过多：{groups} 组 > {max_groups} 组上限",
        })

    # Long text without tspan breaks
    for el in elements:
        if el["char_count"] > 80 and not el["has_tspan"]:
            issues.append({
                "severity": "fail",
                "category": "wall-of-text",
                "message": f"文字墙：'{el['text'][:40]}…'（{el['char_count']}字无换行）",
            })

    # --- Fill rate ---
    text_area = _estimate_text_area(elements)
    fill_rate = min(text_area / CONTENT_AREA_PX, 1.0) if CONTENT_AREA_PX > 0 else 0

    if fill_rate > fill_hi * 1.3:
        issues.append({
            "severity": "fail",
            "category": "over-dense",
            "message": f"填充率过高：{fill_rate:.0%} > {fill_hi:.0%} × 1.3",
        })
    elif fill_rate > fill_hi:
        issues.append({
            "severity": "warning",
            "category": "over-dense",
            "message": f"填充率偏高：{fill_rate:.0%} > {fill_hi:.0%}",
        })

    if fill_rate < fill_lo * 0.5:
        issues.append({
            "severity": "warning",
            "category": "over-sparse",
            "message": f"填充率过低：{fill_rate:.0%} < {fill_lo:.0%} × 0.5",
        })

    return issues


def audit_svg_density(svg_path: str, mode: str = "hybrid") -> dict:
    """Audit a single SVG file for information density.

    Parameters
    ----------
    svg_path : str
        Path to the SVG file.
    mode : str
        Delivery mode: 'presenting', 'hybrid', or 'reading'.

    Returns
    -------
    dict with keys:
        file        : str
        mode        : str
        passed      : bool
        severity    : str ('pass' | 'warning' | 'fail')
        fill_rate   : float (0-1)
        char_count  : int
        group_count : int
        tspan_count : int
        text_element_count : int
        issues      : list of {severity, category, message}
        parse_error : str | None
    """
    if mode not in DENSITY_RULES:
        mode = "hybrid"

    parsed = parse_svg(svg_path)
    rules = DENSITY_RULES[mode]

    if parsed["parse_error"]:
        return {
            "file": os.path.basename(svg_path),
            "mode": mode,
            "passed": False,
            "severity": "fail",
            "fill_rate": 0.0,
            "char_count": 0,
            "group_count": 0,
            "tspan_count": 0,
            "text_element_count": 0,
            "issues": [{"severity": "fail", "category": "parse-error",
                         "message": parsed["parse_error"]}],
            "parse_error": parsed["parse_error"],
        }

    issues = _detect_issues(parsed, rules)

    # Compute fill rate
    text_area = _estimate_text_area(parsed["text_elements"])
    fill_rate = min(text_area / CONTENT_AREA_PX, 1.0) if CONTENT_AREA_PX > 0 else 0

    # Aesthetic metrics (if aesthetic_scorer is available)
    aesthetic = {}
    if HAS_AESTHETIC and parsed.get("bboxes"):
        from aesthetic_scorer import score_collision, score_whitespace, score_imbalance, score_aspect_ratio
        bboxes = parsed["bboxes"]
        collision_score, _ = score_collision(bboxes)
        whitespace_score, _ = score_whitespace(bboxes)
        imbalance_score, _ = score_imbalance(bboxes)
        aspect_score, _ = score_aspect_ratio(bboxes)
        aesthetic = {
            "collision": collision_score,
            "whitespace": whitespace_score,
            "imbalance": imbalance_score,
            "aspect_ratio": aspect_score,
            "composite": round(
                collision_score * 0.35 + whitespace_score * 0.25 +
                imbalance_score * 0.20 + aspect_score * 0.20, 3
            ),
        }

    # Aesthetic issues
    if aesthetic:
        if aesthetic.get("collision", 1.0) < 0.7:
            issues.append({
                "severity": "warning" if aesthetic["collision"] >= 0.5 else "fail",
                "category": "aesthetic-collision",
                "message": f"美学-元素重叠：得分{aesthetic['collision']:.2f}（建议≥0.7）",
            })
        if aesthetic.get("whitespace", 1.0) < 0.7:
            issues.append({
                "severity": "warning",
                "category": "aesthetic-whitespace",
                "message": f"美学-空白率异常：得分{aesthetic['whitespace']:.2f}（建议≥0.7）",
            })
        if aesthetic.get("imbalance", 1.0) < 0.7:
            issues.append({
                "severity": "warning",
                "category": "aesthetic-imbalance",
                "message": f"美学-视觉不平衡：得分{aesthetic['imbalance']:.2f}（建议≥0.7）",
            })

    # Determine severity
    has_fail = any(i["severity"] == "fail" for i in issues)
    has_warning = any(i["severity"] == "warning" for i in issues)
    severity = "fail" if has_fail else ("warning" if has_warning else "pass")

    return {
        "file": os.path.basename(svg_path),
        "mode": mode,
        "passed": severity != "fail",
        "severity": severity,
        "fill_rate": round(fill_rate, 3),
        "char_count": parsed["total_chars"],
        "group_count": parsed["group_count"],
        "tspan_count": parsed["tspan_count"],
        "text_element_count": len(parsed["text_elements"]),
        "issues": issues,
        "aesthetic": aesthetic,
        "parse_error": None,
    }


def batch_audit(svg_dir: str, mode: str = "hybrid") -> dict:
    """Audit all SVG files in a directory.

    Parameters
    ----------
    svg_dir : str
        Directory containing SVG files.
    mode : str
        Delivery mode.

    Returns
    -------
    dict with keys:
        mode           : str
        total_slides   : int
        passed_count   : int
        warning_count  : int
        failed_count   : int
        parse_errors   : int
        overall_pass   : bool
        per_page       : list of audit results
        summary_stats  : dict of aggregate metrics
        global_issues  : list of cross-page issues
    """
    if mode not in DENSITY_RULES:
        mode = "hybrid"

    if not os.path.isdir(svg_dir):
        return {
            "mode": mode,
            "total_slides": 0,
            "passed_count": 0,
            "warning_count": 0,
            "failed_count": 0,
            "parse_errors": 0,
            "overall_pass": False,
            "per_page": [],
            "summary_stats": {},
            "global_issues": [{"severity": "fail", "category": "io-error",
                                "message": f"Directory not found: {svg_dir}"}],
        }

    svg_files = sorted(
        f for f in os.listdir(svg_dir) if f.lower().endswith(".svg")
    )

    results = []
    for fname in svg_files:
        path = os.path.join(svg_dir, fname)
        result = audit_svg_density(path, mode)
        results.append(result)

    # Aggregate
    passed = sum(1 for r in results if r["severity"] == "pass")
    warnings = sum(1 for r in results if r["severity"] == "warning")
    failed = sum(1 for r in results if r["severity"] == "fail")
    parse_errors = sum(1 for r in results if r["parse_error"])

    # Stats
    char_counts = [r["char_count"] for r in results if r["char_count"] > 0]
    fill_rates = [r["fill_rate"] for r in results if r["fill_rate"] > 0]
    group_counts = [r["group_count"] for r in results if r["group_count"] > 0]

    stats = {}
    if char_counts:
        stats["char_count"] = {
            "min": min(char_counts),
            "max": max(char_counts),
            "avg": round(sum(char_counts) / len(char_counts), 1),
            "median": sorted(char_counts)[len(char_counts) // 2],
        }
    if fill_rates:
        stats["fill_rate"] = {
            "min": round(min(fill_rates), 3),
            "max": round(max(fill_rates), 3),
            "avg": round(sum(fill_rates) / len(fill_rates), 3),
        }
    if group_counts:
        stats["group_count"] = {
            "min": min(group_counts),
            "max": max(group_counts),
            "avg": round(sum(group_counts) / len(group_counts), 1),
        }

    # Global issues (cross-page patterns)
    global_issues = []

    # Consecutive over-dense pages
    dense_streak = 0
    for r in results:
        if r["severity"] == "fail" and any(
            i["category"] == "over-dense" for i in r["issues"]
        ):
            dense_streak += 1
            if dense_streak >= 3:
                global_issues.append({
                    "severity": "fail",
                    "category": "consecutive-dense",
                    "message": f"连续 {dense_streak} 页信息过密（{r['file']}附近）",
                })
        else:
            dense_streak = 0

    # Consecutive under-dense pages
    sparse_streak = 0
    for r in results:
        if any(i["category"] == "over-sparse" for i in r["issues"]):
            sparse_streak += 1
            if sparse_streak >= 4:
                global_issues.append({
                    "severity": "warning",
                    "category": "consecutive-sparse",
                    "message": f"连续 {sparse_streak} 页信息过疏（{r['file']}附近）",
                })
        else:
            sparse_streak = 0

    # Fill rate variance (uneven density distribution)
    if len(fill_rates) >= 5:
        mean_fr = sum(fill_rates) / len(fill_rates)
        variance = sum((fr - mean_fr) ** 2 for fr in fill_rates) / len(fill_rates)
        std_dev = math.sqrt(variance)
        if std_dev > 0.2:
            global_issues.append({
                "severity": "warning",
                "category": "uneven-density",
                "message": f"页面密度方差过大（σ={std_dev:.2f}），部分页面过密或过疏",
            })

    return {
        "mode": mode,
        "total_slides": len(results),
        "passed_count": passed,
        "warning_count": warnings,
        "failed_count": failed,
        "parse_errors": parse_errors,
        "overall_pass": failed == 0,
        "per_page": results,
        "summary_stats": stats,
        "global_issues": global_issues,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _print_result(result: dict, verbose: bool = False) -> None:
    """Pretty-print a single audit result."""
    sev_icon = {"pass": "[PASS]", "warning": "[WARN]", "fail": "[FAIL]"}
    icon = sev_icon.get(result["severity"], "?")
    print(f"  {icon} {result['file']}")
    print(f"    字符: {result['char_count']}  "
          f"组: {result['group_count']}  "
          f"填充率: {result['fill_rate']:.0%}  "
          f"[{result['severity'].upper()}]")
    if verbose or result["severity"] != "pass":
        for issue in result["issues"]:
            tag = "!" if issue["severity"] == "fail" else "~"
            print(f"    [{tag}] {issue['category']}: {issue['message']}")


def main():
    parser = argparse.ArgumentParser(
        description="SVG Information Density Auditor — DeckStudio-Den"
    )
    sub = parser.add_subparsers(dest="command")

    # audit (single file)
    p_audit = sub.add_parser("audit", help="Audit a single SVG file")
    p_audit.add_argument("svg", help="Path to SVG file")
    p_audit.add_argument("--mode", default="hybrid",
                         choices=list(DENSITY_RULES.keys()),
                         help="Delivery mode (default: hybrid)")
    p_audit.add_argument("--json", action="store_true", help="JSON output")

    # batch (directory)
    p_batch = sub.add_parser("batch", help="Audit all SVGs in a directory")
    p_batch.add_argument("dir", help="Directory containing SVG files")
    p_batch.add_argument("--mode", default="hybrid",
                         choices=list(DENSITY_RULES.keys()),
                         help="Delivery mode (default: hybrid)")
    p_batch.add_argument("-o", "--output", help="Write JSON report to file")
    p_batch.add_argument("--json", action="store_true", help="JSON output")
    p_batch.add_argument("-v", "--verbose", action="store_true",
                         help="Show all issues including warnings")

    args = parser.parse_args()

    if args.command == "audit":
        result = audit_svg_density(args.svg, args.mode)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            _print_result(result, verbose=True)
        sys.exit(0 if result["passed"] else 1)

    elif args.command == "batch":
        result = batch_audit(args.dir, args.mode)
        if args.json or args.output:
            output = json.dumps(result, ensure_ascii=False, indent=2)
            if args.output:
                with open(args.output, "w", encoding="utf-8") as f:
                    f.write(output)
                print(f"Report written to {args.output}")
            else:
                print(output)
        else:
            print(f"Density Audit Report — mode: {args.mode}")
            print(f"Slides: {result['total_slides']} | "
                  f"Pass: {result['passed_count']} | "
                  f"Warning: {result['warning_count']} | "
                  f"Fail: {result['failed_count']}")
            if result["summary_stats"]:
                cs = result["summary_stats"].get("char_count", {})
                fr = result["summary_stats"].get("fill_rate", {})
                if cs:
                    print(f"Chars: avg={cs['avg']} min={cs['min']} max={cs['max']}")
                if fr:
                    print(f"Fill:  avg={fr['avg']:.0%} min={fr['min']:.0%} max={fr['max']:.0%}")
            print()
            for r in result["per_page"]:
                _print_result(r, verbose=args.verbose)
            if result["global_issues"]:
                print(f"\nGlobal Issues ({len(result['global_issues'])}):")
                for gi in result["global_issues"]:
                    tag = "!" if gi["severity"] == "fail" else "~"
                    print(f"  [{tag}] {gi['message']}")
        sys.exit(0 if result["overall_pass"] else 1)

    else:
        parser.print_help()
        sys.exit(2)


if __name__ == "__main__":
    main()
