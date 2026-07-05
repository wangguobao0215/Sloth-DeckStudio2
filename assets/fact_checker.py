#!/usr/bin/env python3
"""
fact_checker.py — Slide Content Fact Checker
DeckStudio-Den · v1.0.0

Extracts atomic claims from slide text and provides a verification framework.
Claims are decomposed into verifiable units and cross-referenced against the
research memo for evidence provenance.

Based on ClaimeAI (LangGraph claim extraction + verification) and
Fakt.ai (transparent automated fact-checking) patterns.

Pure stdlib — no external dependencies. (External search APIs are optional.)

CLI
---
  python fact_checker.py extract  slides/slide_01.svg
  python fact_checker.py verify   slides/ --memo research-memo.md -o fact-report.json
"""

import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional

__version__ = "1.0.0"

SVG_NS = "{http://www.w3.org/2000/svg}"

# Claim types
CLAIM_TYPES = {
    "statistic": "数值声明（包含具体数字/百分比/金额）",
    "comparison": "比较声明（A比B更大/更快/更好）",
    "causation": "因果声明（A导致/引起/影响B）",
    "trend": "趋势声明（增长/下降/变化趋势）",
    "ranking": "排名声明（第一/最大/最高）",
    "quote": "引用声明（引述某人/某机构的观点）",
    "prediction": "预测声明（预计/将/未来）",
    "definition": "定义声明（是/指/定义为）",
}

# Patterns for extracting claims from Chinese text
_CLAIM_PATTERNS = [
    # Statistics
    (r"(\d+[\d,.]*\s*%|百分之[\d.]+)", "statistic"),
    (r"(\d+[\d,.]*\s*(?:亿|万|千|百|美元|元|人民币|美元|欧元|日元))", "statistic"),
    (r"(?:达到|超过|突破|约|近|高达|低至)\s*(\d+[\d,.]*)", "statistic"),
    # Comparisons
    (r"(?:比|较|更|超过|低于|高于|大于|小于)", "comparison"),
    (r"(?:第一|最大|最高|最强|最快|领先|首位)", "ranking"),
    # Causation
    (r"(?:导致|引起|造成|使得|推动|促使|影响)", "causation"),
    # Trends
    (r"(?:增长|下降|上升|降低|提高|减少|扩大|缩小|趋势)", "trend"),
    # Predictions
    (r"(?:预计|预测|将|未来|到\s*\d{4}\s*年)", "prediction"),
    # Quotes
    (r"(?:指出|表示|认为|强调|提出|称)", "quote"),
]

# Verifiability signals
VERIFIABLE_SIGNALS = [
    "source_tag",       # Has a D## reference
    "specific_number",  # Contains specific numbers
    "named_entity",     # Contains company/person names
    "time_reference",   # Contains year/date
]


def _tag(local: str) -> str:
    return f"{SVG_NS}{local}"


def _extract_text_from_svg(svg_path: str) -> List[Dict]:
    """Extract all text elements from an SVG file."""
    texts = []
    try:
        tree = ET.parse(svg_path)
    except (ET.ParseError, FileNotFoundError):
        return texts

    root = tree.getroot()
    for text_el in root.iter(_tag("text")):
        content = ""
        if text_el.text:
            content += text_el.text
        for child in text_el:
            if child.text:
                content += child.text
            if child.tail:
                content += child.tail
        content = content.strip()
        if content and len(content) > 3:
            font_size = float(text_el.get("font-size", "14") or "14")
            texts.append({
                "text": content,
                "font_size": font_size,
                "is_title": font_size >= 20,
            })
    return texts


def extract_claims(text: str) -> List[Dict]:
    """Extract atomic claims from a text string.

    Returns list of {text, type, verifiable, evidence_needed}.
    """
    claims = []
    seen_texts = set()

    for pattern, claim_type in _CLAIM_PATTERNS:
        matches = list(re.finditer(pattern, text))
        for match in matches:
            # Get surrounding context (±30 chars)
            start = max(0, match.start() - 15)
            end = min(len(text), match.end() + 15)
            context = text[start:end].strip()

            if context in seen_texts:
                continue
            seen_texts.add(context)

            # Determine verifiability
            verifiable = False
            evidence_needed = []

            if re.search(r"D\d+", text):
                verifiable = True
                evidence_needed.append("source_tag")
            if re.search(r"\d+", context):
                verifiable = True
                evidence_needed.append("specific_number")
            if re.search(r"[\u4e00-\u9fff]{2,}(?:公司|集团|机构|银行|科技|研究院)", text):
                evidence_needed.append("named_entity")
            if re.search(r"\d{4}\s*年", text):
                evidence_needed.append("time_reference")

            claims.append({
                "text": context,
                "full_text": text,
                "type": claim_type,
                "type_label": CLAIM_TYPES.get(claim_type, "unknown"),
                "verifiable": verifiable,
                "evidence_needed": evidence_needed,
                "match": match.group(),
            })

    return claims


def extract_claims_from_svg(svg_path: str) -> Dict:
    """Extract claims from all text elements in an SVG file.

    Returns dict with file info, claims list, and summary statistics.
    """
    texts = _extract_text_from_svg(svg_path)
    all_claims = []

    for text_info in texts:
        claims = extract_claims(text_info["text"])
        for claim in claims:
            claim["source_element"] = "title" if text_info["is_title"] else "body"
        all_claims.extend(claims)

    # Deduplicate
    seen = set()
    unique_claims = []
    for c in all_claims:
        key = c["text"]
        if key not in seen:
            seen.add(key)
            unique_claims.append(c)

    # Statistics
    type_counts = {}
    verifiable_count = 0
    for c in unique_claims:
        ct = c["type"]
        type_counts[ct] = type_counts.get(ct, 0) + 1
        if c["verifiable"]:
            verifiable_count += 1

    return {
        "file": os.path.basename(svg_path),
        "text_elements": len(texts),
        "total_claims": len(unique_claims),
        "verifiable_claims": verifiable_count,
        "claims": unique_claims,
        "type_distribution": type_counts,
    }


def verify_against_memo(svg_dir: str, memo_path: str) -> Dict:
    """Cross-reference extracted claims against research memo.

    Checks whether claims in slides have corresponding evidence in the memo.

    Returns dict with verification results per page and global summary.
    """
    # Load memo
    try:
        with open(memo_path, "r", encoding="utf-8") as f:
            memo_text = f.read()
    except FileNotFoundError:
        return {"error": f"Memo not found: {memo_path}"}

    # Extract D## references from memo
    memo_refs = set(re.findall(r"D\d+", memo_text))
    memo_numbers = set(re.findall(r"\d+[\d,.]*\s*%?", memo_text))

    # Process all SVGs
    svg_files = sorted(f for f in os.listdir(svg_dir) if f.lower().endswith(".svg"))
    page_results = []
    global_stats = {
        "total_claims": 0,
        "verified_claims": 0,
        "unverified_claims": 0,
        "no_evidence_claims": 0,
    }

    for fname in svg_files:
        path = os.path.join(svg_dir, fname)
        result = extract_claims_from_svg(path)

        page_verified = 0
        page_unverified = 0
        page_no_evidence = 0

        for claim in result["claims"]:
            global_stats["total_claims"] += 1

            if not claim["verifiable"]:
                page_no_evidence += 1
                global_stats["no_evidence_claims"] += 1
                claim["verification_status"] = "not_verifiable"
                continue

            # Check if claim's numbers appear in memo
            claim_numbers = re.findall(r"\d+[\d,.]*", claim["text"])
            numbers_in_memo = any(n in memo_numbers for n in claim_numbers if n)

            # Check D## reference
            has_dref = bool(re.search(r"D\d+", claim.get("full_text", "")))

            if numbers_in_memo and has_dref:
                claim["verification_status"] = "verified"
                page_verified += 1
                global_stats["verified_claims"] += 1
            elif numbers_in_memo:
                claim["verification_status"] = "partially_verified"
                page_verified += 1
                global_stats["verified_claims"] += 1
            else:
                claim["verification_status"] = "unverified"
                page_unverified += 1
                global_stats["unverified_claims"] += 1

        page_results.append({
            "file": fname,
            "total_claims": result["total_claims"],
            "verifiable": result["verifiable_claims"],
            "verified": page_verified,
            "unverified": page_unverified,
            "not_verifiable": page_no_evidence,
            "claims": result["claims"],
        })

    # Global assessment
    total_verifiable = global_stats["verified_claims"] + global_stats["unverified_claims"]
    verification_rate = (
        global_stats["verified_claims"] / total_verifiable
        if total_verifiable > 0 else 1.0
    )

    return {
        "memo_file": os.path.basename(memo_path),
        "memo_references": len(memo_refs),
        "total_slides": len(page_results),
        "global_stats": global_stats,
        "verification_rate": round(verification_rate, 3),
        "assessment": (
            "excellent" if verification_rate >= 0.9 else
            "good" if verification_rate >= 0.7 else
            "needs_review" if verification_rate >= 0.5 else
            "poor"
        ),
        "per_page": page_results,
        "issues": _generate_verification_issues(global_stats, verification_rate, page_results),
    }


def _generate_verification_issues(stats, rate, pages) -> List[Dict]:
    """Generate actionable issues from verification results."""
    issues = []

    if rate < 0.5:
        issues.append({
            "severity": "fail",
            "category": "low-verification",
            "message": f"事实核查率过低：{rate:.0%}（建议≥70%）",
        })
    elif rate < 0.7:
        issues.append({
            "severity": "warning",
            "category": "low-verification",
            "message": f"事实核查率偏低：{rate:.0%}（建议≥70%）",
        })

    # Pages with many unverified claims
    for page in pages:
        if page["unverified"] >= 3:
            issues.append({
                "severity": "warning",
                "category": "unverified-page",
                "message": f"{page['file']}: {page['unverified']}个声明无法在备忘录中找到证据",
            })

    # Statistics without D## reference
    if stats["no_evidence_claims"] > stats["total_claims"] * 0.5:
        issues.append({
            "severity": "warning",
            "category": "weak-evidence",
            "message": f"超过50%的声明缺少可验证证据标记（D##引用）",
        })

    return issues


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Slide Content Fact Checker — DeckStudio-Den"
    )
    sub = parser.add_subparsers(dest="command")

    p_extract = sub.add_parser("extract", help="Extract claims from a single SVG")
    p_extract.add_argument("svg", help="Path to SVG file")
    p_extract.add_argument("--json", action="store_true")

    p_verify = sub.add_parser("verify", help="Verify claims against research memo")
    p_verify.add_argument("dir", help="Directory containing SVG files")
    p_verify.add_argument("--memo", required=True, help="Path to research memo")
    p_verify.add_argument("-o", "--output", help="Write JSON report to file")
    p_verify.add_argument("--json", action="store_true")

    args = parser.parse_args()

    if args.command == "extract":
        result = extract_claims_from_svg(args.svg)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f"Claim Extraction — {result['file']}")
            print(f"Text elements: {result['text_elements']} | Claims: {result['total_claims']} | Verifiable: {result['verifiable_claims']}")
            if result["type_distribution"]:
                print("By type:")
                for t, c in sorted(result["type_distribution"].items(), key=lambda x: -x[1]):
                    print(f"  {CLAIM_TYPES.get(t, t)}: {c}")
            print("\nClaims:")
            for c in result["claims"]:
                mark = "✓" if c["verifiable"] else "○"
                print(f"  [{mark}] [{c['type']}] {c['text']}")
        sys.exit(0)

    elif args.command == "verify":
        result = verify_against_memo(args.dir, args.memo)
        if args.json or args.output:
            output = json.dumps(result, ensure_ascii=False, indent=2)
            if args.output:
                with open(args.output, "w", encoding="utf-8") as f:
                    f.write(output)
                print(f"Report written to {args.output}")
            else:
                print(output)
        else:
            print(f"Fact Check Report — {result.get('total_slides', 0)} slides")
            print(f"Verification rate: {result.get('verification_rate', 0):.0%} ({result.get('assessment', 'N/A')})")
            gs = result.get("global_stats", {})
            print(f"Claims: {gs.get('total_claims', 0)} total | {gs.get('verified_claims', 0)} verified | {gs.get('unverified_claims', 0)} unverified")
            if result.get("issues"):
                print(f"\nIssues ({len(result['issues'])}):")
                for i in result["issues"]:
                    tag = "!" if i["severity"] == "fail" else "~"
                    print(f"  [{tag}] {i['message']}")
        sys.exit(0 if result.get("verification_rate", 0) >= 0.5 else 1)

    else:
        parser.print_help()
        sys.exit(2)


if __name__ == "__main__":
    main()
