#!/usr/bin/env python3
"""
Pipeline Validator for DeckStudio-Den PPT Production Pipeline.

Stage-gate validator that checks handoff artifacts between 5 sub-skills:

    DeepScout -> Architect -> Visual Director -> SlideWright -> Compass

Each stage produces a markdown artifact that must pass structural and
semantic validation before the next stage begins.  This module provides
both a Python API and a CLI.

Stages and their artifacts:
    1. DeepScout       -> research-memo.md
    2. Architect        -> ghost-deck.md
    3. Visual Director  -> visual-strategy.md
    4. (SlideWright     -> rendered slides, validated indirectly via QC)
    5. Compass          -> qc-report.md

CLI usage:
    python pipeline_validator.py check-research research-memo.md [--mode simple|medium|complex]
    python pipeline_validator.py check-architect ghost-deck.md [--mode simple|medium|complex]
    python pipeline_validator.py check-visual visual-strategy.md
    python pipeline_validator.py check-refs ghost-deck.md research-memo.md
    python pipeline_validator.py check-qc qc-report.md
    python pipeline_validator.py check-all <workspace_dir> [--mode simple|medium|complex]

Exit codes:
    0  All validations passed
    1  One or more validations failed
    2  Runtime / IO error
"""

__version__ = "1.0.0"

import re
import os
import sys
import json
import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DID_PATTERN = r"\bD\d{2,3}\b"

FINDING_THRESHOLDS = {
    "simple": 5,
    "medium": 8,
    "complex": 12,
}

VALID_CREDIBILITY = {"高", "中", "低"}
VALID_NATURE = {"硬事实", "软判断", "推测"}

DATA_TABLE_REQUIRED_COLUMNS = [
    "数据点", "数值", "来源", "可信度", "时效", "性质",
]

VALID_NARRATIVE_FUNCTIONS = {
    "hook", "context", "tension", "insight",
    "evidence", "resolution", "call",
}

GHOST_DECK_REQUIRED_FIELDS = [
    "Action Title",
    "Narrative Function",
    "Evidence Required",
    "So What",
    "Recommended Layout",
    "Speaker Notes",
    "Content Depth",
]

VALID_VIEWPOINT_STRATEGIES = {
    "结论横幅", "洞察卡片", "大字宣言", "对比标注", "行动标注",
}

VALID_CHART_AFFINITY = {"excellent", "good", "fair", "poor"}

QC_VERDICT_PASS = ["通过", "PASS"]
QC_VERDICT_CONDITIONAL = ["条件通过", "CONDITIONAL_PASS"]
QC_VERDICT_FAIL = ["不通过", "FAIL"]
QC_VERDICT_ALL = QC_VERDICT_PASS + QC_VERDICT_CONDITIONAL + QC_VERDICT_FAIL

REQUIRED_ARTIFACTS = {
    "research-memo.md": "research",
    "ghost-deck.md": "architect",
    "visual-strategy.md": "visual",
    "qc-report.md": "qc",
}


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _read_file(path):
    """Read a text file with UTF-8 encoding, falling back to GBK.

    Args:
        path: Filesystem path to the file.

    Returns:
        File content as a string.

    Raises:
        FileNotFoundError: If the file does not exist.
        RuntimeError: On permission or generic read errors.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"File not found: {path}")
    try:
        return p.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            return p.read_text(encoding="gbk")
        except Exception as exc:
            raise RuntimeError(
                f"Cannot decode file {path} with UTF-8 or GBK: {exc}"
            )
    except PermissionError:
        raise RuntimeError(f"Permission denied reading: {path}")
    except Exception as exc:
        raise RuntimeError(f"Error reading file {path}: {exc}")


def _make_result(stage, passed, errors, warnings, summary):
    """Build a standardised validation result dictionary.

    Args:
        stage:    Name of the pipeline stage (e.g. ``"research"``).
        passed:   Boolean indicating overall pass/fail.
        errors:   List of error message strings.
        warnings: List of warning message strings.
        summary:  Dict of stage-specific metrics.

    Returns:
        A result dict with keys: stage, passed, errors, warnings, summary.
    """
    return {
        "stage": stage,
        "passed": passed,
        "errors": errors,
        "warnings": warnings,
        "summary": summary,
    }


def _extract_section(text, heading, level=2):
    """Extract the body text under a markdown heading.

    Searches for ``{prefix} {heading}`` (where *prefix* is ``#`` repeated
    *level* times) and returns everything up to the next heading of the
    same or higher level.

    Args:
        text:    Full markdown document.
        heading: The heading label to search for (without ``#`` prefix).
        level:   Heading level (1 for ``#``, 2 for ``##``, etc.).

    Returns:
        The section body as a string, or ``None`` if the heading is absent.
    """
    prefix = "#" * level
    pattern = re.compile(
        rf"^{re.escape(prefix)}\s+{re.escape(heading)}\s*$",
        re.MULTILINE,
    )
    match = pattern.search(text)
    if not match:
        return None

    start = match.end()
    end_pat = re.compile(rf"^[#]{{1,{level}}}\s", re.MULTILINE)
    end_match = end_pat.search(text, start)
    return text[start : end_match.start()] if end_match else text[start:]


def _extract_section_fuzzy(text, heading_options, level=2):
    """Try multiple heading labels, returning the first match.

    Args:
        text:           Full markdown document.
        heading_options: Iterable of heading labels to try.
        level:          Heading level.

    Returns:
        Tuple of ``(matched_heading, section_body)`` or ``(None, None)``.
    """
    for heading in heading_options:
        section = _extract_section(text, heading, level)
        if section is not None:
            return heading, section
    return None, None


def _find_all_dids(text):
    """Return a sorted, deduplicated list of D## IDs found in *text*.

    Args:
        text: Arbitrary text that may contain D-IDs like ``D01``, ``D123``.

    Returns:
        Sorted list of unique D-ID strings.
    """
    return sorted(set(re.findall(DID_PATTERN, text)))


def _find_dids_in_field(text, field_name):
    """Find all D## IDs inside a specific ``field: value`` occurrence.

    Captures the field's value (including any indented continuation lines)
    and extracts D-IDs from it.

    Args:
        text:       Markdown document text.
        field_name: The field label to search for.

    Returns:
        List of D-ID strings found in the field value.
    """
    pattern = re.compile(
        rf"^{re.escape(field_name)}[：:]\s*(.+?)(?:\n(?!\s)(?![\-\*]\s)|$)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(text)
    if match:
        return re.findall(DID_PATTERN, match.group(1))
    return []


def _parse_slide_sections(text):
    """Parse ``## Slide N`` sections from markdown text.

    Args:
        text: Markdown text containing slide headings.

    Returns:
        List of ``(slide_number, heading_text, section_body)`` tuples
        ordered by slide number.
    """
    slide_pattern = re.compile(r"^## Slide (\d+)[ \t]*.*?$", re.MULTILINE)
    matches = list(slide_pattern.finditer(text))
    slides = []
    for i, match in enumerate(matches):
        slide_num = int(match.group(1))
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        slides.append((slide_num, match.group(0), body))
    return slides


def _parse_field(content, field_name, list_field=False):
    """Parse a ``field: value`` entry from markdown content.

    For *list_field=True*, continuation lines (indented, or starting with
    ``-``/``*``) are collected into a list.  Otherwise a single trimmed
    string is returned.

    Args:
        content:    The markdown block to search.
        field_name: The field label (case-insensitive match).
        list_field: If ``True``, return a list of continuation values.

    Returns:
        A string value, a list of strings, or ``None`` if not found.
    """
    escaped = re.escape(field_name)
    # Support both ASCII colon ':' and Chinese fullwidth colon '：'
    pattern = re.compile(
        rf"^{escaped}[：:]\s*(.*)$",
        re.MULTILINE | re.IGNORECASE,
    )
    match = pattern.search(content)
    if not match:
        return None

    raw_value = match.group(1).strip()
    if not list_field:
        return raw_value

    # --- list field: collect continuation lines ---
    items = []
    if raw_value:
        for part in re.split(r"[,;]\s*", raw_value):
            part = part.strip()
            if part:
                items.append(part)

    pos = match.end()
    for line_match in re.finditer(r"^(.+)$", content[pos:], re.MULTILINE):
        line = line_match.group(1)
        # Stop at the next field boundary or a same-level heading
        if re.match(r"^[A-Z\u4e00-\u9fff].*[：:]\s", line):
            break
        if re.match(r"^#{1,3}\s", line):
            break
        stripped = line.strip()
        if not stripped:
            continue
        # Continuation: indented, or starts with bullet / dash
        if (
            line.startswith(("  ", "\t"))
            or re.match(r"^[\-\*]\s", stripped)
        ):
            cleaned = re.sub(r"^[\-\*]\s*", "", stripped).strip()
            if cleaned:
                items.append(cleaned)
        elif not items:
            # First non-empty, non-indented line right after field header
            items.append(stripped)
        else:
            break

    return items if items else None


# ---------------------------------------------------------------------------
# Stage 1: Research Memo validator  (DeepScout output)
# ---------------------------------------------------------------------------

def validate_research_memo(text, mode="medium"):
    """Validate a research memo artifact from the DeepScout stage.

    Checks:
        - ``# 研究备忘录`` top-level heading
        - ``## 核心发现`` section with numbered findings
        - Data table section with required columns
        - 可信度 and 性质 value constraints
        - Finding count meets the threshold for *mode*
        - ``## 张力与缺口`` / ``## 数据缺口`` section exists

    Args:
        text: Full text content of ``research-memo.md``.
        mode: Complexity mode -- ``"simple"``, ``"medium"``, or
              ``"complex"``.  Controls the minimum finding count.

    Returns:
        Validation result dict.
    """
    errors = []
    warnings = []
    metrics = {}

    # --- 1. Top-level heading ---
    if not re.search(r"^#\s+研究备忘录", text, re.MULTILINE):
        errors.append("Missing '# 研究备忘录' heading")

    # --- 2. 核心发现 section ---
    findings_section = _extract_section(text, "核心发现", 2)
    finding_count = 0
    if findings_section is None:
        errors.append("Missing '## 核心发现' section")
    else:
        numbered = re.findall(r"^\s*\d+[\.\)、]", findings_section, re.MULTILINE)
        finding_count = len(numbered)
        if finding_count == 0:
            errors.append(
                "'## 核心发现' section contains no numbered findings"
            )
        threshold = FINDING_THRESHOLDS.get(mode, FINDING_THRESHOLDS["medium"])
        metrics["finding_count"] = finding_count
        metrics["finding_threshold"] = threshold
        metrics["mode"] = mode
        if finding_count < threshold:
            errors.append(
                f"Finding count {finding_count} below threshold "
                f"{threshold} for mode '{mode}'"
            )

    # --- 3. Data table section ---
    _dt_heading, dt_section = _extract_section_fuzzy(
        text, ["数据表", "数据点表", "数据清单", "核心数据"], level=2,
    )
    table_dids = []
    if dt_section is None:
        # Fall back: scan the entire document for data-table column markers
        has_cols = all(col in text for col in ["数据点", "数值", "来源"])
        if has_cols:
            table_dids = re.findall(DID_PATTERN, text)
            warnings.append(
                "Data table section not found under a recognised heading; "
                "D-IDs were extracted from the full document"
            )
        else:
            errors.append(
                "Missing data table section "
                "(expected heading containing '数据表'/'数据点表'/'数据清单')"
            )
    else:
        # Column presence
        missing_cols = [c for c in DATA_TABLE_REQUIRED_COLUMNS if c not in dt_section]
        if missing_cols:
            errors.append(
                f"Data table missing columns: {', '.join(missing_cols)}"
            )

        # 可信度 value validation
        cred_matches = re.findall(r"可信度[：:]\s*(\S+)", dt_section)
        for val in cred_matches:
            if val not in VALID_CREDIBILITY:
                errors.append(
                    f"Invalid 可信度 value '{val}' "
                    f"(expected one of: {', '.join(sorted(VALID_CREDIBILITY))})"
                )

        # 性质 value validation
        nature_matches = re.findall(r"性质[：:]\s*(\S+)", dt_section)
        for val in nature_matches:
            if val not in VALID_NATURE:
                errors.append(
                    f"Invalid 性质 value '{val}' "
                    f"(expected one of: {', '.join(sorted(VALID_NATURE))})"
                )

        table_dids = re.findall(DID_PATTERN, dt_section)

    metrics["data_table_dids"] = table_dids
    metrics["data_table_did_count"] = len(table_dids)

    # --- 4. 张力与缺口 / 数据缺口 ---
    _gap_h, gaps_section = _extract_section_fuzzy(
        text, ["张力与缺口", "数据缺口"], level=2,
    )
    if gaps_section is None:
        errors.append(
            "Missing '## 张力与缺口' or '## 数据缺口' section"
        )
        metrics["has_gap_section"] = False
    else:
        metrics["has_gap_section"] = True
        if len(gaps_section.strip()) < 10:
            warnings.append(
                "Gap section appears empty or very short"
            )

    return _make_result("research", len(errors) == 0, errors, warnings, metrics)


# ---------------------------------------------------------------------------
# Stage 2: Ghost Deck validator  (Architect output)
# ---------------------------------------------------------------------------

def validate_ghost_deck(text, mode="medium"):
    """Validate a ghost deck artifact from the Architect stage.

    Checks:
        - ``## 灵魂句`` section (non-empty, ideally <= 30 chars)
        - ``## 逐页Slide Card`` section or ``## Slide N`` slides
        - Each slide has all required fields with valid values
        - Narrative arc: no 3+ consecutive identical narrative functions,
          first slide is *hook*, last slide is *call*
        - ``## 自检结果`` section with 5 tests

    Args:
        text: Full text content of ``ghost-deck.md``.
        mode: Complexity mode controlling minimum slide count.

    Returns:
        Validation result dict.
    """
    errors = []
    warnings = []
    metrics = {}

    # --- 1. 灵魂句 ---
    soul_section = _extract_section(text, "灵魂句", 2)
    if soul_section is None:
        errors.append("Missing '## 灵魂句' section")
    else:
        soul_text = soul_section.strip()
        if not soul_text:
            errors.append("'## 灵魂句' section is empty")
        elif len(soul_text) > 30:
            warnings.append(
                f"灵魂句 is {len(soul_text)} chars (recommended <= 30)"
            )

    # --- 2. Slide cards ---
    # Slides may be nested under a section heading or appear at top level.
    # Always parse from the full text to capture all ## Slide N headings.
    slides = _parse_slide_sections(text)

    slide_count = len(slides)
    threshold = FINDING_THRESHOLDS.get(mode, FINDING_THRESHOLDS["medium"])
    metrics["slide_count"] = slide_count
    metrics["slide_threshold"] = threshold
    metrics["mode"] = mode

    if slide_count == 0:
        errors.append(
            "No '## Slide N' sections found in the ghost deck"
        )
    elif slide_count < threshold:
        errors.append(
            f"Slide count {slide_count} below threshold "
            f"{threshold} for mode '{mode}'"
        )

    # --- Per-slide field validation ---
    narrative_functions = []
    for slide_num, _heading, content in slides:
        pfx = f"Slide {slide_num}"

        # Action Title (non-empty)
        action_title = _parse_field(content, "Action Title")
        if action_title is None:
            errors.append(f"{pfx}: Missing 'Action Title' field")
        elif not action_title.strip():
            errors.append(f"{pfx}: 'Action Title' is empty")

        # Narrative Function
        nf = _parse_field(content, "Narrative Function")
        if nf is None:
            errors.append(f"{pfx}: Missing 'Narrative Function' field")
        else:
            nf_clean = nf.strip().lower()
            narrative_functions.append(nf_clean)
            if nf_clean not in VALID_NARRATIVE_FUNCTIONS:
                errors.append(
                    f"{pfx}: Invalid Narrative Function '{nf.strip()}' "
                    f"(expected one of: {', '.join(sorted(VALID_NARRATIVE_FUNCTIONS))})"
                )

        # Evidence Required (list)
        evidence = _parse_field(content, "Evidence Required", list_field=True)
        if evidence is None:
            warnings.append(f"{pfx}: No 'Evidence Required' field found")

        # So What (non-empty, must not be a topic label)
        so_what = _parse_field(content, "So What")
        if so_what is None:
            errors.append(f"{pfx}: Missing 'So What' field")
        elif not so_what.strip():
            errors.append(f"{pfx}: 'So What' is empty")
        elif so_what.strip().startswith("关于"):
            errors.append(
                f"{pfx}: 'So What' must not start with '关于' "
                "(should be an insight, not a topic label)"
            )

        # Recommended Layout
        layout = _parse_field(content, "Recommended Layout")
        if layout is None:
            errors.append(f"{pfx}: Missing 'Recommended Layout' field")

        # Speaker Notes
        notes = _parse_field(content, "Speaker Notes")
        if notes is None:
            errors.append(f"{pfx}: Missing 'Speaker Notes' field")
        elif not notes.strip():
            warnings.append(f"{pfx}: 'Speaker Notes' appears empty")

        # Content Depth
        depth = _parse_field(content, "Content Depth")
        if depth is None:
            errors.append(f"{pfx}: Missing 'Content Depth' field")

    # --- Narrative arc checks ---
    if narrative_functions:
        metrics["narrative_arc"] = narrative_functions

        # No 3+ consecutive identical functions
        for i in range(len(narrative_functions) - 2):
            if (
                narrative_functions[i]
                == narrative_functions[i + 1]
                == narrative_functions[i + 2]
            ):
                errors.append(
                    f"Narrative arc: 3+ consecutive '{narrative_functions[i]}' "
                    f"at slides {i + 1}-{i + 3}"
                )

        # First slide -> hook
        if narrative_functions and narrative_functions[0] != "hook":
            errors.append(
                f"First slide Narrative Function should be 'hook', "
                f"got '{narrative_functions[0]}'"
            )

        # Last slide -> call
        if narrative_functions and narrative_functions[-1] != "call":
            errors.append(
                f"Last slide Narrative Function should be 'call', "
                f"got '{narrative_functions[-1]}'"
            )

    # --- 自检结果 section ---
    _self_h, self_section = _extract_section_fuzzy(
        text, ["自检结果", "自检"], level=2,
    )
    if self_section is None:
        errors.append("Missing '## 自检结果' section")
    else:
        # Expect 5 distinct test entries (numbered or marked)
        test_items = re.findall(
            r"(?:^\s*\d+[\.\)、]|^\s*[\-\*]\s|^\s*Test\s*\d)",
            self_section,
            re.MULTILINE | re.IGNORECASE,
        )
        if len(test_items) < 5:
            errors.append(
                f"'## 自检结果' has {len(test_items)} test entries "
                f"(expected at least 5, architect defines 8)"
            )

    return _make_result("architect", len(errors) == 0, errors, warnings, metrics)


# ---------------------------------------------------------------------------
# Stage 3: Visual Strategy validator  (Visual Director output)
# ---------------------------------------------------------------------------

def validate_visual_strategy(text):
    """Validate a visual strategy artifact from the Visual Director stage.

    Checks per slide:
        - Visual Protagonist, Visual Mood, Viewpoint (mandatory),
          Viewpoint Strategy, Composition
        - Chart pages must also have Chart Constraints and Chart Affinity

    Global checks:
        - >= 3 different viewpoint strategies across all pages
        - Same chart type used <= 2 times

    Args:
        text: Full text content of ``visual-strategy.md``.

    Returns:
        Validation result dict.
    """
    errors = []
    warnings = []

    # Collect slides from both ## and ### levels
    slides_h2 = _parse_slide_sections(text)

    h3_pattern = re.compile(r"^### Slide (\d+)[ \t]*.*?$", re.MULTILINE)
    h3_matches = list(h3_pattern.finditer(text))
    slides_h3 = []
    for i, match in enumerate(h3_matches):
        slide_num = int(match.group(1))
        start = match.end()
        end = h3_matches[i + 1].start() if i + 1 < len(h3_matches) else len(text)
        body = text[start:end].strip()
        slides_h3.append((slide_num, match.group(0), body))

    # Merge (prefer h2 if both exist for same number)
    slide_map = {}
    for s in slides_h3:
        slide_map[s[0]] = s
    for s in slides_h2:
        slide_map[s[0]] = s
    slides = sorted(slide_map.values(), key=lambda x: x[0])

    if not slides:
        errors.append("No slide sections found (expected '## Slide N' or '### Slide N')")
        return _make_result("visual", False, errors, warnings, {})

    strategy_counts = {}
    chart_type_counts = {}

    for slide_num, _heading, content in slides:
        pfx = f"Slide {slide_num}"

        # Visual Protagonist
        vp = _parse_field(content, "Visual Protagonist")
        if vp is None:
            errors.append(f"{pfx}: Missing 'Visual Protagonist' field")
        elif not vp.strip():
            warnings.append(f"{pfx}: 'Visual Protagonist' is empty")

        # Visual Mood
        vm = _parse_field(content, "Visual Mood")
        if vm is None:
            errors.append(f"{pfx}: Missing 'Visual Mood' field")
        elif not vm.strip():
            warnings.append(f"{pfx}: 'Visual Mood' is empty")

        # Viewpoint (mandatory, non-empty)
        viewpoint = _parse_field(content, "Viewpoint")
        if viewpoint is None:
            errors.append(f"{pfx}: Missing mandatory 'Viewpoint' field")
        elif not viewpoint.strip():
            errors.append(f"{pfx}: 'Viewpoint' is empty (mandatory)")

        # Viewpoint Strategy
        vs = _parse_field(content, "Viewpoint Strategy")
        if vs is None:
            errors.append(f"{pfx}: Missing 'Viewpoint Strategy' field")
        else:
            vs_clean = vs.strip()
            if vs_clean not in VALID_VIEWPOINT_STRATEGIES:
                errors.append(
                    f"{pfx}: Invalid Viewpoint Strategy '{vs_clean}' "
                    f"(expected one of: {', '.join(sorted(VALID_VIEWPOINT_STRATEGIES))})"
                )
            else:
                strategy_counts[vs_clean] = (
                    strategy_counts.get(vs_clean, 0) + 1
                )

        # Composition
        comp = _parse_field(content, "Composition")
        if comp is None:
            errors.append(f"{pfx}: Missing 'Composition' field")

        # Chart-specific fields (triggered by presence of Chart Type)
        chart_type = _parse_field(content, "Chart Type")
        if chart_type and chart_type.strip():
            ct = chart_type.strip()
            chart_type_counts[ct] = chart_type_counts.get(ct, 0) + 1

            cc = _parse_field(content, "Chart Constraints")
            if cc is None:
                errors.append(
                    f"{pfx}: Has Chart Type but missing 'Chart Constraints'"
                )

            ca = _parse_field(content, "Chart Affinity")
            if ca is None:
                errors.append(
                    f"{pfx}: Has Chart Type but missing 'Chart Affinity'"
                )
            elif ca.strip().lower() not in VALID_CHART_AFFINITY:
                errors.append(
                    f"{pfx}: Invalid Chart Affinity '{ca.strip()}' "
                    f"(expected one of: {', '.join(sorted(VALID_CHART_AFFINITY))})"
                )

    # --- Global: viewpoint strategy diversity ---
    unique_strategies = len(strategy_counts)
    if unique_strategies < 3:
        errors.append(
            f"Only {unique_strategies} different Viewpoint Strategies used "
            f"(minimum 3 required). Found: "
            f"{', '.join(sorted(strategy_counts.keys())) or '(none)'}"
        )

    # --- Global: chart type diversity ---
    for ct, count in chart_type_counts.items():
        if count > 2:
            errors.append(
                f"Chart type '{ct}' used {count} times "
                f"(same type allowed <= 2)"
            )

    summary = {
        "page_count": len(slides),
        "viewpoint_strategies": strategy_counts,
        "chart_types": chart_type_counts,
    }
    return _make_result("visual", len(errors) == 0, errors, warnings, summary)


# ---------------------------------------------------------------------------
# Stage 5: QC Report validator  (Compass output)
# ---------------------------------------------------------------------------

def validate_qc_report(text):
    """Validate a QC report artifact from the Compass stage.

    Checks:
        - ``## 判定`` / ``## 综合判定`` section with a verdict keyword
        - Issues annotated with severity ``严重`` or ``建议``
        - L1, L2, L3 section headers present

    Args:
        text: Full text content of ``qc-report.md``.

    Returns:
        Validation result dict.
    """
    errors = []
    warnings = []
    metrics = {}

    # --- 1. Verdict section ---
    _verdict_h, verdict_section = _extract_section_fuzzy(
        text, ["判定", "综合判定"], level=2,
    )
    if verdict_section is None:
        errors.append(
            "Missing '## 判定' or '## 综合判定' section"
        )
    else:
        found_verdict = False
        detected_verdict = None
        for v in QC_VERDICT_ALL:
            if v in verdict_section:
                found_verdict = True
                detected_verdict = v
                break
        if not found_verdict:
            errors.append(
                f"Verdict section does not contain a recognised verdict "
                f"(expected one of: {', '.join(QC_VERDICT_ALL)})"
            )
        else:
            metrics["verdict"] = detected_verdict
            if detected_verdict in QC_VERDICT_FAIL:
                warnings.append("QC verdict is FAIL (不通过)")

    # --- 2. Issues with severity ---
    severe_items = re.findall(r"严重[：:]", text)
    suggest_items = re.findall(r"建议[：:]", text)
    metrics["severe_issues"] = len(severe_items)
    metrics["suggestions"] = len(suggest_items)

    if len(severe_items) == 0 and len(suggest_items) == 0:
        warnings.append(
            "No severity-annotated issues found "
            "(expected items prefixed with '严重:' or '建议:')"
        )

    # --- 3. L1 / L2 / L3 section headers ---
    found_levels = []
    missing_levels = []
    for level in ["L1", "L2", "L3"]:
        # Match as heading text: "## L1 ...", "### L1 ...", etc.
        pat = re.compile(rf"^#+\s+.*{re.escape(level)}\b", re.MULTILINE)
        if pat.search(text):
            found_levels.append(level)
        else:
            missing_levels.append(level)

    metrics["level_sections"] = found_levels

    if missing_levels:
        errors.append(
            f"Missing level section headers: {', '.join(missing_levels)}"
        )

    return _make_result("qc", len(errors) == 0, errors, warnings, metrics)


# ---------------------------------------------------------------------------
# Cross-reference validator  (Architect <-> DeepScout)
# ---------------------------------------------------------------------------

def validate_cross_refs(deck_text, memo_text):
    """Cross-reference D## IDs between Ghost Deck and Research Memo.

    Detects:
        - **Orphan references** -- D-IDs cited in the deck but absent
          from the memo's data table.
        - **Unused data** -- D-IDs present in the memo but never cited
          in the deck.
        - **Coverage ratio** -- fraction of memo D-IDs that are cited.

    Args:
        deck_text: Full text of ``ghost-deck.md``.
        memo_text: Full text of ``research-memo.md``.

    Returns:
        Validation result dict.
    """
    errors = []
    warnings = []

    # D-IDs from memo data table (prefer the dedicated section)
    _dt_h, dt_section = _extract_section_fuzzy(
        memo_text,
        ["数据表", "数据点表", "数据清单", "核心数据"],
        level=2,
    )
    memo_dids = (
        sorted(set(re.findall(DID_PATTERN, dt_section)))
        if dt_section
        else sorted(set(re.findall(DID_PATTERN, memo_text)))
    )

    # D-IDs from deck evidence fields (per-slide)
    deck_dids = []
    slides = _parse_slide_sections(deck_text)
    for _slide_num, _heading, content in slides:
        evidence = _parse_field(content, "Evidence Required", list_field=True)
        if evidence and isinstance(evidence, list):
            for item in evidence:
                deck_dids.extend(re.findall(DID_PATTERN, item))
        elif evidence and isinstance(evidence, str):
            deck_dids.extend(re.findall(DID_PATTERN, evidence))

    # Fallback: if per-slide parsing found nothing, scan entire deck
    if not deck_dids:
        deck_dids = re.findall(DID_PATTERN, deck_text)

    memo_set = set(memo_dids)
    deck_set = set(deck_dids)

    orphan_refs = sorted(deck_set - memo_set)
    unused_data = sorted(memo_set - deck_set)

    if orphan_refs:
        errors.append(
            f"Orphan references ({len(orphan_refs)}): "
            f"{', '.join(orphan_refs)}"
        )

    if unused_data:
        warnings.append(
            f"Unused data points ({len(unused_data)}): "
            f"{', '.join(unused_data)}"
        )

    coverage = (
        len(memo_set & deck_set) / len(memo_set)
        if memo_set
        else 0.0
    )
    coverage_pct = round(coverage * 100, 1)

    if coverage < 0.5 and memo_set:
        warnings.append(
            f"Low data coverage: only {coverage_pct}% of memo D-IDs "
            f"are cited in the deck"
        )

    summary = {
        "memo_dids": memo_dids,
        "memo_did_count": len(memo_dids),
        "deck_dids": sorted(deck_set),
        "deck_did_count": len(deck_set),
        "orphan_references": orphan_refs,
        "orphan_count": len(orphan_refs),
        "unused_data": unused_data,
        "unused_count": len(unused_data),
        "coverage_ratio": coverage,
        "coverage_pct": coverage_pct,
    }
    return _make_result(
        "cross-reference", len(errors) == 0, errors, warnings, summary,
    )


# ---------------------------------------------------------------------------
# Composite validator  (check-all)
# ---------------------------------------------------------------------------

def validate_all(workspace_dir, mode="medium"):
    """Run all applicable validators against a workspace directory.

    Looks for the four standard artifact files inside *workspace_dir*,
    runs each individual validator on the files that exist, and
    additionally runs cross-reference validation if both the research
    memo and ghost deck are present.

    Args:
        workspace_dir: Path to the workspace directory.
        mode:          Complexity mode forwarded to per-stage validators.

    Returns:
        Combined validation result dict whose ``stages`` key holds the
        individual per-stage results.
    """
    ws = Path(workspace_dir)
    if not ws.is_dir():
        return _make_result(
            "all", False,
            [f"Workspace directory not found: {workspace_dir}"],
            [], {},
        )

    stage_results = []
    all_passed = True

    file_validators = [
        ("research-memo.md", "research",
         lambda t: validate_research_memo(t, mode)),
        ("ghost-deck.md", "architect",
         lambda t: validate_ghost_deck(t, mode)),
        ("visual-strategy.md", "visual",
         validate_visual_strategy),
        ("qc-report.md", "qc",
         validate_qc_report),
    ]

    memo_text = None
    deck_text = None

    for filename, _stage_name, validator_fn in file_validators:
        fpath = ws / filename
        if not fpath.exists():
            stage_results.append(
                _make_result(
                    _stage_name, False,
                    [f"Artifact file not found: {filename}"],
                    [], {"file_missing": True},
                )
            )
            all_passed = False
            continue

        try:
            content = _read_file(str(fpath))
        except (FileNotFoundError, RuntimeError) as exc:
            stage_results.append(
                _make_result(
                    _stage_name, False, [str(exc)], [], {"file_error": True},
                )
            )
            all_passed = False
            continue

        result = validator_fn(content)
        stage_results.append(result)
        if not result["passed"]:
            all_passed = False

        if filename == "research-memo.md":
            memo_text = content
        elif filename == "ghost-deck.md":
            deck_text = content

    # Cross-reference validation when both artifacts are available
    if memo_text is not None and deck_text is not None:
        xref = validate_cross_refs(deck_text, memo_text)
        stage_results.append(xref)
        if not xref["passed"]:
            all_passed = False

    passed_count = sum(1 for r in stage_results if r["passed"])
    total_count = len(stage_results)
    failed_stages = [
        r["stage"] for r in stage_results if not r["passed"]
    ]

    summary = {
        "stages_checked": total_count,
        "stages_passed": passed_count,
        "stages_failed": failed_stages,
        "mode": mode,
    }
    return _make_result(
        "all", all_passed, [], [], summary,
        # Note: per-stage errors live inside ``stages``
    ) | {"stages": stage_results}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _build_parser():
    """Construct the argument parser for the CLI.

    Returns:
        An ``argparse.ArgumentParser`` instance.
    """
    parser = argparse.ArgumentParser(
        prog="pipeline_validator",
        description=(
            "Stage-gate validator for the DeckStudio-Den "
            "PPT production pipeline"
        ),
    )
    parser.add_argument(
        "--version", action="version",
        version=f"%(prog)s {__version__}",
    )

    sub = parser.add_subparsers(dest="command")

    # --- check-research ---
    p_res = sub.add_parser(
        "check-research",
        help="Validate a research memo (research-memo.md)",
    )
    p_res.add_argument("file", help="Path to research-memo.md")
    p_res.add_argument(
        "--mode",
        choices=["simple", "medium", "complex"],
        default="medium",
        help="Complexity mode (default: medium)",
    )
    p_res.set_defaults(func=_cmd_check_research)

    # --- check-architect ---
    p_arch = sub.add_parser(
        "check-architect",
        help="Validate a ghost deck (ghost-deck.md)",
    )
    p_arch.add_argument("file", help="Path to ghost-deck.md")
    p_arch.add_argument(
        "--mode",
        choices=["simple", "medium", "complex"],
        default="medium",
        help="Complexity mode (default: medium)",
    )
    p_arch.set_defaults(func=_cmd_check_architect)

    # --- check-visual ---
    p_vis = sub.add_parser(
        "check-visual",
        help="Validate a visual strategy (visual-strategy.md)",
    )
    p_vis.add_argument("file", help="Path to visual-strategy.md")
    p_vis.set_defaults(func=_cmd_check_visual)

    # --- check-refs ---
    p_refs = sub.add_parser(
        "check-refs",
        help="Cross-reference Ghost Deck against Research Memo",
    )
    p_refs.add_argument("deck_file", help="Path to ghost-deck.md")
    p_refs.add_argument("memo_file", help="Path to research-memo.md")
    p_refs.set_defaults(func=_cmd_check_refs)

    # --- check-qc ---
    p_qc = sub.add_parser(
        "check-qc",
        help="Validate a QC report (qc-report.md)",
    )
    p_qc.add_argument("file", help="Path to qc-report.md")
    p_qc.set_defaults(func=_cmd_check_qc)

    # --- check-all ---
    p_all = sub.add_parser(
        "check-all",
        help="Run all validators against a workspace directory",
    )
    p_all.add_argument("workspace", help="Path to workspace directory")
    p_all.add_argument(
        "--mode",
        choices=["simple", "medium", "complex"],
        default="medium",
        help="Complexity mode (default: medium)",
    )
    p_all.set_defaults(func=_cmd_check_all)

    return parser


# --- Command handlers -------------------------------------------------------

def _cmd_check_research(args):
    """Handle the ``check-research`` sub-command."""
    text = _read_file(args.file)
    return validate_research_memo(text, mode=args.mode)


def _cmd_check_architect(args):
    """Handle the ``check-architect`` sub-command."""
    text = _read_file(args.file)
    return validate_ghost_deck(text, mode=args.mode)


def _cmd_check_visual(args):
    """Handle the ``check-visual`` sub-command."""
    text = _read_file(args.file)
    return validate_visual_strategy(text)


def _cmd_check_refs(args):
    """Handle the ``check-refs`` sub-command."""
    deck_text = _read_file(args.deck_file)
    memo_text = _read_file(args.memo_file)
    return validate_cross_refs(deck_text, memo_text)


def _cmd_check_qc(args):
    """Handle the ``check-qc`` sub-command."""
    text = _read_file(args.file)
    return validate_qc_report(text)


def _cmd_check_all(args):
    """Handle the ``check-all`` sub-command."""
    return validate_all(args.workspace, mode=args.mode)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    """CLI entry point.  Parses arguments, runs validation, prints JSON."""
    parser = _build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(2)

    try:
        result = args.func(args)
    except (FileNotFoundError, RuntimeError) as exc:
        result = {
            "error": str(exc),
            "stage": getattr(args, "command", "unknown"),
        }
        json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
        print()
        sys.exit(2)
    except Exception as exc:
        result = {
            "error": f"Unexpected error: {exc}",
            "stage": getattr(args, "command", "unknown"),
        }
        json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
        print()
        sys.exit(2)

    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    print()
    sys.exit(0 if result.get("passed", False) else 1)


if __name__ == "__main__":
    main()
