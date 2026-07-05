#!/usr/bin/env python3
"""
aesthetic_scorer.py — SVG Visual Aesthetic Scorer
DeckStudio-Den · v1.0.0

Computes 4 programmatically verifiable aesthetic metrics for SVG slides:
  1. Collision Detection  — overlapping elements (text overlap, shape overlap)
  2. Whitespace Ratio      — proportion of unused canvas area
  3. Visual Imbalance      — center-of-mass deviation from geometric center
  4. Aspect Ratio Compliance — element proportions within acceptable ranges

Based on AeSlides (arXiv 2604.22840) aesthetic metrics framework.
Pure stdlib — no external dependencies.

CLI
---
  python aesthetic_scorer.py score  slides/slide_01.svg
  python aesthetic_scorer.py batch  slides/ [-o aesthetic-report.json]
"""

import argparse
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET

__version__ = "1.0.0"

SVG_NS = "{http://www.w3.org/2000/svg}"
CANVAS_W = 1280.0
CANVAS_H = 720.0
CANVAS_AREA = CANVAS_W * CANVAS_H

# Aesthetic thresholds (calibrated for 1280×720 consulting slides)
THRESHOLDS = {
    "collision_max": 0.05,      # max 5% of elements may overlap
    "whitespace_min": 0.20,     # min 20% whitespace (breathing room)
    "whitespace_max": 0.65,     # max 65% whitespace (not too empty)
    "imbalance_max": 0.15,      # max 15% center-of-mass deviation
    "aspect_min": 0.4,          # min element aspect ratio (not too thin)
    "aspect_max": 8.0,          # max element aspect ratio (not too wide)
}


def _tag(local: str) -> str:
    return f"{SVG_NS}{local}"


def _parse_float(value, default=0.0):
    if value is None:
        return default
    m = re.match(r"[-+]?\d*\.?\d+", str(value).strip())
    return float(m.group()) if m else default


def _get_bboxes(root):
    """Extract bounding boxes from all visual elements in the SVG.

    Returns list of dicts: {tag, x, y, w, h, area}
    """
    bboxes = []

    for el in root.iter():
        tag = el.tag.replace(SVG_NS, "")
        x, y, w, h = 0.0, 0.0, 0.0, 0.0

        if tag == "rect":
            x = _parse_float(el.get("x"))
            y = _parse_float(el.get("y"))
            w = _parse_float(el.get("width"))
            h = _parse_float(el.get("height"))
        elif tag == "circle":
            cx = _parse_float(el.get("cx"))
            cy = _parse_float(el.get("cy"))
            r = _parse_float(el.get("r"))
            x, y, w, h = cx - r, cy - r, 2 * r, 2 * r
        elif tag == "ellipse":
            cx = _parse_float(el.get("cx"))
            cy = _parse_float(el.get("cy"))
            rx = _parse_float(el.get("rx"))
            ry = _parse_float(el.get("ry"))
            x, y, w, h = cx - rx, cy - ry, 2 * rx, 2 * ry
        elif tag == "line":
            x1 = _parse_float(el.get("x1"))
            y1 = _parse_float(el.get("y1"))
            x2 = _parse_float(el.get("x2"))
            y2 = _parse_float(el.get("y2"))
            x, y = min(x1, x2), min(y1, y2)
            w, h = abs(x2 - x1), abs(y2 - y1)
            if w < 1:
                w = 1
            if h < 1:
                h = 1
        elif tag == "text":
            x = _parse_float(el.get("x"))
            y = _parse_float(el.get("y"))
            fs = _parse_float(el.get("font-size"), 14)
            # Approximate text bbox from content length
            content = (el.text or "") + "".join(c.tail or "" for c in el.iter())
            char_w = fs * 0.55
            w = max(len(content.strip()) * char_w, fs)
            h = fs * 1.5
            y = y - fs  # text y is baseline
        elif tag == "image":
            x = _parse_float(el.get("x"))
            y = _parse_float(el.get("y"))
            w = _parse_float(el.get("width"))
            h = _parse_float(el.get("height"))
        elif tag in ("path", "polygon", "polyline"):
            # Skip complex shapes for collision detection
            continue
        else:
            continue

        if w > 0 and h > 0:
            area = w * h
            bboxes.append({"tag": tag, "x": x, "y": y, "w": w, "h": h, "area": area})

    return bboxes


def _rects_overlap(a, b, tolerance=4.0):
    """Check if two bounding boxes overlap (with pixel tolerance)."""
    return not (
        a["x"] + a["w"] <= b["x"] + tolerance or
        b["x"] + b["w"] <= a["x"] + tolerance or
        a["y"] + a["h"] <= b["y"] + tolerance or
        b["y"] + b["h"] <= a["y"] + tolerance
    )


# ---------------------------------------------------------------------------
# Metric 1: Collision Detection
# ---------------------------------------------------------------------------

def score_collision(bboxes):
    """Compute collision rate: fraction of element pairs that overlap.

    Returns (score 0-1, details dict).
    Higher score = fewer collisions = better.
    """
    if len(bboxes) < 2:
        return 1.0, {"pairs": 0, "overlaps": 0, "rate": 0.0}

    total_pairs = 0
    overlap_count = 0

    # Only check text vs text and text vs shape (skip shape vs shape)
    text_bboxes = [b for b in bboxes if b["tag"] == "text"]
    other_bboxes = [b for b in bboxes if b["tag"] != "text"]

    # Text-text overlaps (most visible)
    for i in range(len(text_bboxes)):
        for j in range(i + 1, len(text_bboxes)):
            total_pairs += 1
            if _rects_overlap(text_bboxes[i], text_bboxes[j]):
                overlap_count += 1

    # Text-shape overlaps
    for t in text_bboxes:
        for o in other_bboxes:
            if o["area"] > 100:  # ignore tiny decorative elements
                total_pairs += 1
                if _rects_overlap(t, o, tolerance=2.0):
                    overlap_count += 1

    rate = overlap_count / max(total_pairs, 1)
    score = max(0.0, 1.0 - rate / THRESHOLDS["collision_max"])
    score = min(1.0, score)

    return round(score, 3), {
        "pairs": total_pairs,
        "overlaps": overlap_count,
        "rate": round(rate, 4),
    }


# ---------------------------------------------------------------------------
# Metric 2: Whitespace Ratio
# ---------------------------------------------------------------------------

def score_whitespace(bboxes):
    """Compute whitespace ratio: proportion of canvas not occupied by elements.

    Returns (score 0-1, details dict).
    Score is 1.0 when whitespace is in the ideal range.
    """
    occupied = sum(b["area"] for b in bboxes)
    # Clamp to canvas area
    occupied = min(occupied, CANVAS_AREA)

    ws_ratio = 1.0 - (occupied / CANVAS_AREA)

    lo = THRESHOLDS["whitespace_min"]
    hi = THRESHOLDS["whitespace_max"]

    if lo <= ws_ratio <= hi:
        score = 1.0  # ideal range
    elif ws_ratio < lo:
        # Too little whitespace
        score = max(0.0, ws_ratio / lo)
    else:
        # Too much whitespace
        score = max(0.0, 1.0 - (ws_ratio - hi) / (1.0 - hi))

    return round(score, 3), {
        "whitespace_ratio": round(ws_ratio, 3),
        "occupied_px": round(occupied),
        "ideal_range": [lo, hi],
    }


# ---------------------------------------------------------------------------
# Metric 3: Visual Imbalance
# ---------------------------------------------------------------------------

def score_imbalance(bboxes):
    """Compute visual imbalance: center-of-mass deviation from geometric center.

    The center of mass is computed as area-weighted centroid of all elements.
    Deviation is normalized by half-diagonal of the canvas.

    Returns (score 0-1, details dict).
    """
    if not bboxes:
        return 1.0, {"deviation": 0.0, "com": [CANVAS_W / 2, CANVAS_H / 2]}

    total_area = sum(b["area"] for b in bboxes)
    if total_area == 0:
        return 1.0, {"deviation": 0.0, "com": [CANVAS_W / 2, CANVAS_H / 2]}

    # Area-weighted centroid
    cx = sum((b["x"] + b["w"] / 2) * b["area"] for b in bboxes) / total_area
    cy = sum((b["y"] + b["h"] / 2) * b["area"] for b in bboxes) / total_area

    # Geometric center
    gx, gy = CANVAS_W / 2, CANVAS_H / 2

    # Normalized deviation (0 = perfect center, 1 = corner)
    half_diag = math.sqrt(gx ** 2 + gy ** 2)
    dist = math.sqrt((cx - gx) ** 2 + (cy - gy) ** 2)
    deviation = dist / half_diag

    score = max(0.0, 1.0 - deviation / THRESHOLDS["imbalance_max"])
    score = min(1.0, score)

    return round(score, 3), {
        "center_of_mass": [round(cx, 1), round(cy, 1)],
        "geometric_center": [gx, gy],
        "deviation": round(deviation, 4),
        "deviation_px": round(dist, 1),
    }


# ---------------------------------------------------------------------------
# Metric 4: Aspect Ratio Compliance
# ---------------------------------------------------------------------------

def score_aspect_ratio(bboxes):
    """Check element aspect ratios are within acceptable ranges.

    Very thin or very wide elements suggest layout issues.

    Returns (score 0-1, details dict).
    """
    if not bboxes:
        return 1.0, {"violations": 0, "total": 0}

    violations = 0
    violators = []

    for b in bboxes:
        ratio = max(b["w"], b["h"]) / max(min(b["w"], b["h"]), 1)
        if ratio > THRESHOLDS["aspect_max"] or ratio < THRESHOLDS["aspect_min"]:
            violations += 1
            if len(violators) < 5:  # cap at 5 for readability
                violators.append({
                    "tag": b["tag"],
                    "size": f"{b['w']:.0f}\u00d7{b['h']:.0f}",
                    "ratio": round(ratio, 1),
                })

    rate = violations / max(len(bboxes), 1)
    score = max(0.0, 1.0 - rate * 3)  # harsh penalty: 33% violations = 0
    score = min(1.0, score)

    return round(score, 3), {
        "total": len(bboxes),
        "violations": violations,
        "violation_rate": round(rate, 3),
        "violators": violators,
    }


# ---------------------------------------------------------------------------
# Composite Score
# ---------------------------------------------------------------------------

WEIGHTS = {
    "collision": 0.35,
    "whitespace": 0.25,
    "imbalance": 0.20,
    "aspect_ratio": 0.20,
}


def score_svg(svg_path: str) -> dict:
    """Score a single SVG file on all 4 aesthetic metrics.

    Returns dict with:
        file, composite_score, scores (per-metric), details, issues
    """
    try:
        tree = ET.parse(svg_path)
    except (ET.ParseError, FileNotFoundError, Exception) as exc:
        return {
            "file": os.path.basename(svg_path),
            "composite_score": 0.0,
            "scores": {},
            "details": {},
            "issues": [{"severity": "fail", "message": f"Parse error: {exc}"}],
            "parse_error": str(exc),
        }

    root = tree.getroot()

    # Check canvas dimensions
    w = _parse_float(root.get("width"), CANVAS_W)
    h = _parse_float(root.get("height"), CANVAS_H)
    vb = root.get("viewBox")
    if vb:
        parts = vb.split()
        if len(parts) == 4:
            w = _parse_float(parts[2], w)
            h = _parse_float(parts[3], h)

    bboxes = _get_bboxes(root)

    # Compute 4 metrics
    collision_score, collision_detail = score_collision(bboxes)
    whitespace_score, whitespace_detail = score_whitespace(bboxes)
    imbalance_score, imbalance_detail = score_imbalance(bboxes)
    aspect_score, aspect_detail = score_aspect_ratio(bboxes)

    scores = {
        "collision": collision_score,
        "whitespace": whitespace_score,
        "imbalance": imbalance_score,
        "aspect_ratio": aspect_score,
    }

    details = {
        "collision": collision_detail,
        "whitespace": whitespace_detail,
        "imbalance": imbalance_detail,
        "aspect_ratio": aspect_detail,
    }

    # Weighted composite
    composite = sum(scores[k] * WEIGHTS[k] for k in WEIGHTS)

    # Generate issues
    issues = []
    if collision_score < 0.7:
        issues.append({
            "severity": "warning" if collision_score >= 0.5 else "fail",
            "metric": "collision",
            "message": f"\u5143\u7d20\u91cd\u53e0\u7387\u8fc7\u9ad8\uff1a{collision_detail['overlaps']}/{collision_detail['pairs']}\u5bf9\u91cd\u53e0\uff08\u5f97\u5206{collision_score}\uff09",
        })
    if whitespace_score < 0.7:
        ws = whitespace_detail["whitespace_ratio"]
        if ws < THRESHOLDS["whitespace_min"]:
            issues.append({
                "severity": "warning" if whitespace_score >= 0.5 else "fail",
                "metric": "whitespace",
                "message": f"\u7a7a\u767d\u7387\u8fc7\u4f4e\uff1a{ws:.0%}\uff08\u5efa\u8bae\u2265{THRESHOLDS['whitespace_min']:.0%}\uff09",
            })
        else:
            issues.append({
                "severity": "warning",
                "metric": "whitespace",
                "message": f"\u7a7a\u767d\u7387\u8fc7\u9ad8\uff1a{ws:.0%}\uff08\u5efa\u8bae\u2264{THRESHOLDS['whitespace_max']:.0%}\uff09",
            })
    if imbalance_score < 0.7:
        com = imbalance_detail["center_of_mass"]
        issues.append({
            "severity": "warning",
            "metric": "imbalance",
            "message": f"\u89c6\u89c9\u4e0d\u5e73\u8861\uff1a\u91cd\u5fc3({com[0]:.0f},{com[1]:.0f})\u504f\u79bb\u4e2d\u5fc3\uff08\u504f\u5dee{imbalance_detail['deviation_px']:.0f}px\uff09",
        })
    if aspect_score < 0.7:
        issues.append({
            "severity": "warning",
            "metric": "aspect_ratio",
            "message": f"\u5143\u7d20\u5bbd\u9ad8\u6bd4\u5f02\u5e38\uff1a{aspect_detail['violations']}/{aspect_detail['total']}\u4e2a\u5143\u7d20\u8d85\u51fa\u8303\u56f4",
        })

    return {
        "file": os.path.basename(svg_path),
        "canvas": f"{w:.0f}\u00d7{h:.0f}",
        "element_count": len(bboxes),
        "composite_score": round(composite, 3),
        "scores": scores,
        "details": details,
        "issues": issues,
        "parse_error": None,
    }


def batch_score(svg_dir: str) -> dict:
    """Score all SVG files in a directory.

    Returns dict with aggregate statistics and per-page results.
    """
    if not os.path.isdir(svg_dir):
        return {
            "total_slides": 0,
            "overall_score": 0.0,
            "per_page": [],
            "global_issues": [{"severity": "fail", "message": f"Directory not found: {svg_dir}"}],
        }

    svg_files = sorted(f for f in os.listdir(svg_dir) if f.lower().endswith(".svg"))

    results = []
    for fname in svg_files:
        path = os.path.join(svg_dir, fname)
        results.append(score_svg(path))

    # Aggregate
    scores = [r["composite_score"] for r in results]
    avg_score = sum(scores) / len(scores) if scores else 0.0

    # Per-metric averages
    metric_avgs = {}
    for metric in WEIGHTS:
        vals = [r["scores"].get(metric, 0) for r in results if metric in r.get("scores", {})]
        if vals:
            metric_avgs[metric] = round(sum(vals) / len(vals), 3)

    # Cross-page issues
    global_issues = []

    # Low-score pages
    low_pages = [r for r in results if r["composite_score"] < 0.5]
    if len(low_pages) > len(results) * 0.2:
        global_issues.append({
            "severity": "fail",
            "message": f"\u8d85\u8fc720%\u7684\u9875\u9762\u7f8e\u5b66\u8bc4\u5206\u4f4e\u4e8e0.5\uff08{len(low_pages)}/{len(results)}\u9875\uff09",
        })

    # Score variance (uneven quality)
    if len(scores) >= 5:
        mean = sum(scores) / len(scores)
        variance = sum((s - mean) ** 2 for s in scores) / len(scores)
        std = math.sqrt(variance)
        if std > 0.2:
            global_issues.append({
                "severity": "warning",
                "message": f"\u9875\u9762\u7f8e\u5b66\u8bc4\u5206\u65b9\u5dee\u8fc7\u5927\uff08\u03c3={std:.2f}\uff09\uff0c\u8d28\u91cf\u4e0d\u5747\u5300",
            })

    # Consistent imbalance direction
    com_xs = [r["details"]["imbalance"]["center_of_mass"][0]
              for r in results if "imbalance" in r.get("details", {})]
    if len(com_xs) >= 5:
        avg_cx = sum(com_xs) / len(com_xs)
        if abs(avg_cx - CANVAS_W / 2) > CANVAS_W * 0.1:
            global_issues.append({
                "severity": "warning",
                "message": f"\u5168\u5c40\u89c6\u89c9\u91cd\u5fc3\u504f\u79fb\uff1a\u5e73\u5747X={avg_cx:.0f}\uff08\u7406\u60f3\u503c={CANVAS_W / 2:.0f}\uff09",
            })

    return {
        "total_slides": len(results),
        "overall_score": round(avg_score, 3),
        "metric_averages": metric_avgs,
        "score_range": [round(min(scores), 3) if scores else 0, round(max(scores), 3) if scores else 0],
        "per_page": results,
        "global_issues": global_issues,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="SVG Visual Aesthetic Scorer \u2014 DeckStudio-Den (AeSlides metrics)"
    )
    sub = parser.add_subparsers(dest="command")

    p_score = sub.add_parser("score", help="Score a single SVG file")
    p_score.add_argument("svg", help="Path to SVG file")
    p_score.add_argument("--json", action="store_true", help="JSON output")

    p_batch = sub.add_parser("batch", help="Score all SVGs in a directory")
    p_batch.add_argument("dir", help="Directory containing SVG files")
    p_batch.add_argument("-o", "--output", help="Write JSON report to file")
    p_batch.add_argument("--json", action="store_true", help="JSON output")

    args = parser.parse_args()

    if args.command == "score":
        result = score_svg(args.svg)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f"Aesthetic Score: {result['composite_score']:.2f} \u2014 {result['file']}")
            for metric, score in result["scores"].items():
                print(f"  {metric:16s}: {score:.2f}")
            if result["issues"]:
                print(f"\nIssues ({len(result['issues'])}):")
                for issue in result["issues"]:
                    tag = "!" if issue["severity"] == "fail" else "~"
                    print(f"  [{tag}] {issue['message']}")
        sys.exit(0 if result["composite_score"] >= 0.5 else 1)

    elif args.command == "batch":
        result = batch_score(args.dir)
        if args.json or args.output:
            output = json.dumps(result, ensure_ascii=False, indent=2)
            if args.output:
                with open(args.output, "w", encoding="utf-8") as f:
                    f.write(output)
                print(f"Report written to {args.output}")
            else:
                print(output)
        else:
            print(f"Aesthetic Audit \u2014 {result['total_slides']} slides")
            print(f"Overall Score: {result['overall_score']:.2f}")
            if result.get("metric_averages"):
                for m, v in result["metric_averages"].items():
                    print(f"  {m:16s}: {v:.2f}")
            print()
            for r in result["per_page"]:
                sev = "OK" if r["composite_score"] >= 0.7 else ("~" if r["composite_score"] >= 0.5 else "!!")
                print(f"  [{sev:>2s}] {r['file']:30s}  {r['composite_score']:.2f}")
            if result["global_issues"]:
                print(f"\nGlobal Issues ({len(result['global_issues'])}):")
                for gi in result["global_issues"]:
                    tag = "!" if gi["severity"] == "fail" else "~"
                    print(f"  [{tag}] {gi['message']}")
        sys.exit(0 if result["overall_score"] >= 0.5 else 1)

    else:
        parser.print_help()
        sys.exit(2)


if __name__ == "__main__":
    main()
