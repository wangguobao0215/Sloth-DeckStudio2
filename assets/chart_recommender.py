#!/usr/bin/env python3
"""
chart_recommender.py — Smart Chart Type Recommendation Engine
DeckStudio-Den · v1.0.0

Analyzes data characteristics and presentation context to recommend the
optimal chart type from 16 supported types.

Recommendation factors:
  - Data shape (categorical vs continuous, dimensions, series count)
  - Analytical intent (comparison, trend, distribution, composition, relationship)
  - Theme compatibility (chart-affinity from theme preset)
  - Visual rhythm (avoid repeating same chart type)

Based on AntV Chart Visualization Skills and data-to-viz.com decision tree.
Pure stdlib — no external dependencies.

CLI
---
  python chart_recommender.py recommend --intent comparison --categories 5 --series 2
  python chart_recommender.py recommend --config data-profile.json --theme consulting-classic
"""

import argparse
import json
import sys

__version__ = "1.0.0"

# 16 chart types supported by chart_renderer.py
SUPPORTED_CHART_TYPES = [
    "bar", "horizontal_bar", "line", "multi_line", "area",
    "stacked_bar", "donut", "lollipop", "waterfall", "scatter",
    "radar", "funnel", "gauge", "kpi_card", "gantt", "waffle",
]

# Analytical intents
INTENTS = [
    "comparison",      # 比较：不同类别之间的数值对比
    "trend",           # 趋势：随时间变化的走势
    "distribution",    # 分布：数据的分散程度
    "composition",     # 构成：各部分占整体的比例
    "relationship",    # 关系：两个或多个变量之间的关联
    "ranking",         # 排名：从高到低或从低到高排列
    "progress",        # 进度：目标完成程度
    "flow",            # 流程：阶段间的转化或流转
    "timeline",        # 时间线：事件的时间序列
]

# Decision tree: intent → data shape → chart type
# Each entry: (chart_type, base_score, conditions)
DECISION_RULES = {
    "comparison": [
        ("bar", 0.9, {"max_categories": 12, "max_series": 4}),
        ("horizontal_bar", 0.85, {"min_categories": 4, "max_categories": 30, "long_labels": True}),
        ("lollipop", 0.8, {"min_categories": 3, "max_categories": 20, "max_series": 2}),
        ("radar", 0.7, {"min_categories": 3, "max_categories": 8, "min_series": 2, "max_series": 5}),
        ("kpi_card", 0.6, {"max_categories": 4, "max_series": 1, "highlight_single": True}),
    ],
    "trend": [
        ("line", 0.95, {"continuous": True, "max_series": 1}),
        ("multi_line", 0.9, {"continuous": True, "min_series": 2, "max_series": 6}),
        ("area", 0.75, {"continuous": True, "max_series": 3, "show_volume": True}),
        ("bar", 0.5, {"discrete_time": True, "max_categories": 12}),
    ],
    "distribution": [
        ("bar", 0.85, {"binned": True}),
        ("scatter", 0.8, {"continuous": True, "large_dataset": True}),
        ("area", 0.6, {"continuous": True, "show_density": True}),
    ],
    "composition": [
        ("donut", 0.9, {"max_categories": 6, "show_percentage": True}),
        ("stacked_bar", 0.85, {"min_categories": 2, "show_parts": True}),
        ("waffle", 0.7, {"max_categories": 5, "show_percentage": True}),
        ("area", 0.6, {"continuous": True, "stacked": True}),
    ],
    "relationship": [
        ("scatter", 0.95, {"two_variables": True, "large_dataset": True}),
        ("radar", 0.7, {"multi_dimension": True, "max_categories": 8}),
        ("line", 0.5, {"two_variables": True, "continuous": True}),
    ],
    "ranking": [
        ("horizontal_bar", 0.95, {"sorted": True, "max_categories": 20}),
        ("lollipop", 0.85, {"sorted": True, "min_categories": 3}),
        ("bar", 0.7, {"sorted": True, "max_categories": 12}),
    ],
    "progress": [
        ("gauge", 0.95, {"single_metric": True, "has_target": True}),
        ("kpi_card", 0.8, {"single_metric": True}),
        ("waffle", 0.7, {"single_metric": True, "show_percentage": True}),
    ],
    "flow": [
        ("funnel", 0.95, {"sequential_stages": True}),
        ("waterfall", 0.8, {"additions_subtractions": True}),
        ("gantt", 0.6, {"time_ranges": True}),
    ],
    "timeline": [
        ("gantt", 0.9, {"time_ranges": True, "overlapping": True}),
        ("line", 0.7, {"continuous": True}),
        ("bar", 0.5, {"discrete_periods": True}),
    ],
}

# Data volume adjustments
VOLUME_PENALTIES = {
    "donut": {"max_categories": 8, "penalty": -0.3},  # too many slices
    "radar": {"max_categories": 8, "penalty": -0.4},
    "waffle": {"max_categories": 5, "penalty": -0.3},
    "gauge": {"max_series": 1, "penalty": -0.5},
}


def recommend_chart(
    intent: str = "comparison",
    categories: int = 5,
    series: int = 1,
    continuous: bool = False,
    has_target: bool = False,
    long_labels: bool = False,
    sorted_data: bool = False,
    theme_affinity: dict = None,
    recent_charts: list = None,
) -> dict:
    """Recommend chart types based on data characteristics and context.

    Parameters
    ----------
    intent : str
        Analytical intent (comparison, trend, composition, etc.)
    categories : int
        Number of data categories/groups
    series : int
        Number of data series
    continuous : bool
        Whether data is continuous (time series, measurements)
    has_target : bool
        Whether data has a target/goal value
    long_labels : bool
        Whether category labels are long (>10 chars)
    sorted_data : bool
        Whether data is pre-sorted
    theme_affinity : dict or None
        Theme's chart-affinity mapping {excellent: [...], good: [...], ...}
    recent_charts : list or None
        Chart types used in recent pages (for diversity penalty)

    Returns
    -------
    dict with:
        recommendations: list of {type, score, reason} (top 3)
        primary: str (best recommendation)
        confidence: float (0-1)
        reasoning: list of str (explanation)
    """
    if intent not in DECISION_RULES:
        intent = "comparison"

    rules = DECISION_RULES[intent]
    scored = []
    reasoning = []

    for chart_type, base_score, conditions in rules:
        score = base_score
        reasons = []

        # Check data shape compatibility
        max_cat = conditions.get("max_categories", 999)
        min_cat = conditions.get("min_categories", 0)
        max_ser = conditions.get("max_series", 999)
        min_ser = conditions.get("min_series", 0)

        if categories > max_cat:
            score -= 0.2 * (categories - max_cat) / max(categories, 1)
            reasons.append(f"类别数({categories})超过推荐上限({max_cat})")
        if categories < min_cat:
            score -= 0.15
            reasons.append(f"类别数({categories})低于最低要求({min_cat})")
        if series > max_ser:
            score -= 0.2
            reasons.append(f"系列数({series})超过推荐上限({max_ser})")
        if series < min_ser:
            score -= 0.15

        # Boolean condition matching
        if conditions.get("continuous") and not continuous:
            score -= 0.1
        if conditions.get("long_labels") and long_labels:
            score += 0.1
            reasons.append("长标签适合水平排列")
        if conditions.get("sorted") and sorted_data:
            score += 0.05
        if conditions.get("has_target") and has_target:
            score += 0.1
            reasons.append("有目标值，适合进度展示")

        # Volume penalties
        if chart_type in VOLUME_PENALTIES:
            vp = VOLUME_PENALTIES[chart_type]
            if categories > vp.get("max_categories", 999):
                score += vp["penalty"]

        # Theme affinity bonus
        if theme_affinity:
            excellent = theme_affinity.get("excellent", [])
            good = theme_affinity.get("good", [])
            fair = theme_affinity.get("fair", [])
            poor = theme_affinity.get("poor", [])
            if chart_type in excellent:
                score += 0.1
                reasons.append(f"当前主题对此图表类型适配度: excellent")
            elif chart_type in good:
                score += 0.05
            elif chart_type in poor:
                score -= 0.15
                reasons.append(f"当前主题对此图表类型适配度: poor（建议避免）")

        # Diversity penalty (avoid repeating recent chart types)
        if recent_charts:
            repeat_count = recent_charts.count(chart_type)
            if repeat_count >= 2:
                score -= 0.3
                reasons.append(f"近页已使用{repeat_count}次此类型（建议多样化）")
            elif repeat_count >= 1:
                score -= 0.1

        # Clamp score
        score = max(0.0, min(1.0, score))

        scored.append({
            "type": chart_type,
            "score": round(score, 3),
            "reasons": reasons,
        })

    # Sort by score descending
    scored.sort(key=lambda x: x["score"], reverse=True)

    # Top 3
    top3 = scored[:3]
    primary = top3[0]["type"] if top3 else "bar"
    confidence = top3[0]["score"] if top3 else 0.0

    return {
        "recommendations": top3,
        "primary": primary,
        "confidence": confidence,
        "intent": intent,
        "data_profile": {
            "categories": categories,
            "series": series,
            "continuous": continuous,
            "long_labels": long_labels,
        },
        "reasoning": top3[0].get("reasons", []) if top3 else [],
    }


def recommend_from_config(config_path: str, theme_name: str = None) -> dict:
    """Recommend chart types from a JSON config file.

    Config format:
    {
        "intent": "comparison",
        "categories": 5,
        "series": 2,
        "continuous": false,
        "has_target": false,
        "long_labels": false,
        "sorted_data": false,
        "theme_affinity": {"excellent": [...], "good": [...], ...},
        "recent_charts": ["bar", "line"]
    }
    """
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        return {"error": str(e), "recommendations": [], "primary": "bar"}

    return recommend_chart(
        intent=config.get("intent", "comparison"),
        categories=config.get("categories", 5),
        series=config.get("series", 1),
        continuous=config.get("continuous", False),
        has_target=config.get("has_target", False),
        long_labels=config.get("long_labels", False),
        sorted_data=config.get("sorted_data", False),
        theme_affinity=config.get("theme_affinity"),
        recent_charts=config.get("recent_charts"),
    )


def batch_recommend(pages: list, theme_affinity: dict = None) -> dict:
    """Recommend chart types for multiple pages at once.

    Each page in `pages` should have: {page_num, intent, categories, series, ...}
    Automatically tracks recent_charts for diversity.

    Returns dict with per-page recommendations and global diversity analysis.
    """
    results = []
    chart_history = []

    for page in pages:
        rec = recommend_chart(
            intent=page.get("intent", "comparison"),
            categories=page.get("categories", 5),
            series=page.get("series", 1),
            continuous=page.get("continuous", False),
            has_target=page.get("has_target", False),
            long_labels=page.get("long_labels", False),
            sorted_data=page.get("sorted_data", False),
            theme_affinity=theme_affinity,
            recent_charts=chart_history[-3:],  # last 3 pages
        )
        rec["page_num"] = page.get("page_num", len(results) + 1)
        results.append(rec)
        chart_history.append(rec["primary"])

    # Global diversity analysis
    unique_types = len(set(chart_history))
    total = len(chart_history)
    diversity_score = unique_types / max(total, 1)

    type_counts = {}
    for ct in chart_history:
        type_counts[ct] = type_counts.get(ct, 0) + 1

    return {
        "per_page": results,
        "diversity": {
            "unique_types": unique_types,
            "total_charts": total,
            "diversity_score": round(diversity_score, 3),
            "type_distribution": type_counts,
            "meets_minimum": unique_types >= 5,
            "no_overuse": all(v <= total * 0.4 for v in type_counts.values()),
        },
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Smart Chart Type Recommendation Engine — DeckStudio-Den"
    )
    sub = parser.add_subparsers(dest="command")

    p_rec = sub.add_parser("recommend", help="Recommend chart type")
    p_rec.add_argument("--intent", default="comparison", choices=INTENTS)
    p_rec.add_argument("--categories", type=int, default=5)
    p_rec.add_argument("--series", type=int, default=1)
    p_rec.add_argument("--continuous", action="store_true")
    p_rec.add_argument("--has-target", action="store_true")
    p_rec.add_argument("--long-labels", action="store_true")
    p_rec.add_argument("--sorted", action="store_true", dest="sorted_data")
    p_rec.add_argument("--theme", type=str, default=None, help="Theme name for affinity")
    p_rec.add_argument("--recent", type=str, nargs="*", help="Recent chart types")
    p_rec.add_argument("--config", type=str, help="JSON config file path")
    p_rec.add_argument("--json", action="store_true")

    p_batch = sub.add_parser("batch", help="Batch recommend for multiple pages")
    p_batch.add_argument("config", help="JSON config file with pages array")
    p_batch.add_argument("--theme", type=str, default=None)
    p_batch.add_argument("-o", "--output", help="Write JSON report to file")

    args = parser.parse_args()

    if args.command == "recommend":
        if args.config:
            result = recommend_from_config(args.config, args.theme)
        else:
            # Load theme affinity if specified
            theme_affinity = None
            if args.theme:
                try:
                    yaml_path = f"references/brand-presets/{args.theme}.yaml"
                    # Simple YAML-like parsing for chart-affinity
                    theme_affinity = _load_theme_affinity(yaml_path)
                except Exception:
                    pass

            result = recommend_chart(
                intent=args.intent,
                categories=args.categories,
                series=args.series,
                continuous=args.continuous,
                has_target=args.has_target,
                long_labels=args.long_labels,
                sorted_data=args.sorted_data,
                theme_affinity=theme_affinity,
                recent_charts=args.recent,
            )

        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f"Chart Recommendation — intent: {result.get('intent', 'N/A')}")
            print(f"Primary: {result['primary']} (confidence: {result['confidence']:.0%})")
            for rec in result.get("recommendations", []):
                print(f"  {rec['type']:20s}  score={rec['score']:.2f}")
                for r in rec.get("reasons", []):
                    print(f"    → {r}")
        sys.exit(0)

    elif args.command == "batch":
        try:
            with open(args.config, "r", encoding="utf-8") as f:
                config = json.load(f)
            pages = config.get("pages", [])
            theme_affinity = config.get("theme_affinity")
        except Exception as e:
            print(f"Error loading config: {e}", file=sys.stderr)
            sys.exit(1)

        result = batch_recommend(pages, theme_affinity)
        output = json.dumps(result, ensure_ascii=False, indent=2)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Report written to {args.output}")
        else:
            print(output)
        sys.exit(0)

    else:
        parser.print_help()
        sys.exit(2)


def _load_theme_affinity(yaml_path: str) -> dict:
    """Simple parser for chart-affinity section in theme YAML.

    This avoids a PyYAML dependency by doing minimal line-by-line parsing.
    """
    affinity = {}
    current_level = None

    try:
        with open(yaml_path, "r", encoding="utf-8") as f:
            in_affinity = False
            for line in f:
                stripped = line.strip()
                if stripped.startswith("chart-affinity:"):
                    in_affinity = True
                    continue
                if in_affinity:
                    if not line.startswith(" ") and not line.startswith("\t"):
                        break  # end of section
                    if stripped.endswith(":") and not stripped.startswith("-"):
                        current_level = stripped.rstrip(":")
                        affinity[current_level] = []
                    elif stripped.startswith("- ") and current_level:
                        affinity[current_level].append(stripped[2:].strip())
    except FileNotFoundError:
        pass

    return affinity if affinity else None


if __name__ == "__main__":
    main()
