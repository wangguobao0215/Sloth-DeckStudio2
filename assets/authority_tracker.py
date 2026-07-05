#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
authority_tracker.py
====================
Evidence authority chain tracker for the DeckStudio-Den PPT production pipeline.

Tracks evidence authority from DeepScout research memo through Architect Ghost Deck
to Compass QC, computing per-slide and per-deck authority metrics and validating
that the authority chain is unbroken.

Authority scoring model:
    Each D## data point carries three quality labels:
        - 来源可信度 (Source Credibility): 高=3, 中=2, 低=1
        - 时效性 (Timeliness): current year=3, last year=2, 2+ years ago=1, historical=0
        - 性质 (Nature): 硬事实=3, 软判断=2, 推测=1
    Combined authority = (credibility + timeliness + nature) / 3  (range 0-3)

Pure stdlib -- no external dependencies.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

D_REF_PATTERN = re.compile(r"\bD(\d{2,3})\b")
"""Regex matching D## or D### identifiers (e.g. D01, D12, D123)."""

SLIDE_HEADING_PATTERN = re.compile(
    r"^##\s+Slide\s+(\d+)", re.IGNORECASE | re.MULTILINE
)
"""Regex matching slide boundary headings like ``## Slide 3``."""

AUTHORITY_THRESHOLDS: Dict[str, float] = {
    "slide_min_evidence": 2,       # each content slide needs >= 2 evidence items
    "slide_min_authority": 1.5,    # average authority must be >= 1.5 (medium)
    "deck_overall_min": 2.0,       # deck-wide average must be >= 2.0
    "high_authority_ratio": 0.3,   # >= 30% of evidence should be 高 credibility
    "orphan_max": 0,               # zero tolerance for orphan references
    "coverage_min": 0.5,           # >= 50% of memo data should be cited
}

_CREDIBILITY_MAP = {"高": 3, "中": 2, "低": 1}
_NATURE_MAP = {"硬事实": 3, "软判断": 2, "推测": 1}

_CURRENT_YEAR = datetime.datetime.now().year

# ---------------------------------------------------------------------------
# Memo Parsing Helpers
# ---------------------------------------------------------------------------


def _extract_year_near(text: str, start: int, window: int = 200) -> Optional[int]:
    """Return the first 4-digit year found within *window* chars of *start*."""
    lo = max(0, start - window)
    hi = min(len(text), start + window)
    snippet = text[lo:hi]
    years = re.findall(r"\b((?:19|20)\d{2})\b", snippet)
    if not years:
        return None
    # Prefer the year closest to the start position
    return int(years[0])


def _timeliness_score(year: Optional[int]) -> int:
    """Convert a publication year to a timeliness score (0-3)."""
    if year is None:
        return 1  # default conservative
    diff = _CURRENT_YEAR - year
    if diff <= 0:
        return 3
    if diff == 1:
        return 2
    if diff >= 2:
        return 1
    return 1  # unreachable guard


def _search_label_near(
    text: str,
    start: int,
    mapping: Dict[str, int],
    window: int = 300,
) -> Optional[int]:
    """Search for a Chinese label near *start* and return its numeric score."""
    lo = max(0, start - window)
    hi = min(len(text), start + window)
    snippet = text[lo:hi]
    # Try longest keys first so 硬事实 matches before any substring
    for label in sorted(mapping, key=len, reverse=True):
        if label in snippet:
            return mapping[label]
    return None


def _parse_memo_table_rows(memo_text: str) -> List[Dict[str, Any]]:
    """
    Attempt to extract structured rows from a markdown / pipe table in the memo.

    Returns a list of dicts with keys: id, description, credibility, year, nature.
    Falls back to paragraph-based extraction if no table is found.
    """
    rows: List[Dict[str, Any]] = []

    # --- Strategy 1: pipe-delimited table rows --------------------------------
    pipe_rows = re.findall(
        r"^\|?\s*(D\d{2,3})\s*\|(.*)$", memo_text, re.MULTILINE
    )
    if pipe_rows:
        for d_id, rest in pipe_rows:
            row: Dict[str, Any] = {"id": d_id, "raw": rest}
            # Credibility
            for label, score in _CREDIBILITY_MAP.items():
                if label in rest:
                    row["credibility"] = score
                    break
            # Nature
            for label, score in _NATURE_MAP.items():
                if label in rest:
                    row["nature"] = score
                    break
            # Year
            year_match = re.search(r"\b((?:19|20)\d{2})\b", rest)
            row["year"] = int(year_match.group(1)) if year_match else None
            # Description: first cell after the ID, or the rest
            cells = [c.strip() for c in rest.split("|") if c.strip()]
            row["description"] = cells[0] if cells else ""
            rows.append(row)
        return rows

    # --- Strategy 2: paragraph / bullet-based entries -------------------------
    # Look for lines or blocks starting with D##
    for m in D_REF_PATTERN.finditer(memo_text):
        d_id = m.group(0)
        pos = m.start()
        # Gather a context window around the match
        lo = max(0, pos - 50)
        hi = min(len(memo_text), pos + 400)
        context = memo_text[lo:hi]

        cred = _search_label_near(memo_text, pos, _CREDIBILITY_MAP, window=400)
        nature = _search_label_near(memo_text, pos, _NATURE_MAP, window=400)
        year = _extract_year_near(memo_text, pos, window=400)

        # Description: text after D## on same line
        line_end = memo_text.find("\n", pos)
        if line_end == -1:
            line_end = len(memo_text)
        desc = memo_text[pos:line_end].strip()

        rows.append({
            "id": d_id,
            "credibility": cred,
            "nature": nature,
            "year": year,
            "description": desc,
            "raw": context[:200],
        })

    # De-duplicate: keep the last (most complete) entry per ID
    seen: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        seen[r["id"]] = r
    return list(seen.values())


# ---------------------------------------------------------------------------
# Public API -- Memo & Deck Parsing
# ---------------------------------------------------------------------------


def parse_memo_authority(memo_text: str) -> Dict[str, Any]:
    """
    Parse a DeepScout research memo and extract authority scores per D## ID.

    Parameters
    ----------
    memo_text : str
        Full text of the research memo (markdown).

    Returns
    -------
    dict
        ``data_points`` -- dict mapping D## strings to dicts with keys:
        ``credibility`` (int 1-3 or None), ``timeliness`` (int 0-3),
        ``nature`` (int 1-3 or None), ``score`` (float 0-3),
        ``description`` (str).
    """
    rows = _parse_memo_table_rows(memo_text)
    data_points: Dict[str, Dict[str, Any]] = {}

    for row in rows:
        cred = row.get("credibility") or 2   # default to 中 if missing
        nature = row.get("nature") or 2       # default to 软判断 if missing
        year = row.get("year")
        time_score = _timeliness_score(year)

        combined = (cred + time_score + nature) / 3.0

        data_points[row["id"]] = {
            "credibility": cred,
            "timeliness": time_score,
            "nature": nature,
            "score": round(combined, 2),
            "description": row.get("description", ""),
            "year": year,
        }

    return {"data_points": data_points}


def parse_deck_citations(deck_text: str) -> Dict[str, Any]:
    """
    Parse a Ghost Deck markdown document and find D## citations per slide.

    Slide boundaries are detected via ``## Slide N`` headings.  Evidence
    references are D## IDs appearing anywhere under a slide heading, with
    special attention to lines near ``Evidence`` / ``证据`` / ``数据`` keywords.

    Parameters
    ----------
    deck_text : str
        Full text of the Ghost Deck (markdown).

    Returns
    -------
    dict
        ``slides`` -- dict mapping slide number (int) to dict with keys:
        ``refs`` (list of D## strings), ``title`` (str).
    """
    # Split into slide sections
    headings = list(SLIDE_HEADING_PATTERN.finditer(deck_text))
    if not headings:
        # Fallback: treat the entire deck as one slide
        refs = sorted(set(D_REF_PATTERN.findall(deck_text)))
        refs = [f"D{r}" for r in refs]
        return {"slides": {1: {"refs": refs, "title": "Full Deck"}}}

    slides: Dict[int, Dict[str, Any]] = {}
    for idx, m in enumerate(headings):
        slide_num = int(m.group(1))
        start = m.end()
        end = headings[idx + 1].start() if idx + 1 < len(headings) else len(deck_text)
        section = deck_text[start:end]

        # Extract title: first non-empty line after the heading
        title = ""
        for line in section.split("\n"):
            stripped = line.strip().lstrip("#").strip()
            if stripped:
                title = stripped
                break

        # Collect all D## refs in the section
        raw_refs = D_REF_PATTERN.findall(section)
        refs = sorted(set(f"D{r}" for r in raw_refs))

        slides[slide_num] = {"refs": refs, "title": title}

    return {"slides": slides}


# ---------------------------------------------------------------------------
# Authority Chain Computation
# ---------------------------------------------------------------------------


def _classify_authority_level(score: float) -> str:
    """Classify a score into high / medium / low."""
    if score >= 2.5:
        return "high"
    if score >= 1.5:
        return "medium"
    return "low"


def compute_authority_chain(
    memo_text: str,
    deck_text: str,
    *,
    thresholds: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """
    Compute per-slide and per-deck authority metrics and validate the chain.

    Parameters
    ----------
    memo_text : str
        Full text of the research memo.
    deck_text : str
        Full text of the Ghost Deck.
    thresholds : dict, optional
        Override default :data:`AUTHORITY_THRESHOLDS`.

    Returns
    -------
    dict
        Keys: ``per_slide`` (list of per-slide metric dicts),
        ``deck_level`` (overall metrics dict), ``passed`` (bool),
        ``issues`` (list of str), ``score`` (int 0-100).
    """
    th = {**AUTHORITY_THRESHOLDS, **(thresholds or {})}

    memo = parse_memo_authority(memo_text)
    deck = parse_deck_citations(deck_text)
    data_points = memo["data_points"]
    slides = deck["slides"]

    all_memo_ids = set(data_points.keys())
    all_cited_ids: set = set()
    issues: List[str] = []

    # --- Per-slide metrics ----------------------------------------------------
    per_slide: List[Dict[str, Any]] = []
    for slide_num in sorted(slides):
        slide = slides[slide_num]
        refs = slide["refs"]
        all_cited_ids.update(refs)

        # Look up authority scores for cited refs
        scores: List[float] = []
        credibility_counts: Counter = Counter()
        has_hard = False
        orphans: List[str] = []

        for ref in refs:
            if ref not in data_points:
                orphans.append(ref)
                continue
            dp = data_points[ref]
            scores.append(dp["score"])
            cred_label = {3: "高", 2: "中", 1: "低"}.get(dp["credibility"], "中")
            credibility_counts[cred_label] += 1
            if dp["nature"] == 3:
                has_hard = True

        avg_auth = round(sum(scores) / len(scores), 2) if scores else 0.0
        min_auth = round(min(scores), 2) if scores else 0.0

        slide_metrics: Dict[str, Any] = {
            "slide_num": slide_num,
            "title": slide["title"],
            "evidence_count": len(refs),
            "avg_authority": avg_auth,
            "min_authority": min_auth,
            "authority_mix": dict(credibility_counts),
            "has_hard_facts": has_hard,
            "orphan_refs": orphans,
            "refs": refs,
        }
        per_slide.append(slide_metrics)

        # Per-slide issue detection
        if len(refs) < int(th["slide_min_evidence"]):
            issues.append(
                f"Slide {slide_num}: only {len(refs)} evidence items "
                f"(minimum {int(th['slide_min_evidence'])})"
            )
        if scores and avg_auth < th["slide_min_authority"]:
            issues.append(
                f"Slide {slide_num}: avg authority {avg_auth:.2f} "
                f"below threshold {th['slide_min_authority']}"
            )
        if orphans:
            issues.append(
                f"Slide {slide_num}: orphan references: {', '.join(orphans)}"
            )

    # --- Deck-level metrics ---------------------------------------------------
    all_slide_avgs = [s["avg_authority"] for s in per_slide if s["evidence_count"] > 0]
    overall_avg = round(sum(all_slide_avgs) / len(all_slide_avgs), 2) if all_slide_avgs else 0.0
    authority_floor = round(min(all_slide_avgs), 2) if all_slide_avgs else 0.0

    cited_in_memo = all_cited_ids & all_memo_ids
    coverage = round(len(cited_in_memo) / len(all_memo_ids), 2) if all_memo_ids else 0.0

    # Unique sources (credibility labels) across all cited data
    cited_cred_labels: List[str] = []
    for ref in all_cited_ids:
        if ref in data_points:
            cred_label = {3: "高", 2: "中", 1: "低"}.get(
                data_points[ref]["credibility"], "中"
            )
            cited_cred_labels.append(cred_label)
    cred_counter = Counter(cited_cred_labels)
    citation_diversity = round(
        len(cred_counter) / 3.0, 2
    ) if cited_cred_labels else 0.0

    # Authority distribution across slides
    auth_dist: Counter = Counter()
    for s in per_slide:
        if s["evidence_count"] == 0:
            continue
        auth_dist[_classify_authority_level(s["avg_authority"])] += 1

    # High-authority ratio (among all cited evidence items)
    total_cited = len(cited_cred_labels)
    high_count = cred_counter.get("高", 0)
    high_ratio = round(high_count / total_cited, 2) if total_cited else 0.0

    # Unused data points (in memo but never cited)
    unused = sorted(all_memo_ids - all_cited_ids)

    # All orphan refs across slides
    all_orphans: List[str] = []
    for s in per_slide:
        all_orphans.extend(s["orphan_refs"])

    deck_level: Dict[str, Any] = {
        "overall_avg": overall_avg,
        "authority_floor": authority_floor,
        "coverage": coverage,
        "citation_diversity": citation_diversity,
        "authority_distribution": dict(auth_dist),
        "high_authority_ratio": high_ratio,
        "total_evidence_cited": total_cited,
        "total_memo_data": len(all_memo_ids),
        "unused_data": unused,
        "all_orphan_refs": sorted(set(all_orphans)),
    }

    # --- Deck-level issue detection -------------------------------------------
    if overall_avg < th["deck_overall_min"]:
        issues.append(
            f"Deck overall authority {overall_avg:.2f} "
            f"below threshold {th['deck_overall_min']}"
        )
    if high_ratio < th["high_authority_ratio"]:
        issues.append(
            f"High-authority ratio {high_ratio:.0%} "
            f"below threshold {th['high_authority_ratio']:.0%}"
        )
    if len(all_orphans) > int(th["orphan_max"]):
        issues.append(
            f"{len(all_orphans)} orphan reference(s) found "
            f"(max allowed: {int(th['orphan_max'])})"
        )
    if coverage < th["coverage_min"]:
        issues.append(
            f"Memo coverage {coverage:.0%} "
            f"below threshold {th['coverage_min']:.0%}"
        )

    # --- Score (0-100) --------------------------------------------------------
    score = _compute_score(per_slide, deck_level, th)
    passed = len(issues) == 0

    return {
        "per_slide": per_slide,
        "deck_level": deck_level,
        "passed": passed,
        "issues": issues,
        "score": score,
    }


def _compute_score(
    per_slide: List[Dict[str, Any]],
    deck_level: Dict[str, Any],
    th: Dict[str, float],
) -> int:
    """
    Compute a 0-100 quality score for the authority chain.

    Scoring rubric (100 points total):
        - Overall authority avg:   30 pts (scaled against deck_overall_min * 1.5)
        - Coverage:                20 pts
        - High-authority ratio:    15 pts
        - No orphan refs:          15 pts (all-or-nothing)
        - Per-slide compliance:     20 pts (fraction of slides meeting thresholds)
    """
    pts = 0.0

    # Overall authority (30 pts)
    target = th["deck_overall_min"] * 1.5  # 3.0 for defaults
    if target > 0:
        pts += min(30, 30 * deck_level["overall_avg"] / target)

    # Coverage (20 pts)
    pts += min(20, 20 * deck_level["coverage"] / max(th["coverage_min"], 0.01))

    # High-authority ratio (15 pts)
    if th["high_authority_ratio"] > 0:
        pts += min(15, 15 * deck_level["high_authority_ratio"] / th["high_authority_ratio"])

    # Orphan penalty (15 pts)
    if not deck_level["all_orphan_refs"]:
        pts += 15

    # Per-slide compliance (20 pts)
    content_slides = [s for s in per_slide if s["evidence_count"] > 0]
    if content_slides:
        compliant = sum(
            1 for s in content_slides
            if (
                s["evidence_count"] >= th["slide_min_evidence"]
                and s["avg_authority"] >= th["slide_min_authority"]
            )
        )
        pts += 20 * compliant / len(content_slides)

    return max(0, min(100, round(pts)))


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------


def _format_report(result: Dict[str, Any]) -> str:
    """Format the authority chain result as a human-readable report."""
    lines: List[str] = []
    lines.append("=" * 60)
    lines.append("  AUTHORITY CHAIN TRACKING REPORT")
    lines.append("=" * 60)
    lines.append("")

    status = "PASSED" if result["passed"] else "FAILED"
    lines.append(f"  Status : {status}")
    lines.append(f"  Score  : {result['score']} / 100")
    lines.append("")

    # Per-slide summary
    lines.append("-" * 60)
    lines.append("  PER-SLIDE METRICS")
    lines.append("-" * 60)
    for s in result["per_slide"]:
        lines.append(
            f"  Slide {s['slide_num']:>2} | {s['title'][:30]:<30} | "
            f"refs={s['evidence_count']}  avg={s['avg_authority']:.2f}  "
            f"min={s['min_authority']:.2f}  hard={'Y' if s['has_hard_facts'] else 'N'}"
        )
        if s["orphan_refs"]:
            lines.append(f"           !! orphans: {', '.join(s['orphan_refs'])}")
    lines.append("")

    # Deck-level summary
    dl = result["deck_level"]
    lines.append("-" * 60)
    lines.append("  DECK-LEVEL METRICS")
    lines.append("-" * 60)
    lines.append(f"  Overall avg authority : {dl['overall_avg']:.2f}")
    lines.append(f"  Authority floor       : {dl['authority_floor']:.2f}")
    lines.append(f"  Memo coverage         : {dl['coverage']:.0%}")
    lines.append(f"  Citation diversity    : {dl['citation_diversity']:.2f}")
    lines.append(f"  High-authority ratio  : {dl['high_authority_ratio']:.0%}")
    lines.append(f"  Authority distribution: {dl['authority_distribution']}")
    if dl["unused_data"]:
        lines.append(f"  Unused data points    : {', '.join(dl['unused_data'])}")
    if dl["all_orphan_refs"]:
        lines.append(f"  Orphan references     : {', '.join(dl['all_orphan_refs'])}")
    lines.append("")

    # Issues
    if result["issues"]:
        lines.append("-" * 60)
        lines.append("  ISSUES")
        lines.append("-" * 60)
        for i, issue in enumerate(result["issues"], 1):
            lines.append(f"  {i}. {issue}")
        lines.append("")

    lines.append("=" * 60)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="authority_tracker",
        description="Track evidence authority chain from research memo to Ghost Deck.",
    )
    sub = parser.add_subparsers(dest="command")

    track_p = sub.add_parser(
        "track",
        help="Compute authority chain metrics for a memo + deck pair.",
    )
    track_p.add_argument("memo", help="Path to the research memo (markdown).")
    track_p.add_argument("deck", help="Path to the Ghost Deck (markdown).")
    track_p.add_argument(
        "--json", action="store_true",
        help="Output results as JSON instead of human-readable report.",
    )

    memo_p = sub.add_parser(
        "memo",
        help="Parse and display authority scores from a research memo only.",
    )
    memo_p.add_argument("memo", help="Path to the research memo (markdown).")

    deck_p = sub.add_parser(
        "deck",
        help="Parse and display D## citations from a Ghost Deck only.",
    )
    deck_p.add_argument("deck", help="Path to the Ghost Deck (markdown).")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entry point."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 1

    try:
        if args.command == "track":
            with open(args.memo, "r", encoding="utf-8") as f:
                memo_text = f.read()
            with open(args.deck, "r", encoding="utf-8") as f:
                deck_text = f.read()
            result = compute_authority_chain(memo_text, deck_text)
            if getattr(args, "json", False):
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                print(_format_report(result))
            return 0 if result["passed"] else 2

        elif args.command == "memo":
            with open(args.memo, "r", encoding="utf-8") as f:
                memo_text = f.read()
            result = parse_memo_authority(memo_text)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0

        elif args.command == "deck":
            with open(args.deck, "r", encoding="utf-8") as f:
                deck_text = f.read()
            result = parse_deck_citations(deck_text)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0

    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
