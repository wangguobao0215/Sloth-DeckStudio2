#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
title_quality.py -- Title quality scoring for Ghost Deck slide cards.

Evaluates slide titles on five weighted dimensions and produces a composite
score (0-10) with quality level, per-dimension breakdown, detected issues,
and actionable rewrite suggestions.

Scoring dimensions
------------------
1. Verb/Judgment   (weight 3)   -- opinion verbs, judgment adjectives/verbs
2. Quantification  (weight 2)   -- specific numbers and percentages
3. Vague Penalty   (weight 2)   -- penalises vague labels and AI-slop words
4. Structure       (weight 1.5) -- length and punctuation completeness
5. Conclusion      (weight 1.5) -- conclusion sentence vs. bare topic label

Composite = weighted average, clamped to [0, 10].

Quality levels
--------------
>= 7  excellent   咨询级标题
>= 5  acceptable  基本合格
>= 3  weak        需要改进
<  3  fail        不合格，必须重写

CLI
---
    python title_quality.py score "标题文字"
    python title_quality.py batch ghost-deck.md

Pure stdlib -- no external dependencies.
"""

from __future__ import annotations

import json
import re
import sys
from typing import Any, Dict, List

__all__ = [
    "score_title",
    "batch_score",
    "OPINION_VERBS",
    "JUDGMENT_ADJ",
    "JUDGMENT_VERBS",
    "BANNED_VAGUE",
    "AI_SLOP_WORDS",
    "NUMBER_PATTERNS",
    "WEIGHTS",
    "level_label",
]

# ═══════════════════════════════════════════════════════════════════════
#  Word / pattern lists
# ═══════════════════════════════════════════════════════════════════════

OPINION_VERBS: List[str] = [
    "增长", "下降", "突破", "领先", "超过", "超越", "首次", "翻倍",
    "缩减", "萎缩", "扩大", "缩小", "加速", "放缓", "提升", "降低",
    "占据", "垄断", "渗透", "转型", "升级", "重塑", "颠覆", "逆转",
    "触顶", "探底", "回暖", "承压", "反弹", "领跑", "落后", "追赶",
    "倒逼", "催生", "孵化", "驱动", "引领", "主导", "定义", "重构",
    "改写", "突围", "破局", "翻盘", "起飞", "爆发", "井喷", "滑坡",
    "暴跌", "飙升",
]
# NOTE: 赋能 is excluded -- it is flagged as AI-slop and only scores
# positively when used with a specific, concrete context.

JUDGMENT_ADJ: List[str] = [
    "关键", "核心", "重要", "主要", "显著", "明显", "突出", "严峻",
    "紧迫", "巨大", "有限", "充足", "不足", "可观", "惊人", "意外",
    "罕见", "历史性", "战略性", "结构性", "根本性", "决定性",
]

JUDGMENT_VERBS: List[str] = [
    "证明", "表明", "显示", "揭示", "暴露", "反映",
    "意味着", "标志", "预示", "暗示", "警示",
]

# All verb-like tokens (union, used for conclusion detection)
_ALL_VERBS: List[str] = OPINION_VERBS + JUDGMENT_VERBS

# Vague / banned exact-match titles (case-insensitive for English entries)
BANNED_VAGUE: List[str] = [
    "痛点分析", "市场概况", "产品功能", "客户价值", "技术架构",
    "竞争分析", "总结", "概述", "行业现状", "未来展望",
    "background", "overview", "summary", "introduction",
]

# These are only penalised when they appear as a standalone / very short title
_STANDALONE_VAGUE: List[str] = ["发展趋势", "解决方案"]

# Topic-label prefix markers
_TOPIC_PREFIXES: List[str] = ["关于", "对于"]

# Noun-phrase suffixes that signal a bare topic label (no conclusion)
_NP_SUFFIXES: List[str] = [
    "分析", "概述", "现状", "方案", "架构", "价值",
    "趋势", "展望", "介绍", "背景", "功能",
]

# AI-slop buzzwords -- each occurrence costs -2
AI_SLOP_WORDS: List[str] = [
    "赋能", "颠覆", "生态", "闭环", "最佳实践",
    "全链路", "一站式", "显著", "大幅", "抓手",
    "打法", "拉通", "颗粒度",
]

# Number / quantification regex patterns
NUMBER_PATTERNS: List[str] = [
    r"\d+\.?\d*%",        # percentage: 12.5%
    r"\d+万亿",           # trillions
    r"\d+亿",             # hundred-millions
    r"\d+倍",             # multiples
    r"\d+年",             # years
    r"第\d+",             # ordinal
    r"\d+月",             # months
    r"TOP\d+",            # ranking
    r"\d+/\d+",           # ratio / fraction
]

# Weights for the five dimensions
WEIGHTS: Dict[str, float] = {
    "verb":       3.0,
    "quant":      2.0,
    "vague":      2.0,
    "structure":  1.5,
    "conclusion": 1.5,
}

# Structural punctuation that signals a well-formed title
_STRUCT_PUNCT: str = "，,：:——"


# ═══════════════════════════════════════════════════════════════════════
#  Internal helpers
# ═══════════════════════════════════════════════════════════════════════

def _clamp(value: float, lo: float = 0.0, hi: float = 10.0) -> float:
    """Clamp *value* to [lo, hi]."""
    return max(lo, min(hi, value))


def _contains(title: str, words: List[str]) -> int:
    """Return count of *words* that appear as substrings in *title*."""
    return sum(1 for w in words if w in title)


def _has_any(title: str, words: List[str]) -> bool:
    """Return True if at least one of *words* appears in *title*."""
    return any(w in title for w in words)


# ═══════════════════════════════════════════════════════════════════════
#  Dimension 1 -- Verb / Judgment  (weight 3)
# ═══════════════════════════════════════════════════════════════════════

def _score_verb(title: str) -> Dict[str, Any]:
    """Score the Verb/Judgment dimension.

    Scoring:
        +3 for each opinion verb found (e.g. 增长, 突破, 飙升)
        +2 for each judgment adjective found (e.g. 关键, 历史性)
        +2 for each judgment verb found (e.g. 证明, 表明, 揭示)
        Raw total clamped to [0, 10].
    """
    n_opinion = _contains(title, OPINION_VERBS)
    n_adj     = _contains(title, JUDGMENT_ADJ)
    n_jverb   = _contains(title, JUDGMENT_VERBS)

    raw = n_opinion * 3 + n_adj * 2 + n_jverb * 2
    return {
        "score": _clamp(raw),
        "opinion_count": n_opinion,
        "adj_count": n_adj,
        "judgment_verb_count": n_jverb,
    }


# ═══════════════════════════════════════════════════════════════════════
#  Dimension 2 -- Quantification  (weight 2)
# ═══════════════════════════════════════════════════════════════════════

def _score_quant(title: str) -> Dict[str, Any]:
    """Score the Quantification dimension.

    Scoring:
        +2 per number-pattern match (max +4 from this component)
        +1 bonus if at least one percentage is present
        Raw total clamped to [0, 10].
    """
    total_matches = 0
    has_pct = False

    for pat in NUMBER_PATTERNS:
        matches = re.findall(pat, title)
        total_matches += len(matches)
        if "%" in pat:
            has_pct = has_pct or bool(matches)

    number_pts = min(total_matches * 2, 4)
    pct_bonus  = 1 if has_pct else 0
    return {
        "score": _clamp(number_pts + pct_bonus),
        "number_matches": total_matches,
        "has_percentage": has_pct,
    }


# ═══════════════════════════════════════════════════════════════════════
#  Dimension 3 -- Vague penalty  (weight 2)
# ═══════════════════════════════════════════════════════════════════════

def _score_vague(title: str) -> Dict[str, Any]:
    """Score the Vague dimension (10 minus penalties, clamped).

    Penalties (cumulative):
        -5  Exact / near-exact match of a banned vague title
        -3  Topic-label pattern (starts with 关于/对于, or bare noun phrase)
        -2  Each AI-slop buzzword found

    Returns a score in [0, 10] where 10 = no vagueness detected.
    """
    penalty  = 0
    issues:  List[str] = []
    norm     = title.strip()

    # --- exact banned vague titles (case-insensitive) ---
    norm_lower = norm.lower()
    for vague in BANNED_VAGUE:
        if norm == vague or norm_lower == vague.lower():
            penalty += 5
            issues.append(f"标题「{norm}」属于空泛标签页标题，缺乏观点")
            break

    # --- standalone vague (short titles that are just a topic) ---
    for vague in _STANDALONE_VAGUE:
        if norm == vague or (len(norm) <= 6 and vague in norm):
            penalty += 5
            issues.append(f"标题「{vague}」单独出现时过于空泛")
            break

    # --- topic-label pattern ---
    if any(norm.startswith(pfx) for pfx in _TOPIC_PREFIXES):
        penalty += 3
        issues.append("标题以「关于/对于」开头，属于话题标签而非结论")
    elif not _has_any(norm, _ALL_VERBS):
        # Pure noun phrase (no verb at all)
        if any(norm.endswith(sfx) for sfx in _NP_SUFFIXES):
            penalty += 3
            issues.append("标题为纯名词短语，缺少观点动词")

    # --- AI-slop buzzwords ---
    slop_found: List[str] = []
    for word in AI_SLOP_WORDS:
        if word in norm:
            penalty += 2
            slop_found.append(word)
    if slop_found:
        issues.append(f"包含AI套话: {', '.join(slop_found)}")

    return {
        "score": _clamp(10 - penalty),
        "penalty_total": penalty,
        "issues": issues,
    }


# ═══════════════════════════════════════════════════════════════════════
#  Dimension 4 -- Structure  (weight 1.5)
# ═══════════════════════════════════════════════════════════════════════

def _score_structure(title: str) -> Dict[str, Any]:
    """Score the Structure dimension.

    Scoring (raw, then clamped to [0, 10]):
        Base: 4
        10-25 chars  (ideal):      +3
        26-35 chars  (acceptable): +2
        36+ chars    (too long):   -1
        < 10 chars   (too short):  -2
        Contains ，,：,——:          +1
    """
    length = len(title.strip())
    raw    = 4
    note   = ""

    if 10 <= length <= 25:
        raw += 3
        note = "ideal"
    elif 26 <= length <= 35:
        raw += 2
        note = "acceptable"
    elif length > 35:
        raw -= 1
        note = "too_long"
    else:  # < 10
        raw -= 2
        note = "too_short"

    has_punct = any(ch in title for ch in _STRUCT_PUNCT)
    if has_punct:
        raw += 1

    return {
        "score": _clamp(raw),
        "length": length,
        "has_structural_punct": has_punct,
        "length_note": note,
    }


# ═══════════════════════════════════════════════════════════════════════
#  Dimension 5 -- Conclusion vs. Topic  (weight 1.5)
# ═══════════════════════════════════════════════════════════════════════

def _score_conclusion(title: str) -> Dict[str, Any]:
    """Score the Conclusion dimension.

    Heuristic for Chinese titles:
        Has verb with text before AND after  -> SVO-like  -> raw 8  (+4)
        Has verb with text on one side only  -> partial   -> raw 6  (+2)
        No verb at all                       -> noun phrase -> raw 2 (-2)

    Raw score clamped to [0, 10].
    """
    # Find earliest verb position
    verb_pos: int | None = None
    for v in _ALL_VERBS:
        idx = title.find(v)
        if idx != -1 and (verb_pos is None or idx < verb_pos):
            verb_pos = idx

    if verb_pos is None:
        return {"score": _clamp(2), "pattern": "noun_phrase"}

    before = title[:verb_pos].strip()
    after  = title[verb_pos:].strip()  # includes the verb itself

    if before and len(after) > 1:
        return {"score": _clamp(8), "pattern": "svo"}

    return {"score": _clamp(6), "pattern": "verb_only"}


# ═══════════════════════════════════════════════════════════════════════
#  Quality level label
# ═══════════════════════════════════════════════════════════════════════

def level_label(score: float) -> str:
    """Map a composite score to a quality-level string."""
    if score >= 7:
        return "excellent"
    if score >= 5:
        return "acceptable"
    if score >= 3:
        return "weak"
    return "fail"


_LEVEL_CN = {
    "excellent":  "咨询级标题",
    "acceptable": "基本合格",
    "weak":       "需要改进",
    "fail":       "不合格，必须重写",
}


# ═══════════════════════════════════════════════════════════════════════
#  Public API
# ═══════════════════════════════════════════════════════════════════════

def score_title(title: str) -> Dict[str, Any]:
    """Score a single slide title across all five dimensions.

    Parameters
    ----------
    title : str
        The slide title text to evaluate.

    Returns
    -------
    dict
        score       : float   -- composite score 0-10 (rounded to 1 dp)
        level       : str     -- excellent / acceptable / weak / fail
        breakdown   : dict    -- per-dimension scores
        issues      : list    -- detected problems
        suggestions : list    -- actionable rewrite guidance
    """
    title = title.strip()
    if not title:
        return {
            "score": 0.0,
            "level": "fail",
            "breakdown": {
                "verb": 0, "quant": 0, "vague": 0,
                "structure": 0, "conclusion": 0,
            },
            "issues": ["标题为空"],
            "suggestions": ["请为幻灯片撰写一个有观点的标题"],
        }

    # -- dimension scores --
    verb_d = _score_verb(title)
    quant_d = _score_quant(title)
    vague_d = _score_vague(title)
    struct_d = _score_structure(title)
    concl_d = _score_conclusion(title)

    # -- weighted composite --
    composite = (
        verb_d["score"]    * WEIGHTS["verb"]
        + quant_d["score"] * WEIGHTS["quant"]
        + vague_d["score"] * WEIGHTS["vague"]
        + struct_d["score"] * WEIGHTS["structure"]
        + concl_d["score"] * WEIGHTS["conclusion"]
    ) / sum(WEIGHTS.values())

    composite = round(_clamp(composite), 1)
    level = level_label(composite)

    # -- collect issues --
    issues: List[str] = list(vague_d.get("issues", []))

    if not _has_any(title, OPINION_VERBS + JUDGMENT_VERBS):
        issues.append("缺少观点动词或判断动词")
    if quant_d["number_matches"] == 0:
        issues.append("缺少具体数据支撑")
    if struct_d.get("length_note") == "too_short":
        issues.append("标题过短，信息量不足")
    if struct_d.get("length_note") == "too_long":
        issues.append("标题过长，建议精简到25字以内")
    if concl_d["pattern"] == "noun_phrase":
        issues.append("标题为纯名词短语，不是结论句")

    # -- generate suggestions --
    suggestions: List[str] = []

    if verb_d["score"] < 3:
        suggestions.append(
            "加入具体观点动词（如：增长、突破、领先、超过、提升、飙升等）"
        )
    if quant_d["score"] < 2:
        suggestions.append("加入具体数字或百分比以增强说服力")
    if vague_d["score"] < 7:
        suggestions.append("避免空泛话题标签和AI套话，改为结论性表述")
    if struct_d["score"] < 5:
        if struct_d.get("length_note") == "too_short":
            suggestions.append("扩展标题长度至10-25字，包含完整观点")
        elif struct_d.get("length_note") == "too_long":
            suggestions.append("精简标题，保留核心观点，删除冗余修饰语")
    if concl_d["pattern"] == "noun_phrase":
        suggestions.append("将名词短语改写为完整结论句（主语+谓语+宾语）")
    if concl_d["pattern"] == "verb_only":
        suggestions.append("补充主语，使标题形成「主语+观点+数据」的完整结论")

    return {
        "score": composite,
        "level": level,
        "breakdown": {
            "verb":       verb_d["score"],
            "quant":      quant_d["score"],
            "vague":      vague_d["score"],
            "structure":  struct_d["score"],
            "conclusion": concl_d["score"],
        },
        "issues": issues,
        "suggestions": suggestions,
    }


def batch_score(titles: List[str]) -> Dict[str, Any]:
    """Score a list of slide titles and produce aggregate statistics.

    Parameters
    ----------
    titles : list[str]
        Slide titles to evaluate.

    Returns
    -------
    dict
        average_score       : float  -- mean composite score
        distribution        : dict   -- count per quality level
        weakest             : list   -- titles scoring below 5
        overall_assessment  : str    -- human-readable summary
        individual          : list   -- per-title result dicts
    """
    results: List[Dict[str, Any]] = []
    dist: Dict[str, int] = {
        "excellent": 0, "acceptable": 0, "weak": 0, "fail": 0,
    }
    weakest: List[Dict[str, Any]] = []

    for t in titles:
        res = score_title(t)
        res["title"] = t
        results.append(res)
        dist[res["level"]] += 1
        if res["score"] < 5:
            weakest.append({"title": t, "score": res["score"], "level": res["level"]})

    n = len(titles)
    avg = round(sum(r["score"] for r in results) / n, 1) if n else 0.0

    # -- overall assessment --
    if dist["excellent"] == n:
        assessment = "所有标题均达到咨询级水准，质量优秀。"
    elif dist["fail"] > n // 2:
        assessment = (
            f"超过半数标题不合格（{dist['fail']}/{n}），需要系统性重写。"
        )
    elif dist["weak"] + dist["fail"] > n // 2:
        assessment = (
            f"共{dist['weak'] + dist['fail']}/{n}个标题需要改进，"
            "建议重点补充观点动词和量化数据。"
        )
    elif dist["excellent"] >= n // 2:
        assessment = (
            f"整体质量良好，{dist['excellent']}/{n}个标题达到咨询级。"
            f"仍有{dist['weak'] + dist['fail']}个需要优化。"
        )
    else:
        assessment = (
            f"平均得分{avg}分，"
            f"优秀{dist['excellent']}个，合格{dist['acceptable']}个，"
            f"待改进{dist['weak']}个，不合格{dist['fail']}个。"
        )

    return {
        "average_score": avg,
        "distribution": dist,
        "weakest": weakest,
        "overall_assessment": assessment,
        "individual": results,
    }


# ═══════════════════════════════════════════════════════════════════════
#  Markdown extraction helper
# ═══════════════════════════════════════════════════════════════════════

def _extract_titles_from_md(filepath: str) -> List[str]:
    """Extract slide titles from a Ghost Deck markdown file.

    Recognises any line starting with one or more ``#`` characters as a
    heading.  The leading ``#`` markers and surrounding whitespace are
    stripped.  Empty headings are skipped.
    """
    titles: List[str] = []
    with open(filepath, "r", encoding="utf-8") as fh:
        for line in fh:
            stripped = line.strip()
            if stripped.startswith("#"):
                # Remove leading '#' chars and strip again
                heading = stripped.lstrip("#").strip()
                if heading:
                    titles.append(heading)
    return titles


# ═══════════════════════════════════════════════════════════════════════
#  CLI
# ═══════════════════════════════════════════════════════════════════════

def _print_score_result(title: str, result: Dict[str, Any]) -> None:
    """Pretty-print a single-title score result to stdout."""
    cn = _LEVEL_CN.get(result["level"], "")
    print(f"Title:     {title}")
    print(f"Score:     {result['score']} / 10  [{result['level']}] ({cn})")
    print("Breakdown:")
    for dim, val in result["breakdown"].items():
        weight = WEIGHTS.get(dim, 0)
        print(f"  {dim:12s}  {val:5.1f}  (weight {weight})")
    if result["issues"]:
        print("Issues:")
        for iss in result["issues"]:
            print(f"  - {iss}")
    if result["suggestions"]:
        print("Suggestions:")
        for sug in result["suggestions"]:
            print(f"  > {sug}")


def _print_batch_result(titles: List[str], result: Dict[str, Any]) -> None:
    """Pretty-print a batch score result to stdout."""
    dist = result["distribution"]
    print("=" * 64)
    print("  Title Quality Batch Report")
    print("=" * 64)
    print(f"Total titles:     {len(titles)}")
    print(f"Average score:    {result['average_score']}")
    print(f"Distribution:     "
          f"excellent={dist['excellent']}  acceptable={dist['acceptable']}  "
          f"weak={dist['weak']}  fail={dist['fail']}")
    print(f"Assessment:       {result['overall_assessment']}")

    if result["weakest"]:
        print(f"\n--- Weakest titles (score < 5) ---")
        for item in result["weakest"]:
            print(f"  [{item['score']}] {item['title']}")

    print(f"\n--- Per-title detail ---")
    for entry in result["individual"]:
        _print_score_result(entry["title"], entry)
        print("-" * 64)


def main() -> None:
    """Entry point for CLI usage."""
    args = sys.argv[1:]

    if len(args) < 2:
        print("Usage:")
        print('  python title_quality.py score "标题文字"')
        print("  python title_quality.py batch ghost-deck.md")
        print("  python title_quality.py json  \"标题文字\"   (JSON output)")
        sys.exit(1)

    command = args[0].lower()

    if command == "score":
        title = args[1]
        result = score_title(title)
        _print_score_result(title, result)

    elif command == "json":
        title = args[1]
        result = score_title(title)
        print(json.dumps(result, ensure_ascii=False, indent=2))

    elif command == "batch":
        filepath = args[1]
        titles = _extract_titles_from_md(filepath)
        if not titles:
            print(f"未从 {filepath} 中提取到任何标题。", file=sys.stderr)
            sys.exit(1)
        result = batch_score(titles)
        _print_batch_result(titles, result)

    else:
        print(f"Unknown command: {command}", file=sys.stderr)
        print("Use 'score', 'json', or 'batch'.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
