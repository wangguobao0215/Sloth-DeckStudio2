"""
Layout Knowledge Base Retrieval Engine for Sloth-DeckStudio-Den.

Implements layout-aware RAG: given content features for a slide,
retrieves the best-matching layout from a knowledge base of 20 layouts.

Version: 1.1.0 - Added semantic keyword-to-layout mapping (baoyu-infographic pattern)
"""

__version__ = "1.1.0"

import json
import sys
import argparse
from typing import Dict, List, Optional

# Complete layout database with all 20 layouts
LAYOUT_DB = [
    # I Series (4 layouts) - Impact/Emotional
    {
        "id": "I-01",
        "series": "I",
        "name": "单数字超大屏",
        "chrome": "minimal",
        "structure": {"columns": 1, "rows": 1, "col_system": "FULL"},
        "features": {
            "has_chart": False,
            "has_kpi": True,
            "has_image": False,
            "has_timeline": False,
            "has_dark_bg": False,
            "has_comparison": False,
            "is_centered": False
        },
        "capacity": {
            "min_text": 20,
            "max_text": 100,
            "min_cards": 0,
            "max_cards": 0,
            "min_bullets": 0,
            "max_bullets": 2,
            "kpi_count": 1
        },
        "visual_weight": "light",
        "rhythm_position": "impact",
        "emotion": "emotional",
        "density_range": [20, 35],
        "best_for": ["hero_stat", "shock_number", "key_metric"]
    },
    {
        "id": "I-02",
        "series": "I",
        "name": "深色宣言页",
        "chrome": "minimal",
        "structure": {"columns": 1, "rows": 1, "col_system": "FULL"},
        "features": {
            "has_chart": False,
            "has_kpi": False,
            "has_image": False,
            "has_timeline": False,
            "has_dark_bg": True,
            "has_comparison": False,
            "is_centered": True
        },
        "capacity": {
            "min_text": 30,
            "max_text": 150,
            "min_cards": 0,
            "max_cards": 0,
            "min_bullets": 0,
            "max_bullets": 3,
            "kpi_count": 0
        },
        "visual_weight": "light",
        "rhythm_position": "impact",
        "emotion": "emotional",
        "density_range": [25, 40],
        "best_for": ["bold_statement", "manifesto", "vision"]
    },
    {
        "id": "I-03",
        "series": "I",
        "name": "反差双栏",
        "chrome": "minimal",
        "structure": {"columns": 2, "rows": 1, "col_system": "HALF"},
        "features": {
            "has_chart": False,
            "has_kpi": True,
            "has_image": False,
            "has_timeline": False,
            "has_dark_bg": False,
            "has_comparison": True,
            "is_centered": False
        },
        "capacity": {
            "min_text": 60,
            "max_text": 200,
            "min_cards": 0,
            "max_cards": 2,
            "min_bullets": 2,
            "max_bullets": 6,
            "kpi_count": 2
        },
        "visual_weight": "medium",
        "rhythm_position": "evidence",
        "emotion": "tension",
        "density_range": [40, 55],
        "best_for": ["before_after", "current_vs_target", "contrast"]
    },
    {
        "id": "I-04",
        "series": "I",
        "name": "数据冲击",
        "chrome": "minimal",
        "structure": {"columns": 2, "rows": 1, "col_system": "30-70"},
        "features": {
            "has_chart": False,
            "has_kpi": True,
            "has_image": False,
            "has_timeline": False,
            "has_dark_bg": False,
            "has_comparison": False,
            "is_centered": False
        },
        "capacity": {
            "min_text": 80,
            "max_text": 250,
            "min_cards": 0,
            "max_cards": 0,
            "min_bullets": 3,
            "max_bullets": 8,
            "kpi_count": 1
        },
        "visual_weight": "medium",
        "rhythm_position": "impact",
        "emotion": "emotional",
        "density_range": [45, 60],
        "best_for": ["big_number_with_reasons", "data_story", "evidence_backed"]
    },

    # S Series (6 layouts) - Structural/Evidence
    {
        "id": "S-01",
        "series": "S",
        "name": "三栏并列",
        "chrome": "standard",
        "structure": {"columns": 3, "rows": 1, "col_system": "THREE-EQ"},
        "features": {
            "has_chart": False,
            "has_kpi": False,
            "has_image": False,
            "has_timeline": False,
            "has_dark_bg": False,
            "has_comparison": False,
            "is_centered": False
        },
        "capacity": {
            "min_text": 80,
            "max_text": 300,
            "min_cards": 3,
            "max_cards": 3,
            "min_bullets": 6,
            "max_bullets": 12,
            "kpi_count": 0
        },
        "visual_weight": "medium",
        "rhythm_position": "evidence",
        "emotion": "rational",
        "density_range": [65, 80],
        "best_for": ["parallel_points", "comparison_3way", "framework_3parts"]
    },
    {
        "id": "S-02",
        "series": "S",
        "name": "2x2矩阵",
        "chrome": "standard",
        "structure": {"columns": 2, "rows": 2, "col_system": "GRID-2x2"},
        "features": {
            "has_chart": False,
            "has_kpi": False,
            "has_image": False,
            "has_timeline": False,
            "has_dark_bg": False,
            "has_comparison": False,
            "is_centered": False
        },
        "capacity": {
            "min_text": 100,
            "max_text": 350,
            "min_cards": 4,
            "max_cards": 4,
            "min_bullets": 8,
            "max_bullets": 16,
            "kpi_count": 0
        },
        "visual_weight": "medium",
        "rhythm_position": "evidence",
        "emotion": "rational",
        "density_range": [60, 75],
        "best_for": ["quadrant_analysis", "matrix_classification", "2x2_framework"]
    },
    {
        "id": "S-03",
        "series": "S",
        "name": "时间轴",
        "chrome": "standard",
        "structure": {"columns": 1, "rows": 1, "col_system": "TIMELINE"},
        "features": {
            "has_chart": False,
            "has_kpi": False,
            "has_image": False,
            "has_timeline": True,
            "has_dark_bg": False,
            "has_comparison": False,
            "is_centered": False
        },
        "capacity": {
            "min_text": 60,
            "max_text": 250,
            "min_cards": 3,
            "max_cards": 5,
            "min_bullets": 3,
            "max_bullets": 10,
            "kpi_count": 0
        },
        "visual_weight": "light",
        "rhythm_position": "evidence",
        "emotion": "transition",
        "density_range": [50, 65],
        "best_for": ["timeline", "evolution", "milestones", "history"]
    },
    {
        "id": "S-04",
        "series": "S",
        "name": "HERO-3",
        "chrome": "standard",
        "structure": {"columns": 3, "rows": 2, "col_system": "HERO-3COL", "note": "1-hero + 3-support"},
        "features": {
            "has_chart": False,
            "has_kpi": False,
            "has_image": False,
            "has_timeline": False,
            "has_dark_bg": False,
            "has_comparison": False,
            "is_centered": False
        },
        "capacity": {
            "min_text": 120,
            "max_text": 400,
            "min_cards": 4,
            "max_cards": 4,
            "min_bullets": 6,
            "max_bullets": 15,
            "kpi_count": 0
        },
        "visual_weight": "heavy",
        "rhythm_position": "evidence",
        "emotion": "rational",
        "density_range": [70, 85],
        "best_for": ["conclusion_with_support", "main_point_details", "hero_with_evidence"]
    },
    {
        "id": "S-05",
        "series": "S",
        "name": "VS对照",
        "chrome": "standard",
        "structure": {"columns": 2, "rows": 1, "col_system": "VS"},
        "features": {
            "has_chart": False,
            "has_kpi": False,
            "has_image": False,
            "has_timeline": False,
            "has_dark_bg": False,
            "has_comparison": True,
            "is_centered": False
        },
        "capacity": {
            "min_text": 80,
            "max_text": 300,
            "min_cards": 2,
            "max_cards": 2,
            "min_bullets": 6,
            "max_bullets": 12,
            "kpi_count": 0
        },
        "visual_weight": "medium",
        "rhythm_position": "evidence",
        "emotion": "tension",
        "density_range": [60, 75],
        "best_for": ["comparison_2way", "pros_cons", "alternatives", "vs"]
    },
    {
        "id": "S-06",
        "series": "S",
        "name": "KPI看板",
        "chrome": "standard",
        "structure": {"columns": 3, "rows": 2, "col_system": "GRID-3x2"},
        "features": {
            "has_chart": False,
            "has_kpi": True,
            "has_image": False,
            "has_timeline": False,
            "has_dark_bg": False,
            "has_comparison": False,
            "is_centered": False
        },
        "capacity": {
            "min_text": 100,
            "max_text": 350,
            "min_cards": 6,
            "max_cards": 6,
            "min_bullets": 6,
            "max_bullets": 12,
            "kpi_count": 6
        },
        "visual_weight": "medium",
        "rhythm_position": "evidence",
        "emotion": "rational",
        "density_range": [55, 70],
        "best_for": ["dashboard", "multi_metric", "scorecard", "kpi_overview"]
    },

    # E Series (3 layouts) - Explanatory
    {
        "id": "E-01",
        "series": "E",
        "name": "左图右文",
        "chrome": "standard",
        "structure": {"columns": 2, "rows": 1, "col_system": "55-45"},
        "features": {
            "has_chart": False,
            "has_kpi": False,
            "has_image": True,
            "has_timeline": False,
            "has_dark_bg": False,
            "has_comparison": False,
            "is_centered": False
        },
        "capacity": {
            "min_text": 80,
            "max_text": 300,
            "min_cards": 0,
            "max_cards": 1,
            "min_bullets": 4,
            "max_bullets": 10,
            "kpi_count": 0
        },
        "visual_weight": "medium",
        "rhythm_position": "evidence",
        "emotion": "rational",
        "density_range": [60, 75],
        "best_for": ["case_study", "illustration_explanation", "visual_example"]
    },
    {
        "id": "E-02",
        "series": "E",
        "name": "流程示意图",
        "chrome": "standard",
        "structure": {"columns": 4, "rows": 1, "col_system": "FLOW"},
        "features": {
            "has_chart": False,
            "has_kpi": False,
            "has_image": False,
            "has_timeline": False,
            "has_dark_bg": False,
            "has_comparison": False,
            "is_centered": False
        },
        "capacity": {
            "min_text": 60,
            "max_text": 200,
            "min_cards": 4,
            "max_cards": 4,
            "min_bullets": 4,
            "max_bullets": 8,
            "kpi_count": 0
        },
        "visual_weight": "light",
        "rhythm_position": "evidence",
        "emotion": "rational",
        "density_range": [40, 55],
        "best_for": ["process_flow", "methodology", "steps", "workflow"]
    },
    {
        "id": "E-03",
        "series": "E",
        "name": "层次架构图",
        "chrome": "standard",
        "structure": {"columns": 1, "rows": 1, "col_system": "LAYERS"},
        "features": {
            "has_chart": False,
            "has_kpi": False,
            "has_image": False,
            "has_timeline": False,
            "has_dark_bg": False,
            "has_comparison": False,
            "is_centered": False
        },
        "capacity": {
            "min_text": 50,
            "max_text": 180,
            "min_cards": 3,
            "max_cards": 5,
            "min_bullets": 3,
            "max_bullets": 8,
            "kpi_count": 0
        },
        "visual_weight": "light",
        "rhythm_position": "evidence",
        "emotion": "rational",
        "density_range": [35, 50],
        "best_for": ["hierarchy", "architecture", "layers", "structure"]
    },

    # V Series (3 layouts) - Visual/Charts
    {
        "id": "V-01",
        "series": "V",
        "name": "单大图表",
        "chrome": "standard",
        "structure": {"columns": 1, "rows": 1, "col_system": "FULL-CHART"},
        "features": {
            "has_chart": True,
            "has_kpi": False,
            "has_image": False,
            "has_timeline": False,
            "has_dark_bg": False,
            "has_comparison": False,
            "is_centered": False
        },
        "capacity": {
            "min_text": 20,
            "max_text": 100,
            "min_cards": 0,
            "max_cards": 0,
            "min_bullets": 0,
            "max_bullets": 3,
            "kpi_count": 0
        },
        "visual_weight": "heavy",
        "rhythm_position": "evidence",
        "emotion": "rational",
        "density_range": [70, 85],
        "best_for": ["data_visualization", "trend_analysis", "chart_focus"]
    },
    {
        "id": "V-02",
        "series": "V",
        "name": "图表+洞察",
        "chrome": "standard",
        "structure": {"columns": 2, "rows": 1, "col_system": "60-40"},
        "features": {
            "has_chart": True,
            "has_kpi": False,
            "has_image": False,
            "has_timeline": False,
            "has_dark_bg": False,
            "has_comparison": False,
            "is_centered": False
        },
        "capacity": {
            "min_text": 80,
            "max_text": 280,
            "min_cards": 0,
            "max_cards": 1,
            "min_bullets": 3,
            "max_bullets": 8,
            "kpi_count": 0
        },
        "visual_weight": "heavy",
        "rhythm_position": "evidence",
        "emotion": "rational",
        "density_range": [65, 80],
        "best_for": ["chart_with_insights", "data_story", "analysis"]
    },
    {
        "id": "V-03",
        "series": "V",
        "name": "双图对比",
        "chrome": "standard",
        "structure": {"columns": 2, "rows": 1, "col_system": "50-50"},
        "features": {
            "has_chart": True,
            "has_kpi": False,
            "has_image": False,
            "has_timeline": False,
            "has_dark_bg": False,
            "has_comparison": True,
            "is_centered": False
        },
        "capacity": {
            "min_text": 60,
            "max_text": 200,
            "min_cards": 0,
            "max_cards": 0,
            "min_bullets": 2,
            "max_bullets": 6,
            "kpi_count": 0
        },
        "visual_weight": "heavy",
        "rhythm_position": "evidence",
        "emotion": "tension",
        "density_range": [70, 85],
        "best_for": ["chart_comparison", "before_after_data", "dual_chart"]
    },

    # T Series (2 layouts) - Transition
    {
        "id": "T-01",
        "series": "T",
        "name": "章节承接页",
        "chrome": "minimal",
        "structure": {"columns": 1, "rows": 1, "col_system": "FULL"},
        "features": {
            "has_chart": False,
            "has_kpi": False,
            "has_image": False,
            "has_timeline": False,
            "has_dark_bg": True,
            "has_comparison": False,
            "is_centered": True
        },
        "capacity": {
            "min_text": 20,
            "max_text": 80,
            "min_cards": 0,
            "max_cards": 0,
            "min_bullets": 0,
            "max_bullets": 2,
            "kpi_count": 0
        },
        "visual_weight": "light",
        "rhythm_position": "transition",
        "emotion": "transition",
        "density_range": [20, 35],
        "best_for": ["chapter_divider", "section_break", "transition"]
    },
    {
        "id": "T-02",
        "series": "T",
        "name": "白底宣言",
        "chrome": "minimal",
        "structure": {"columns": 1, "rows": 1, "col_system": "FULL"},
        "features": {
            "has_chart": False,
            "has_kpi": False,
            "has_image": False,
            "has_timeline": False,
            "has_dark_bg": False,
            "has_comparison": False,
            "is_centered": True
        },
        "capacity": {
            "min_text": 30,
            "max_text": 120,
            "min_cards": 0,
            "max_cards": 0,
            "min_bullets": 0,
            "max_bullets": 2,
            "kpi_count": 0
        },
        "visual_weight": "light",
        "rhythm_position": "transition",
        "emotion": "emotional",
        "density_range": [20, 35],
        "best_for": ["quote", "declaration", "key_insight", "takeaway"]
    },

    # SPC Series (2 layouts) - Special
    {
        "id": "SPC-01",
        "series": "SPC",
        "name": "封面页",
        "chrome": "none",
        "structure": {"columns": 1, "rows": 1, "col_system": "FULL"},
        "features": {
            "has_chart": False,
            "has_kpi": False,
            "has_image": True,
            "has_timeline": False,
            "has_dark_bg": True,
            "has_comparison": False,
            "is_centered": True
        },
        "capacity": {
            "min_text": 30,
            "max_text": 150,
            "min_cards": 0,
            "max_cards": 0,
            "min_bullets": 0,
            "max_bullets": 3,
            "kpi_count": 0
        },
        "visual_weight": "light",
        "rhythm_position": "opening",
        "emotion": "emotional",
        "density_range": [30, 40],
        "best_for": ["cover", "title_page", "opening"]
    },
    {
        "id": "SPC-02",
        "series": "SPC",
        "name": "封底页",
        "chrome": "none",
        "structure": {"columns": 1, "rows": 1, "col_system": "FULL"},
        "features": {
            "has_chart": False,
            "has_kpi": False,
            "has_image": True,
            "has_timeline": False,
            "has_dark_bg": True,
            "has_comparison": False,
            "is_centered": True
        },
        "capacity": {
            "min_text": 20,
            "max_text": 100,
            "min_cards": 0,
            "max_cards": 0,
            "min_bullets": 0,
            "max_bullets": 2,
            "kpi_count": 0
        },
        "visual_weight": "light",
        "rhythm_position": "closing",
        "emotion": "emotional",
        "density_range": [25, 35],
        "best_for": ["closing", "contact_page", "thank_you"]
    }
]


# Semantic keyword -> layout mapping (baoyu-infographic pattern)
# Keywords trigger direct layout suggestions based on content semantics.
# Each entry maps a keyword (Chinese or English) to a tuple of
# (layout_id, confidence) where confidence is in [0, 1].
SEMANTIC_KEYWORDS = {
    # ---- Impact / Hero layouts (I series) ----
    # I-01: Single big number / shock stat
    "大数字": ("I-01", 0.9), "震撼数据": ("I-01", 0.9), "核心指标": ("I-01", 0.85),
    "shock number": ("I-01", 0.9), "hero stat": ("I-01", 0.85), "key metric": ("I-01", 0.8),

    # I-02: Declaration / bold statement
    "宣言": ("I-02", 0.9), "断言": ("I-02", 0.85), "核心观点": ("I-02", 0.8),
    "manifesto": ("I-02", 0.9), "bold statement": ("I-02", 0.85), "declaration": ("I-02", 0.8),

    # I-03: Before / After contrast
    "现状vs目标": ("I-03", 0.95), "前后对比": ("I-03", 0.9), "反差": ("I-03", 0.85),
    "before after": ("I-03", 0.9), "current vs target": ("I-03", 0.9), "gap analysis": ("I-03", 0.8),

    # I-04: Data impact with supporting reasons
    "数据冲击": ("I-04", 0.9), "数据+原因": ("I-04", 0.85),
    "data story": ("I-04", 0.85), "number with reasons": ("I-04", 0.8),

    # ---- Structural / Evidence layouts (S series) ----
    # S-01: Three-column parallel
    "三栏": ("S-01", 0.9), "三个要点": ("S-01", 0.8), "并列三点": ("S-01", 0.8),
    "three points": ("S-01", 0.85), "parallel": ("S-01", 0.75),

    # S-02: 2x2 matrix / quadrant
    "矩阵": ("S-02", 0.9), "四象限": ("S-02", 0.95), "2x2": ("S-02", 0.9),
    "quadrant": ("S-02", 0.9), "matrix": ("S-02", 0.85), "BCG": ("S-02", 0.9),
    "SWOT": ("S-02", 0.9), "优先级矩阵": ("S-02", 0.85),

    # S-03: Timeline
    "时间线": ("S-03", 0.95), "发展历程": ("S-03", 0.9), "里程碑": ("S-03", 0.9),
    "演进": ("S-03", 0.8), "阶段": ("S-03", 0.75),
    "timeline": ("S-03", 0.95), "milestones": ("S-03", 0.9), "evolution": ("S-03", 0.85),
    "roadmap": ("S-03", 0.8), "phases": ("S-03", 0.75),

    # S-04: Hero + supporting details
    "结论+支撑": ("S-04", 0.9), "主论点": ("S-04", 0.85),
    "conclusion with support": ("S-04", 0.9), "main point": ("S-04", 0.8),

    # S-05: VS comparison
    "VS": ("S-05", 0.95), "对比": ("S-05", 0.85), "优劣": ("S-05", 0.85),
    "pros cons": ("S-05", 0.9), "versus": ("S-05", 0.9), "comparison": ("S-05", 0.8),
    "alternatives": ("S-05", 0.75), "方案对比": ("S-05", 0.9),

    # S-06: KPI dashboard
    "KPI": ("S-06", 0.95), "看板": ("S-06", 0.9), "仪表盘": ("S-06", 0.9),
    "dashboard": ("S-06", 0.9), "scorecard": ("S-06", 0.85), "指标": ("S-06", 0.75),
    "多指标": ("S-06", 0.9),

    # ---- Explanatory layouts (E series) ----
    # E-01: Case study / illustration
    "案例": ("E-01", 0.8), "案例分析": ("E-01", 0.85), "图解": ("E-01", 0.8),
    "case study": ("E-01", 0.85), "illustration": ("E-01", 0.8),

    # E-02: Process / flow
    "流程": ("E-02", 0.9), "步骤": ("E-02", 0.85), "方法论": ("E-02", 0.8),
    "process": ("E-02", 0.9), "steps": ("E-02", 0.85), "methodology": ("E-02", 0.8),
    "workflow": ("E-02", 0.85), "pipeline": ("E-02", 0.8),

    # E-03: Hierarchy / architecture
    "层次": ("E-03", 0.9), "架构": ("E-03", 0.85), "层级": ("E-03", 0.9),
    "hierarchy": ("E-03", 0.9), "architecture": ("E-03", 0.85), "layers": ("E-03", 0.85),
    "stack": ("E-03", 0.75),

    # ---- Visual / Chart layouts (V series) ----
    # V-01: Single large chart
    "图表": ("V-01", 0.8), "数据可视化": ("V-01", 0.9), "趋势图": ("V-01", 0.85),
    "chart": ("V-01", 0.8), "data visualization": ("V-01", 0.9), "trend": ("V-01", 0.8),

    # V-02: Chart + insights
    "数据洞察": ("V-02", 0.9), "图表+分析": ("V-02", 0.85),
    "chart insights": ("V-02", 0.9), "chart analysis": ("V-02", 0.8),

    # V-03: Dual chart comparison
    "双图对比": ("V-03", 0.95), "数据对比": ("V-03", 0.85),
    "chart comparison": ("V-03", 0.9), "before after data": ("V-03", 0.85),

    # ---- Transition layouts (T series) ----
    # T-01: Section break / chapter divider
    "章节": ("T-01", 0.9), "过渡": ("T-01", 0.85), "承接": ("T-01", 0.85),
    "chapter": ("T-01", 0.9), "section break": ("T-01", 0.85), "transition": ("T-01", 0.8),

    # T-02: Quote / declaration
    "金句": ("T-02", 0.9), "引用": ("T-02", 0.85), "格言": ("T-02", 0.85),
    "quote": ("T-02", 0.9), "key insight": ("T-02", 0.8),

    # ---- Special layouts (SPC series) ----
    # SPC-01: Cover page
    "封面": ("SPC-01", 0.95), "标题页": ("SPC-01", 0.9),
    "cover": ("SPC-01", 0.95), "title page": ("SPC-01", 0.9),

    # SPC-02: Closing page
    "封底": ("SPC-02", 0.95), "结束页": ("SPC-02", 0.9),
    "closing": ("SPC-02", 0.95), "contact": ("SPC-02", 0.85),
}


def match_by_keywords(text: str, top_k: int = 3) -> list:
    """Match layouts by scanning text for semantic keywords.

    Scans the input text for Chinese/English keywords defined in
    SEMANTIC_KEYWORDS.  When multiple keywords map to the same layout
    the highest confidence score is kept.  Results are returned sorted
    by confidence (descending).

    Args:
        text: The slide content text (title + bullets + any description).
        top_k: Maximum number of results to return.

    Returns:
        list of dicts, each containing:
            layout_id  - matched layout ID (str)
            keyword    - the keyword that triggered the match (str)
            confidence - confidence score in [0, 1] (float)
            layout     - full layout descriptor from LAYOUT_DB (dict)
    """
    text_lower = text.lower()
    # Aggregate best keyword per layout_id
    best_per_layout: Dict[str, dict] = {}

    for keyword, (layout_id, confidence) in SEMANTIC_KEYWORDS.items():
        # Case-insensitive match for English keywords;
        # Chinese keywords match as-is (already case-insensitive).
        if keyword.lower() in text_lower:
            existing = best_per_layout.get(layout_id)
            if existing is None or confidence > existing["confidence"]:
                best_per_layout[layout_id] = {
                    "layout_id": layout_id,
                    "keyword": keyword,
                    "confidence": confidence,
                }

    # Attach full layout descriptors
    results = []
    for entry in best_per_layout.values():
        layout = get_layout_descriptor(entry["layout_id"])
        if layout:
            entry["layout"] = layout
            results.append(entry)

    # Sort by confidence descending, then by layout_id for stability
    results.sort(key=lambda x: (-x["confidence"], x["layout_id"]))
    return results[:top_k]


def extract_features(slide_content: Dict) -> Dict:
    """
    Extract content features from a slide card/Ghost Deck entry.

    Args:
        slide_content: Dictionary with slide content including title, bullets,
                      cards, kpi, chart, narrative_function, emotion, position info

    Returns:
        Feature vector dict for matching
    """
    features = {
        "has_chart": False,
        "has_kpi": False,
        "has_image": False,
        "has_timeline": False,
        "has_comparison": False,
        "is_centered": False,
        "has_dark_bg": False,
        "text_length": 0,
        "card_count": 0,
        "bullet_count": 0,
        "kpi_count": 0,
        "narrative_function": "evidence",
        "emotion": "rational",
        "position_ratio": 0.5,
        "visual_weight_preference": "medium"
    }

    # Extract text length
    text_parts = []
    if slide_content.get("title"):
        text_parts.append(slide_content["title"])
    if slide_content.get("subtitle"):
        text_parts.append(slide_content["subtitle"])
    if slide_content.get("bullets"):
        text_parts.extend(slide_content["bullets"])
        features["bullet_count"] = len(slide_content["bullets"])
    if slide_content.get("cards"):
        features["card_count"] = len(slide_content["cards"])
        for card in slide_content["cards"]:
            if card.get("title"):
                text_parts.append(card["title"])
            if card.get("body"):
                text_parts.append(card["body"])

    features["text_length"] = sum(len(str(t)) for t in text_parts)

    # Extract KPI
    if slide_content.get("kpi"):
        features["has_kpi"] = True
        features["kpi_count"] = 1
    elif slide_content.get("kpis"):
        features["has_kpi"] = True
        features["kpi_count"] = len(slide_content["kpis"])

    # Extract chart
    if slide_content.get("chart"):
        features["has_chart"] = True

    # Extract image
    if slide_content.get("image"):
        features["has_image"] = True

    # Extract timeline
    if slide_content.get("timeline"):
        features["has_timeline"] = True

    # Extract comparison
    if slide_content.get("comparison") or "vs" in str(slide_content.get("title", "")).lower():
        features["has_comparison"] = True

    # Narrative function and emotion
    features["narrative_function"] = slide_content.get("narrative_function", "evidence")
    features["emotion"] = slide_content.get("emotion", "rational")

    # Position ratio
    if slide_content.get("position_in_deck") and slide_content.get("total_pages"):
        features["position_ratio"] = slide_content["position_in_deck"] / slide_content["total_pages"]

    # Visual weight preference (heuristic based on content density)
    if features["text_length"] < 100:
        features["visual_weight_preference"] = "light"
    elif features["text_length"] > 300:
        features["visual_weight_preference"] = "heavy"
    else:
        features["visual_weight_preference"] = "medium"

    # Semantic keyword matching (baoyu-infographic pattern)
    # Combine all text parts into a single string for keyword scanning
    combined_text = " ".join(str(t) for t in text_parts)
    features["keyword_matches"] = match_by_keywords(combined_text, top_k=5)

    return features


def score_match(content_features: Dict, layout: Dict) -> float:
    """
    Score how well a layout matches content features. 0-100 base scale,
    with up to 15 bonus points from semantic keyword matching (max 115).

    Scoring dimensions:
    - Feature match (30 pts): has_chart, has_kpi, has_image, has_timeline, has_comparison
    - Capacity fit (25 pts): text length, card count, bullet count vs ranges
    - Rhythm fit (20 pts): narrative_function matches rhythm_position
    - Emotion fit (15 pts): emotion matches layout emotion
    - Density preference (10 pts): visual_weight alignment
    - Keyword bonus (up to 15 pts): additive bonus from SEMANTIC_KEYWORDS matches

    Returns:
        0-115 score (100 base + 15 keyword bonus)
    """
    score = 0.0
    layout_features = layout["features"]
    layout_capacity = layout["capacity"]

    # Feature match (30 pts)
    feature_matches = 0
    feature_checks = [
        ("has_chart", content_features.get("has_chart", False)),
        ("has_kpi", content_features.get("has_kpi", False)),
        ("has_image", content_features.get("has_image", False)),
        ("has_timeline", content_features.get("has_timeline", False)),
        ("has_comparison", content_features.get("has_comparison", False))
    ]

    for feat_name, feat_value in feature_checks:
        if layout_features.get(feat_name) == feat_value:
            feature_matches += 1

    # Bonus for exact matches on important features
    if content_features.get("has_chart") and layout_features.get("has_chart"):
        feature_matches += 1
    if content_features.get("has_kpi") and layout_features.get("has_kpi"):
        feature_matches += 1

    score += min(30, (feature_matches / 7) * 30)

    # Capacity fit (25 pts)
    capacity_score = 0

    # Text length fit
    text_len = content_features.get("text_length", 0)
    min_text = layout_capacity.get("min_text", 0)
    max_text = layout_capacity.get("max_text", 1000)

    if min_text <= text_len <= max_text:
        capacity_score += 10
    elif text_len < min_text:
        capacity_score += max(0, 10 - ((min_text - text_len) / min_text) * 10)
    else:
        capacity_score += max(0, 10 - ((text_len - max_text) / max_text) * 10)

    # Card count fit
    card_count = content_features.get("card_count", 0)
    min_cards = layout_capacity.get("min_cards", 0)
    max_cards = layout_capacity.get("max_cards", 0)

    if min_cards <= card_count <= max_cards:
        capacity_score += 8
    elif card_count == 0 and min_cards == 0:
        capacity_score += 8
    else:
        capacity_score += max(0, 8 - abs(card_count - (min_cards + max_cards) / 2))

    # Bullet count fit
    bullet_count = content_features.get("bullet_count", 0)
    min_bullets = layout_capacity.get("min_bullets", 0)
    max_bullets = layout_capacity.get("max_bullets", 20)

    if min_bullets <= bullet_count <= max_bullets:
        capacity_score += 7
    elif bullet_count == 0 and min_bullets == 0:
        capacity_score += 7
    else:
        capacity_score += max(0, 7 - abs(bullet_count - (min_bullets + max_bullets) / 2) * 0.5)

    score += min(25, capacity_score)

    # Rhythm fit (20 pts)
    narrative_func = content_features.get("narrative_function", "evidence")
    rhythm_pos = layout["rhythm_position"]

    rhythm_mapping = {
        "opening": ["opening"],
        "evidence": ["evidence"],
        "impact": ["impact"],
        "transition": ["transition"],
        "closing": ["closing"]
    }

    if narrative_func in rhythm_mapping:
        if rhythm_pos in rhythm_mapping[narrative_func]:
            score += 20
        elif rhythm_pos == "evidence" and narrative_func in ["evidence", "impact"]:
            score += 12
        elif rhythm_pos == "transition" and narrative_func in ["transition", "closing"]:
            score += 10
        else:
            score += 5
    else:
        score += 5

    # Emotion fit (15 pts)
    content_emotion = content_features.get("emotion", "rational")
    layout_emotion = layout["emotion"]

    if content_emotion == layout_emotion:
        score += 15
    elif content_emotion == "rational" and layout_emotion in ["rational", "transition"]:
        score += 10
    elif content_emotion == "emotional" and layout_emotion in ["emotional", "transition"]:
        score += 10
    elif content_emotion == "tension" and layout_emotion == "tension":
        score += 15
    elif content_emotion == "transition" and layout_emotion in ["transition", "rational"]:
        score += 10
    else:
        score += 3

    # Density preference (10 pts)
    weight_pref = content_features.get("visual_weight_preference", "medium")
    layout_weight = layout["visual_weight"]

    weight_mapping = {"light": 1, "medium": 2, "heavy": 3}
    weight_diff = abs(weight_mapping.get(weight_pref, 2) - weight_mapping.get(layout_weight, 2))

    if weight_diff == 0:
        score += 10
    elif weight_diff == 1:
        score += 6
    else:
        score += 2

    # Semantic keyword bonus (up to 15 pts) -- additive to the 5-dimension
    # base score.  If the layout ID appears in keyword_matches, award bonus
    # points proportional to the confidence score (max 15 pts at confidence=1).
    keyword_matches = content_features.get("keyword_matches", [])
    if keyword_matches:
        for km in keyword_matches:
            if km.get("layout_id") == layout["id"]:
                keyword_bonus = km.get("confidence", 0.0) * 15.0
                score += keyword_bonus
                break  # Only apply the best match for this layout

    return min(115, max(0, score))


def retrieve_layout(content_features: Dict, top_k: int = 3,
                    exclude_ids: Optional[List[str]] = None,
                    context: Optional[Dict] = None) -> List[Dict]:
    """
    Retrieve top-K best matching layouts.

    Args:
        content_features: Feature dict from extract_features()
        top_k: Number of results to return
        exclude_ids: Layout IDs to exclude (e.g., already used on adjacent pages)
        context: Context dict with prev_layout, next_layout for rhythm awareness

    Returns:
        List of dicts with layout, score, and reasons
    """
    if exclude_ids is None:
        exclude_ids = []

    candidates = []

    for layout in LAYOUT_DB:
        if layout["id"] in exclude_ids:
            continue

        base_score = score_match(content_features, layout)
        reasons = []

        # Apply context-aware re-ranking
        if context:
            prev_layout = context.get("prev_layout")
            next_layout = context.get("next_layout")

            # Monotony avoidance: same layout on consecutive pages
            if prev_layout == layout["id"]:
                base_score -= 15
                reasons.append("Penalty: same as previous layout")
            if next_layout == layout["id"]:
                base_score -= 15
                reasons.append("Penalty: same as next layout")

            # Same series on consecutive pages
            if prev_layout:
                for prev_l in LAYOUT_DB:
                    if prev_l["id"] == prev_layout and prev_l["series"] == layout["series"]:
                        base_score -= 10
                        reasons.append(f"Penalty: same series ({layout['series']}) as previous")
                        break

            # T-series bonus for transition positions
            if layout["series"] == "T" and content_features.get("narrative_function") == "transition":
                base_score += 10
                reasons.append("Bonus: T-series for transition")

            # SPC layouts forced for page 1 and last page.
            # Only apply when both position and total_pages are explicitly
            # positive (> 0) to avoid false matches on default-zero values.
            position = content_features.get("position_in_deck", 0)
            total_pages = content_features.get("total_pages", 0)

            if position > 0 and total_pages > 0:
                if position == 1 and layout["id"] == "SPC-01":
                    base_score += 50
                    reasons.append("Forced: cover page")
                elif position == total_pages and layout["id"] == "SPC-02":
                    base_score += 50
                    reasons.append("Forced: closing page")

            # V-series bonus for evidence
            if layout["series"] == "V" and content_features.get("narrative_function") == "evidence":
                base_score += 5
                reasons.append("Bonus: V-series for evidence")

        # Add positive reasons
        if not reasons:
            if layout["series"] in ["I"] and content_features.get("emotion") == "emotional":
                reasons.append("Strong match: emotional impact layout")
            elif layout["series"] in ["V"] and content_features.get("has_chart"):
                reasons.append("Strong match: chart-optimized layout")
            elif layout["series"] in ["S"] and content_features.get("card_count", 0) > 0:
                reasons.append("Strong match: structural layout for cards")

        # Always surface keyword-match reasons when present
        for km in content_features.get("keyword_matches", []):
            if km.get("layout_id") == layout["id"]:
                reasons.append(
                    f"Keyword match: \"{km['keyword']}\" "
                    f"(confidence {km['confidence']:.0%})"
                )
                break

        candidates.append({
            "layout": layout,
            "score": base_score,
            "reasons": reasons
        })

    # Sort by score descending
    candidates.sort(key=lambda x: x["score"], reverse=True)

    return candidates[:top_k]


def get_layout_descriptor(layout_id: str) -> Optional[Dict]:
    """
    Get full descriptor for a specific layout by ID.

    Args:
        layout_id: Layout ID (e.g., "I-01", "S-01")

    Returns:
        Layout descriptor dict or None if not found
    """
    for layout in LAYOUT_DB:
        if layout["id"] == layout_id:
            return layout
    return None


def list_layouts(series: Optional[str] = None,
                 feature: Optional[str] = None) -> List[Dict]:
    """
    List layouts, optionally filtered by series or feature.

    Args:
        series: Filter by series (e.g., "I", "S", "E", "V", "T", "SPC")
        feature: Filter by feature (e.g., "has_chart", "has_kpi")

    Returns:
        List of layout descriptors
    """
    results = LAYOUT_DB

    if series:
        results = [l for l in results if l["series"] == series]

    if feature:
        results = [l for l in results if l["features"].get(feature, False)]

    return results


def suggest_sequence(deck_outline: List[Dict]) -> List[Dict]:
    """
    Given a full deck outline, suggest a layout sequence that optimizes
    rhythm, variety, and content fit across all pages.

    Args:
        deck_outline: List of dicts with page, content_features, narrative_function

    Returns:
        List of dicts with page, layout_id, score, reason
    """
    sequence = []
    prev_layout_id = None
    series_count = {}

    total_pages = len(deck_outline)

    for page_info in deck_outline:
        page_num = page_info.get("page", len(sequence) + 1)
        content_features = page_info.get("content_features", {}).copy()
        narrative_func = page_info.get("narrative_function", "evidence")
        content_features["narrative_function"] = narrative_func

        # Inject position info for context-aware scoring
        content_features["position_in_deck"] = page_num
        content_features["total_pages"] = total_pages

        # Force SPC-01 for page 1
        if page_num == 1:
            layout = get_layout_descriptor("SPC-01")
            sequence.append({
                "page": page_num,
                "layout_id": "SPC-01",
                "score": 100,
                "reason": "Cover page (forced)"
            })
            prev_layout_id = "SPC-01"
            series_count["SPC"] = 1
            continue

        # Force SPC-02 for last page
        if page_num == total_pages:
            layout = get_layout_descriptor("SPC-02")
            sequence.append({
                "page": page_num,
                "layout_id": "SPC-02",
                "score": 100,
                "reason": "Closing page (forced)"
            })
            prev_layout_id = "SPC-02"
            series_count["SPC"] = series_count.get("SPC", 0) + 1
            continue

        # Build context
        context = {"prev_layout": prev_layout_id}

        # Retrieve best layouts
        candidates = retrieve_layout(content_features, top_k=5, context=context)

        # Apply variety constraint: avoid 3+ same series in a row
        best_candidate = None
        for candidate in candidates:
            layout_series = candidate["layout"]["series"]

            # Check if this would create 3+ same series
            if prev_layout_id:
                prev_layout = get_layout_descriptor(prev_layout_id)
                if prev_layout and prev_layout["series"] == layout_series:
                    count = series_count.get(layout_series, 0)
                    if count >= 2:
                        continue  # Skip this candidate

            best_candidate = candidate
            break

        if not best_candidate and candidates:
            best_candidate = candidates[0]

        if best_candidate:
            layout_id = best_candidate["layout"]["id"]
            layout_series = best_candidate["layout"]["series"]

            sequence.append({
                "page": page_num,
                "layout_id": layout_id,
                "score": best_candidate["score"],
                "reason": "; ".join(best_candidate["reasons"]) if best_candidate["reasons"] else "Best content match"
            })

            prev_layout_id = layout_id
            series_count[layout_series] = series_count.get(layout_series, 0) + 1

            # Reset other series counts
            for s in list(series_count.keys()):
                if s != layout_series:
                    series_count[s] = 0

    return sequence


def print_stats():
    """Print knowledge base statistics."""
    print("=" * 60)
    print("Layout Knowledge Base Statistics")
    print("=" * 60)
    print(f"Total layouts: {len(LAYOUT_DB)}")
    print()

    # Series breakdown
    series_counts = {}
    for layout in LAYOUT_DB:
        series = layout["series"]
        series_counts[series] = series_counts.get(series, 0) + 1

    print("Series breakdown:")
    for series, count in sorted(series_counts.items()):
        print(f"  {series}: {count} layouts")
    print()

    # Feature distribution
    features = ["has_chart", "has_kpi", "has_image", "has_timeline",
                "has_comparison", "has_dark_bg"]
    print("Feature distribution:")
    for feat in features:
        count = sum(1 for l in LAYOUT_DB if l["features"].get(feat, False))
        print(f"  {feat}: {count} layouts")
    print()

    # Visual weight distribution
    weights = {}
    for layout in LAYOUT_DB:
        weight = layout["visual_weight"]
        weights[weight] = weights.get(weight, 0) + 1

    print("Visual weight distribution:")
    for weight, count in sorted(weights.items()):
        print(f"  {weight}: {count} layouts")
    print()

    # Rhythm position distribution
    rhythms = {}
    for layout in LAYOUT_DB:
        rhythm = layout["rhythm_position"]
        rhythms[rhythm] = rhythms.get(rhythm, 0) + 1

    print("Rhythm position distribution:")
    for rhythm, count in sorted(rhythms.items()):
        print(f"  {rhythm}: {count} layouts")
    print()

    # Emotion distribution
    emotions = {}
    for layout in LAYOUT_DB:
        emotion = layout["emotion"]
        emotions[emotion] = emotions.get(emotion, 0) + 1

    print("Emotion distribution:")
    for emotion, count in sorted(emotions.items()):
        print(f"  {emotion}: {count} layouts")
    print("=" * 60)


def run_self_test():
    """Run self-test with sample queries."""
    print("=" * 60)
    print("Running Self-Test")
    print("=" * 60)
    print()

    # Test 1: Retrieve for KPI content
    print("Test 1: KPI content (single metric)")
    kpi_features = {
        "has_chart": False,
        "has_kpi": True,
        "has_image": False,
        "has_timeline": False,
        "has_comparison": False,
        "text_length": 50,
        "card_count": 0,
        "bullet_count": 1,
        "kpi_count": 1,
        "narrative_function": "impact",
        "emotion": "emotional",
        "visual_weight_preference": "light"
    }
    results = retrieve_layout(kpi_features, top_k=3)
    for i, r in enumerate(results, 1):
        print(f"  {i}. {r['layout']['id']} ({r['layout']['name']}): {r['score']:.1f}")
    print()

    # Test 2: Retrieve for chart content
    print("Test 2: Chart content with insights")
    chart_features = {
        "has_chart": True,
        "has_kpi": False,
        "has_image": False,
        "has_timeline": False,
        "has_comparison": False,
        "text_length": 200,
        "card_count": 0,
        "bullet_count": 5,
        "kpi_count": 0,
        "narrative_function": "evidence",
        "emotion": "rational",
        "visual_weight_preference": "heavy"
    }
    results = retrieve_layout(chart_features, top_k=3)
    for i, r in enumerate(results, 1):
        print(f"  {i}. {r['layout']['id']} ({r['layout']['name']}): {r['score']:.1f}")
    print()

    # Test 3: Retrieve for 3-card content
    print("Test 3: 3-card structural content")
    card_features = {
        "has_chart": False,
        "has_kpi": False,
        "has_image": False,
        "has_timeline": False,
        "has_comparison": False,
        "text_length": 250,
        "card_count": 3,
        "bullet_count": 9,
        "kpi_count": 0,
        "narrative_function": "evidence",
        "emotion": "rational",
        "visual_weight_preference": "medium"
    }
    results = retrieve_layout(card_features, top_k=3)
    for i, r in enumerate(results, 1):
        print(f"  {i}. {r['layout']['id']} ({r['layout']['name']}): {r['score']:.1f}")
    print()

    # Test 4: Retrieve for timeline content
    print("Test 4: Timeline content")
    timeline_features = {
        "has_chart": False,
        "has_kpi": False,
        "has_image": False,
        "has_timeline": True,
        "has_comparison": False,
        "text_length": 150,
        "card_count": 4,
        "bullet_count": 4,
        "kpi_count": 0,
        "narrative_function": "evidence",
        "emotion": "transition",
        "visual_weight_preference": "light"
    }
    results = retrieve_layout(timeline_features, top_k=3)
    for i, r in enumerate(results, 1):
        print(f"  {i}. {r['layout']['id']} ({r['layout']['name']}): {r['score']:.1f}")
    print()

    # Test 5: Retrieve for comparison content
    print("Test 5: Comparison content (VS)")
    vs_features = {
        "has_chart": False,
        "has_kpi": False,
        "has_image": False,
        "has_timeline": False,
        "has_comparison": True,
        "text_length": 180,
        "card_count": 2,
        "bullet_count": 8,
        "kpi_count": 0,
        "narrative_function": "evidence",
        "emotion": "tension",
        "visual_weight_preference": "medium"
    }
    results = retrieve_layout(vs_features, top_k=3)
    for i, r in enumerate(results, 1):
        print(f"  {i}. {r['layout']['id']} ({r['layout']['name']}): {r['score']:.1f}")
    print()

    # Test 6: Sequence suggestion for 10-page deck
    print("Test 6: Sequence suggestion for 10-page deck")
    deck_outline = [
        {"page": 1, "content_features": {"text_length": 80}, "narrative_function": "opening"},
        {"page": 2, "content_features": {"has_kpi": True, "text_length": 40, "kpi_count": 1}, "narrative_function": "impact"},
        {"page": 3, "content_features": {"card_count": 3, "text_length": 250, "bullet_count": 9}, "narrative_function": "evidence"},
        {"page": 4, "content_features": {"has_chart": True, "text_length": 180}, "narrative_function": "evidence"},
        {"page": 5, "content_features": {"text_length": 60}, "narrative_function": "transition"},
        {"page": 6, "content_features": {"card_count": 4, "text_length": 300, "bullet_count": 8}, "narrative_function": "evidence"},
        {"page": 7, "content_features": {"has_chart": True, "has_comparison": True, "text_length": 150}, "narrative_function": "evidence"},
        {"page": 8, "content_features": {"card_count": 2, "text_length": 200, "bullet_count": 6}, "narrative_function": "evidence"},
        {"page": 9, "content_features": {"text_length": 100, "bullet_count": 3}, "narrative_function": "impact"},
        {"page": 10, "content_features": {"text_length": 50}, "narrative_function": "closing"}
    ]

    sequence = suggest_sequence(deck_outline)
    for item in sequence:
        layout = get_layout_descriptor(item["layout_id"])
        layout_name = layout["name"] if layout else "Unknown"
        print(f"  Page {item['page']:2d}: {item['layout_id']:6s} ({layout_name:12s}) - Score: {item['score']:5.1f} - {item['reason']}")

    print()

    # Test 7: Semantic keyword matching
    print("Test 7: Semantic keyword matching (direct text scan)")
    kw_test_cases = [
        ("四象限分析 SWOT矩阵", "S-02"),
        ("时间线 发展历程 里程碑", "S-03"),
        ("流程步骤 方法论", "E-02"),
        ("KPI dashboard 看板", "S-06"),
        ("封面 标题页", "SPC-01"),
    ]
    for text, expected_id in kw_test_cases:
        kw_results = match_by_keywords(text, top_k=1)
        if kw_results:
            top = kw_results[0]
            status = "PASS" if top["layout_id"] == expected_id else "FAIL"
            print(f"  [{status}] \"{text}\" -> {top['layout_id']} "
                  f"(keyword: \"{top['keyword']}\", "
                  f"confidence: {top['confidence']:.0%})")
        else:
            print(f"  [FAIL] \"{text}\" -> no match (expected {expected_id})")
    print()

    # Test 8: Keyword bonus in scoring pipeline
    print("Test 8: Keyword bonus in extract_features + score_match pipeline")
    slide_with_keywords = {
        "title": "SWOT分析：四象限战略规划",
        "bullets": ["优势分析", "劣势分析", "机会分析", "威胁分析"],
        "card_count": 4,
    }
    features_with_kw = extract_features(slide_with_keywords)
    kw_match_ids = [km["layout_id"] for km in features_with_kw.get("keyword_matches", [])]
    print(f"  Detected keyword matches: {kw_match_ids}")
    s02_layout = get_layout_descriptor("S-02")
    s02_score = score_match(features_with_kw, s02_layout)
    print(f"  S-02 score with keyword bonus: {s02_score:.1f}")
    has_bonus = any(km["layout_id"] == "S-02" for km in features_with_kw.get("keyword_matches", []))
    status = "PASS" if has_bonus and s02_score > 0 else "FAIL"
    print(f"  [{status}] S-02 received keyword bonus")

    print()
    print("=" * 60)
    print("Self-test completed successfully!")
    print("=" * 60)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Layout Knowledge Base Retrieval Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python layout_retriever.py retrieve '{"has_kpi": true, "text_length": 50}' --top-k 3
  python layout_retriever.py list --series S
  python layout_retriever.py describe I-01
  python layout_retriever.py sequence outline.json
  python layout_retriever.py keywords "四象限分析 SWOT矩阵"
  python layout_retriever.py stats
  python layout_retriever.py test
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Retrieve command
    retrieve_parser = subparsers.add_parser("retrieve", help="Retrieve best matching layouts")
    retrieve_parser.add_argument("content_json", help="JSON string or file with content features")
    retrieve_parser.add_argument("--top-k", type=int, default=3, help="Number of results (default: 3)")
    retrieve_parser.add_argument("--exclude", help="Comma-separated layout IDs to exclude")
    retrieve_parser.add_argument("--json", action="store_true", help="Output as JSON")

    # List command
    list_parser = subparsers.add_parser("list", help="List available layouts")
    list_parser.add_argument("--series", help="Filter by series (I, S, E, V, T, SPC)")
    list_parser.add_argument("--feature", help="Filter by feature (has_chart, has_kpi, etc.)")
    list_parser.add_argument("--json", action="store_true", help="Output as JSON")

    # Describe command
    describe_parser = subparsers.add_parser("describe", help="Get full layout descriptor")
    describe_parser.add_argument("layout_id", help="Layout ID (e.g., I-01, S-01)")
    describe_parser.add_argument("--json", action="store_true", help="Output as JSON")

    # Sequence command
    seq_parser = subparsers.add_parser("sequence", help="Suggest layout sequence for deck")
    seq_parser.add_argument("outline_json", help="JSON file with deck outline")
    seq_parser.add_argument("--json", action="store_true", help="Output as JSON")

    # Stats command
    subparsers.add_parser("stats", help="Print knowledge base statistics")

    # Test command
    subparsers.add_parser("test", help="Run self-test")

    # Keywords command (semantic keyword matching)
    kw_parser = subparsers.add_parser(
        "keywords",
        help="Match layouts by semantic keywords in content text",
        description="Scan content text for semantic keywords and return matching layouts.",
    )
    kw_parser.add_argument("text", help="Content text to scan (Chinese/English)")
    kw_parser.add_argument("--top-k", type=int, default=3,
                           help="Number of results to return (default: 3)")
    kw_parser.add_argument("--json", action="store_true", help="Output as JSON")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    if args.command == "retrieve":
        # Parse content JSON
        try:
            if args.content_json.endswith(".json"):
                with open(args.content_json, "r", encoding="utf-8") as f:
                    content_features = json.load(f)
            else:
                content_features = json.loads(args.content_json)
        except Exception as e:
            print(f"Error parsing content JSON: {e}", file=sys.stderr)
            sys.exit(1)

        # Parse exclude list
        exclude_ids = []
        if args.exclude:
            exclude_ids = [x.strip() for x in args.exclude.split(",")]

        # Retrieve layouts
        results = retrieve_layout(content_features, top_k=args.top_k, exclude_ids=exclude_ids)

        # Output results
        if args.json:
            output = [{
                "layout_id": r["layout"]["id"],
                "layout_name": r["layout"]["name"],
                "score": r["score"],
                "reasons": r["reasons"]
            } for r in results]
            print(json.dumps(output, indent=2, ensure_ascii=False))
        else:
            print(f"Top {len(results)} matching layouts:")
            print()
            for i, r in enumerate(results, 1):
                layout = r["layout"]
                print(f"{i}. {layout['id']} - {layout['name']}")
                print(f"   Score: {r['score']:.1f}/115")
                print(f"   Series: {layout['series']}, Weight: {layout['visual_weight']}, "
                      f"Rhythm: {layout['rhythm_position']}, Emotion: {layout['emotion']}")
                if r["reasons"]:
                    print(f"   Reasons: {'; '.join(r['reasons'])}")
                print()

    elif args.command == "list":
        layouts = list_layouts(series=args.series, feature=args.feature)

        if args.json:
            print(json.dumps(layouts, indent=2, ensure_ascii=False))
        else:
            print(f"Found {len(layouts)} layout(s):")
            print()
            for layout in layouts:
                print(f"{layout['id']:6s} - {layout['name']:20s} [{layout['series']}] "
                      f"({layout['visual_weight']}, {layout['rhythm_position']}, {layout['emotion']})")

    elif args.command == "describe":
        layout = get_layout_descriptor(args.layout_id)

        if not layout:
            print(f"Layout '{args.layout_id}' not found.", file=sys.stderr)
            sys.exit(1)

        if args.json:
            print(json.dumps(layout, indent=2, ensure_ascii=False))
        else:
            print(f"Layout: {layout['id']} - {layout['name']}")
            print(f"Series: {layout['series']}")
            print(f"Chrome: {layout['chrome']}")
            print(f"Structure: {layout['structure']}")
            print(f"Features: {layout['features']}")
            print(f"Capacity: {layout['capacity']}")
            print(f"Visual Weight: {layout['visual_weight']}")
            print(f"Rhythm Position: {layout['rhythm_position']}")
            print(f"Emotion: {layout['emotion']}")
            print(f"Density Range: {layout['density_range']}")
            print(f"Best For: {', '.join(layout['best_for'])}")

    elif args.command == "sequence":
        # Parse outline JSON
        try:
            if args.outline_json.endswith(".json"):
                with open(args.outline_json, "r", encoding="utf-8") as f:
                    deck_outline = json.load(f)
            else:
                deck_outline = json.loads(args.outline_json)
        except Exception as e:
            print(f"Error parsing outline JSON: {e}", file=sys.stderr)
            sys.exit(1)

        # Suggest sequence
        sequence = suggest_sequence(deck_outline)

        # Output results
        if args.json:
            print(json.dumps(sequence, indent=2, ensure_ascii=False))
        else:
            print(f"Suggested layout sequence for {len(sequence)} pages:")
            print()
            for item in sequence:
                layout = get_layout_descriptor(item["layout_id"])
                layout_name = layout["name"] if layout else "Unknown"
                print(f"Page {item['page']:2d}: {item['layout_id']:6s} ({layout_name:15s}) "
                      f"- Score: {item['score']:5.1f} - {item['reason']}")

    elif args.command == "stats":
        print_stats()

    elif args.command == "test":
        run_self_test()

    elif args.command == "keywords":
        results = match_by_keywords(args.text, top_k=args.top_k)

        if args.json:
            output = [{
                "layout_id": r["layout_id"],
                "layout_name": r["layout"]["name"],
                "keyword": r["keyword"],
                "confidence": r["confidence"],
            } for r in results]
            print(json.dumps(output, indent=2, ensure_ascii=False))
        else:
            if not results:
                print("No keyword matches found for the given text.")
            else:
                print(f"Keyword matches ({len(results)} result(s)):")
                print()
                for i, r in enumerate(results, 1):
                    layout = r["layout"]
                    print(f"  {i}. {r['layout_id']} - {layout['name']}")
                    print(f"     Keyword:    \"{r['keyword']}\"")
                    print(f"     Confidence: {r['confidence']:.0%}")
                    print(f"     Series:     {layout['series']}, "
                          f"Rhythm: {layout['rhythm_position']}, "
                          f"Emotion: {layout['emotion']}")
                    print()


if __name__ == "__main__":
    main()
