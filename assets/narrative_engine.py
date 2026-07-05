#!/usr/bin/env python3
"""
Narrative Engine v1.1.0
========================

Narrative arc validation, Spec Lock materialization, soul sentence
verification, and narrative arc classification for the Sloth-DeckStudio-Den
PPT production pipeline.

Modules:
    1. Narrative Arc Validator  - Validates Ghost Deck narrative function sequences
    2. Spec Lock Materialization - Converts design decisions into locked JSON specs
    3. Soul Sentence Validator   - Validates quality of Ghost Deck soul sentences
    4. Narrative Arc Classifier  - Classifies arc shape (Reagan et al. 6 archetypes)

Pure stdlib only -- no third-party dependencies.

CLI usage:
    python narrative_engine.py validate-arc  ghost-deck.md
    python narrative_engine.py create-lock   theme.yaml -o spec-lock.json
    python narrative_engine.py validate-lock decisions.json spec-lock.json
    python narrative_engine.py check-soul    ghost-deck.md
    python narrative_engine.py classify-arc  ghost-deck.md
"""

import re
import json
import math
import os
import sys
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Set

__version__ = "1.1.0"

# ────────────────────────────────────────────────────────────────────────────
# Module 1: Narrative Arc Validator
# ────────────────────────────────────────────────────────────────────────────

VALID_TRANSITIONS: Dict[str, Set[str]] = {
    "hook":      {"context", "tension"},
    "context":   {"context", "tension", "evidence"},
    "tension":   {"insight", "evidence", "tension"},
    "insight":   {"evidence", "resolution", "context"},
    "evidence":  {"evidence", "tension", "insight", "resolution", "call"},
    "resolution": {"call", "resolution", "evidence"},
    "call":      set(),  # terminal
}

START_FUNCTIONS: Set[str] = {"hook", "context"}
END_FUNCTIONS: Set[str] = {"call", "resolution"}

# Canonical label set (used for normalization / validation)
_ALL_FUNCTIONS: Set[str] = set(VALID_TRANSITIONS.keys())


def validate_arc(functions: List[str]) -> Dict:
    """Validate a narrative arc (sequence of function labels) against the
    state machine defined by ``VALID_TRANSITIONS``.

    Args:
        functions: Ordered list of narrative function labels, e.g.
            ``["hook", "context", "tension", "insight", "evidence",
            "resolution", "call"]``.

    Returns:
        Dict with keys:
            - **valid** (*bool*) -- ``True`` when zero errors found.
            - **transitions** (*list[dict]*) -- One entry per consecutive pair
              with ``from``, ``to``, ``valid`` keys.
            - **errors** (*list[str]*) -- Hard violations that make the arc
              invalid.
            - **warnings** (*list[str]*) -- Soft issues (missing hook, etc.).
    """
    if not functions:
        return {
            "valid": False,
            "transitions": [],
            "errors": ["Empty function sequence"],
            "warnings": [],
        }

    # Normalize to lowercase
    funcs = [f.strip().lower() for f in functions]

    errors: List[str] = []
    warnings: List[str] = []
    transitions: List[Dict] = []

    # Validate every label
    for i, fn in enumerate(funcs):
        if fn not in _ALL_FUNCTIONS:
            errors.append(
                f"Unknown narrative function '{fn}' at position {i}"
            )

    # Start check
    if funcs[0] not in START_FUNCTIONS:
        errors.append(
            f"Arc must start with 'hook' or 'context', "
            f"got '{funcs[0]}' at position 0"
        )

    # Consecutive transitions
    for i in range(len(funcs) - 1):
        src, dst = funcs[i], funcs[i + 1]
        allowed = VALID_TRANSITIONS.get(src, set())
        ok = dst in allowed
        transitions.append({
            "from": src,
            "to": dst,
            "valid": ok,
        })
        if not ok and src in _ALL_FUNCTIONS and dst in _ALL_FUNCTIONS:
            errors.append(
                f"Invalid transition at position {i}: "
                f"'{src}' -> '{dst}' "
                f"(allowed: {sorted(allowed) if allowed else 'none (terminal)'})"
            )

    # End check
    if funcs[-1] not in END_FUNCTIONS:
        errors.append(
            f"Arc must end with 'call' or 'resolution', "
            f"got '{funcs[-1]}' at position {len(funcs) - 1}"
        )

    # Advisory warnings
    if "hook" not in funcs:
        warnings.append("Arc has no 'hook' -- consider opening with one")
    if "tension" not in funcs:
        warnings.append("Arc has no 'tension' -- narrative may feel flat")
    if "evidence" not in funcs:
        warnings.append("Arc has no 'evidence' -- claims lack support")
    if len(funcs) < 3:
        warnings.append(
            f"Arc has only {len(funcs)} slide(s) -- very short"
        )

    return {
        "valid": len(errors) == 0,
        "transitions": transitions,
        "errors": errors,
        "warnings": warnings,
    }


def arc_score(functions: List[str]) -> float:
    """Score narrative arc quality on a 0.0--1.0 scale.

    Scoring rubric (each criterion contributes the stated weight):

    ============================  ======  =====================================
    Criterion                     Weight  Condition
    ============================  ======  =====================================
    Hook at start                 0.15    First function is ``hook``
    Tension before insight        0.15    First ``tension`` precedes first
                                          ``insight``
    Resolution before call        0.10    First ``resolution`` precedes first
                                          ``call``
    No flat arcs (3+ same)        0.10    No 3+ consecutive identical labels
    Evidence distributed          0.15    Evidence appears in >= 2 halves
    Function diversity            0.15    >= 4 distinct function types used
    Call at end                   0.15    Last function is ``call``
    ============================  ======  =====================================

    Args:
        functions: Ordered list of narrative function labels.

    Returns:
        Quality score from 0.0 (poor) to 1.0 (excellent).
    """
    if not functions:
        return 0.0

    funcs = [f.strip().lower() for f in functions]
    score = 0.0

    # 1. Hook at start (+0.15)
    if funcs[0] == "hook":
        score += 0.15

    # 2. Tension before insight (+0.15)
    try:
        first_tension = funcs.index("tension")
    except ValueError:
        first_tension = -1
    try:
        first_insight = funcs.index("insight")
    except ValueError:
        first_insight = -1
    if first_tension >= 0 and first_insight >= 0:
        if first_tension < first_insight:
            score += 0.15
    elif first_tension >= 0 and first_insight < 0:
        # Tension present even without insight -- partial credit
        score += 0.05

    # 3. Resolution before call (+0.10)
    try:
        first_resolution = funcs.index("resolution")
    except ValueError:
        first_resolution = -1
    try:
        first_call = funcs.index("call")
    except ValueError:
        first_call = -1
    if first_resolution >= 0 and first_call >= 0:
        if first_resolution < first_call:
            score += 0.10
    elif first_resolution >= 0 and first_call < 0:
        score += 0.05

    # 4. No 3+ consecutive same (+0.10)
    flat_arcs = detect_flat_arcs(funcs)
    if not flat_arcs:
        score += 0.10

    # 5. Evidence distributed (+0.15)
    evidence_indices = [i for i, f in enumerate(funcs) if f == "evidence"]
    if len(evidence_indices) >= 2:
        mid = len(funcs) / 2.0
        has_early = any(idx < mid for idx in evidence_indices)
        has_late = any(idx >= mid for idx in evidence_indices)
        if has_early and has_late:
            score += 0.15
        else:
            score += 0.05
    elif len(evidence_indices) == 1:
        score += 0.05

    # 6. Function diversity (+0.15)
    unique: Set[str] = set(funcs)
    diversity_ratio = len(unique) / max(len(_ALL_FUNCTIONS), 1)
    if len(unique) >= 5:
        score += 0.15
    elif len(unique) >= 4:
        score += 0.10
    elif len(unique) >= 3:
        score += 0.05

    # 7. Call at end (+0.15)
    if funcs[-1] == "call":
        score += 0.15

    return round(min(score, 1.0), 2)


def detect_flat_arcs(functions: List[str]) -> List[Tuple[int, int, str]]:
    """Detect sequences of 3 or more consecutive identical narrative functions.

    Args:
        functions: Ordered list of narrative function labels.

    Returns:
        List of ``(start_idx, end_idx, function)`` tuples.  ``end_idx`` is
        the index of the *last* element in the run (inclusive).
    """
    if not functions or len(functions) < 3:
        return []

    funcs = [f.strip().lower() for f in functions]
    flat_arcs: List[Tuple[int, int, str]] = []
    run_start = 0

    for i in range(1, len(funcs)):
        if funcs[i] != funcs[run_start]:
            run_len = i - run_start
            if run_len >= 3:
                flat_arcs.append((run_start, i - 1, funcs[run_start]))
            run_start = i

    # Flush final run
    run_len = len(funcs) - run_start
    if run_len >= 3:
        flat_arcs.append((run_start, len(funcs) - 1, funcs[run_start]))

    return flat_arcs


# ────────────────────────────────────────────────────────────────────────────
# Module 2: Spec Lock Materialization
# ────────────────────────────────────────────────────────────────────────────

SPEC_LOCK_SCHEMA: Dict = {
    "version": "1.0",
    "locked_at": "ISO timestamp",
    "canvas": {
        "slide_w": 1280,
        "slide_h": 720,
        "content_area": [40, 100, 1200, 590],
    },
    "color": {
        "primary":     "#hex",
        "primary_dk":  "#hex",
        "primary_lt":  "#hex",
        "secondary":   "#hex",
        "accent":      "#hex",
        "near_black":  "#hex",
        "dark_gray":   "#hex",
        "body":        "#hex",
        "medium":      "#hex",
        "light":       "#hex",
        "border":      "#hex",
        "surface":     "#hex",
        "white":       "#hex",
        "success":     "#hex",
        "warning":     "#hex",
        "danger":      "#hex",
        "forbidden":   ["#000000", "#FFFFFF"],
    },
    "font": {
        "heading": {"family": "str", "weight": "int"},
        "body":    {"family": "str", "weight": "int"},
        "mono":    {"family": "str"},
    },
    "shape": {
        "border_radius":    "int",
        "decoration":       "none|geometric|organic|editorial",
        "accent_line_width": "int",
        "card_stroke_width": "float",
    },
    "page_plan": {
        "total_pages":          "int",
        # Deprecated v2.6: SPC pages use simplified single-mode design
        # "cover_mode":           "formal|impact",
        # "closing_mode":         "formal|impact",
        "rhythm_distribution": {
            "anchor":   "float",
            "breathing": "float",
            "dense":    "float",
        },
    },
    "style_tier": "1|2|3",
    "forbidden_patterns": ["list", "of", "banned", "words"],
}


# ── YAML helpers (pure-stdlib, no pyyaml) ──

def _yaml_strip_comment(line: str) -> str:
    """Remove inline ``#`` comments, respecting quoted strings."""
    in_single = False
    in_double = False
    for i, ch in enumerate(line):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            return line[:i].rstrip()
    return line


def _yaml_coerce(value: str):
    """Coerce a YAML value string to an appropriate Python type.

    Handles scalars (string, int, float, bool, null) and inline flow
    sequences such as ``[60, 120, 1800, 590]``.
    """
    if not value:
        return ""

    # Strip surrounding quotes
    if (len(value) >= 2
            and ((value[0] == '"' and value[-1] == '"')
                 or (value[0] == "'" and value[-1] == "'"))):
        return value[1:-1]

    # Inline flow sequence: [a, b, c, ...]
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        items = [_yaml_coerce(part.strip()) for part in inner.split(",")]
        return items

    # Boolean
    if value.lower() in ("true", "yes"):
        return True
    if value.lower() in ("false", "no"):
        return False

    # Null
    if value.lower() in ("null", "~", "none"):
        return None

    # Integer
    if re.fullmatch(r"-?\d+", value):
        return int(value)

    # Float
    if re.fullmatch(r"-?\d+\.\d+", value):
        return float(value)

    return value


def _parse_simple_yaml(text: str) -> Dict:
    """Parse a simple YAML file into a nested dict.

    Supports:
        - Arbitrary levels of key nesting (indent-based)
        - Scalar values (string, int, float, bool, null)
        - Inline flow sequences ``[a, b, c]``
        - Block ``- item`` lists
        - ``#`` comments (full-line and inline)

    This is intentionally minimal -- it covers the theme YAML format used by
    the DeckStudio pipeline, not the full YAML specification.
    """
    result: Dict = {}

    # Stack of (indent_level, container_dict) pairs.
    # container_dict is where keys at deeper indents will be written.
    stack: List[Tuple[int, Dict]] = [(-1, result)]
    # When a section header is seen (key: with no value), we tentatively
    # create an empty dict and record it here.  It will be committed to the
    # correct parent when the next line reveals whether children are scalars
    # or list items.
    pending_key: Optional[str] = None
    pending_dict: Dict = {}

    def _flush_pending():
        """Commit the pending section dict into its parent."""
        nonlocal pending_key, pending_dict
        if pending_key is None:
            return
        # The parent is the top of the stack
        _, parent = stack[-1]
        parent[pending_key] = pending_dict
        # Push the new dict onto the stack so deeper keys go into it
        stack.append((pending_indent, pending_dict))
        pending_key = None
        pending_dict = {}

    # We need to track the indent at which the pending key was declared
    pending_indent = 0

    for raw_line in text.splitlines():
        stripped = raw_line.strip()

        # Skip blanks and comment-only lines
        if not stripped or stripped.startswith("#"):
            continue

        stripped = _yaml_strip_comment(stripped)
        if not stripped:
            continue

        indent = len(raw_line) - len(raw_line.lstrip())

        # Pop stack back to the correct parent for this indent level
        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()

        # If we were sitting on a pending section header, decide what to do
        if pending_key is not None:
            if indent > pending_indent:
                # This line is a child of the pending section -- commit it
                _, parent = stack[-1]
                parent[pending_key] = pending_dict
                stack.append((pending_indent, pending_dict))
                pending_key = None
                pending_dict = {}
                # Re-adjust stack: pop anything at or above current indent
                while len(stack) > 1 and indent <= stack[-1][0]:
                    stack.pop()
            else:
                # Same or lesser indent: the pending section had no children;
                # flush it as an empty dict and continue
                _flush_pending()
                while len(stack) > 1 and indent <= stack[-1][0]:
                    stack.pop()

        _, target = stack[-1]

        # List item
        if stripped.startswith("- "):
            item_val = _yaml_coerce(stripped[2:].strip())
            # The target should become a list if it isn't one already.
            # But target is always a dict from the stack.  We need the
            # *parent* dict and the key that points here.  Instead, we
            # accumulate into a list stored under a special key.
            # Simpler approach: convert target from dict to list in the parent.
            if isinstance(target, dict) and not target:
                # Replace target in its parent with a list
                if len(stack) >= 2:
                    parent_dict = stack[-2][1]
                    # Find which key in parent points to target
                    for pk, pv in parent_dict.items():
                        if pv is target:
                            new_list = [item_val]
                            parent_dict[pk] = new_list
                            # Replace stack entry
                            stack[-1] = (stack[-1][0], new_list)
                            break
                else:
                    # Shouldn't happen at root level
                    pass
            elif isinstance(target, list):
                target.append(item_val)
            continue

        # key: value
        colon_idx = stripped.find(":")
        if colon_idx < 0:
            continue

        key = stripped[:colon_idx].strip().rstrip(":")
        rest = stripped[colon_idx + 1:].strip()

        if rest:
            # Scalar or inline list value
            if isinstance(target, dict):
                target[key] = _yaml_coerce(rest)
        else:
            # Section header -- defer until we see the next line's indent
            pending_key = key
            pending_dict = {}
            pending_indent = indent

    # Flush any remaining pending section
    if pending_key is not None:
        _, parent = stack[-1]
        parent[pending_key] = pending_dict

    return result


def _apply_dot_override(lock: Dict, dotted_key: str, value) -> None:
    """Apply a single dotted-path override (e.g. ``canvas.slide_w``) into
    the *lock* dict in place."""
    parts = dotted_key.split(".")
    target = lock
    for part in parts[:-1]:
        if part not in target or not isinstance(target[part], dict):
            target[part] = {}
        target = target[part]
    target[parts[-1]] = value


def _hex_color(value) -> Optional[str]:
    """Extract a normalized ``#RRGGBB`` string, or return ``None``."""
    s = str(value).strip()
    m = re.search(r"#[0-9A-Fa-f]{6}", s)
    return m.group(0).upper() if m else None


def _parse_theme_yaml(text: str) -> Dict:
    """Parse a DeckStudio theme YAML file into a Spec Lock skeleton.

    Expected top-level sections: ``theme``, ``canvas``, ``colors``, ``fonts``,
    ``shape``, ``page_plan``, ``style_tier``, ``forbidden_patterns``.
    """
    raw = _parse_simple_yaml(text)
    lock: Dict = {
        "version": "1.0",
        "locked_at": datetime.now().isoformat(),
        "canvas": dict(SPEC_LOCK_SCHEMA["canvas"]),
        "color": dict(SPEC_LOCK_SCHEMA["color"]),
        "font": {
            "heading": {"family": "", "weight": 700},
            "body":    {"family": "", "weight": 400},
            "mono":    {"family": ""},
        },
        "shape": dict(SPEC_LOCK_SCHEMA["shape"]),
        "page_plan": {
            "total_pages": 10,
            # Deprecated v2.6: SPC pages use simplified single-mode design
            # "cover_mode": "formal",
            # "closing_mode": "formal",
            "rhythm_distribution": {
                "anchor": 0.2, "breathing": 0.3, "dense": 0.5,
            },
        },
        "style_tier": "1",
        "forbidden_patterns": [],
    }

    # ── Canvas ──
    canvas_raw = raw.get("canvas", {})
    if isinstance(canvas_raw, dict):
        if "slide_w" in canvas_raw:
            lock["canvas"]["slide_w"] = int(canvas_raw["slide_w"])
        if "slide_h" in canvas_raw:
            lock["canvas"]["slide_h"] = int(canvas_raw["slide_h"])
        ca = canvas_raw.get("content_area")
        if ca:
            if isinstance(ca, str):
                nums = re.findall(r"\d+", ca)
                if len(nums) == 4:
                    lock["canvas"]["content_area"] = [int(n) for n in nums]
            elif isinstance(ca, list) and len(ca) == 4:
                lock["canvas"]["content_area"] = [int(n) for n in ca]

    # ── Colors ──
    colors_raw = raw.get("colors", {})
    if isinstance(colors_raw, dict):
        for key in SPEC_LOCK_SCHEMA["color"]:
            if key == "forbidden":
                continue
            if key in colors_raw:
                parsed = _hex_color(colors_raw[key])
                if parsed:
                    lock["color"][key] = parsed
        fb = colors_raw.get("forbidden")
        if isinstance(fb, list):
            lock["color"]["forbidden"] = [
                _hex_color(c) or c for c in fb
            ]
        elif isinstance(fb, str) and fb:
            lock["color"]["forbidden"] = [
                _hex_color(c) or c for c in fb.split(",")
            ]

    # ── Fonts ──
    fonts_raw = raw.get("fonts", {})
    if isinstance(fonts_raw, dict):
        for slot in ("heading", "body", "mono"):
            slot_raw = fonts_raw.get(slot, {})
            if isinstance(slot_raw, dict):
                if "family" in slot_raw:
                    lock["font"][slot]["family"] = str(slot_raw["family"])
                if "weight" in slot_raw and slot != "mono":
                    lock["font"][slot]["weight"] = int(slot_raw["weight"])
            elif isinstance(slot_raw, str) and slot_raw:
                # Shorthand: fonts.heading: "Arial"
                lock["font"][slot]["family"] = slot_raw

    # ── Shape ──
    shape_raw = raw.get("shape", {})
    if isinstance(shape_raw, dict):
        if "border_radius" in shape_raw:
            lock["shape"]["border_radius"] = int(shape_raw["border_radius"])
        if "decoration" in shape_raw:
            lock["shape"]["decoration"] = str(shape_raw["decoration"])
        if "accent_line_width" in shape_raw:
            lock["shape"]["accent_line_width"] = int(
                shape_raw["accent_line_width"]
            )
        if "card_stroke_width" in shape_raw:
            lock["shape"]["card_stroke_width"] = float(
                shape_raw["card_stroke_width"]
            )

    # ── Page plan ──
    pp_raw = raw.get("page_plan", {})
    if isinstance(pp_raw, dict):
        if "total_pages" in pp_raw:
            lock["page_plan"]["total_pages"] = int(pp_raw["total_pages"])
        # Deprecated v2.6: SPC pages use simplified single-mode design
        # if "cover_mode" in pp_raw:
        #     lock["page_plan"]["cover_mode"] = str(pp_raw["cover_mode"])
        # if "closing_mode" in pp_raw:
        #     lock["page_plan"]["closing_mode"] = str(pp_raw["closing_mode"])
        rd_raw = pp_raw.get("rhythm_distribution")
        if isinstance(rd_raw, dict):
            for k in ("anchor", "breathing", "dense"):
                if k in rd_raw:
                    lock["page_plan"]["rhythm_distribution"][k] = float(
                        rd_raw[k]
                    )

    # ── Style tier ──
    st = raw.get("style_tier")
    if st is not None:
        lock["style_tier"] = str(st)

    # ── Forbidden patterns ──
    fp = raw.get("forbidden_patterns")
    if isinstance(fp, list):
        lock["forbidden_patterns"] = [str(p) for p in fp]

    return lock


# ── Public API ──

def create_spec_lock(
    theme_yaml_path: str,
    **overrides,
) -> Dict:
    """Load a theme YAML file and produce a Spec Lock dict.

    The YAML file is parsed with a built-in minimal parser (no ``pyyaml``
    required).  After parsing, any keyword arguments whose keys use dotted
    paths (e.g. ``canvas__slide_w=1920`` or via ``--key path.to.field``
    on the CLI) are merged into the result.

    Args:
        theme_yaml_path: Filesystem path to the theme YAML file.
        **overrides: Optional dotted-path overrides (``section.key=value``).

    Returns:
        A complete Spec Lock dict ready for JSON serialization.

    Raises:
        FileNotFoundError: If *theme_yaml_path* does not exist.
        ValueError: If the file is empty or unparseable.
    """
    path = Path(theme_yaml_path)
    if not path.exists():
        raise FileNotFoundError(f"Theme YAML not found: {theme_yaml_path}")

    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise ValueError(f"Theme YAML is empty: {theme_yaml_path}")

    lock = _parse_theme_yaml(text)

    # Apply overrides
    for key, value in overrides.items():
        _apply_dot_override(lock, key, value)

    # Guarantee a timestamp
    if not lock.get("locked_at"):
        lock["locked_at"] = datetime.now().isoformat()

    return lock


def load_spec_lock(json_path: str) -> Dict:
    """Load a previously saved Spec Lock from a JSON file.

    Args:
        json_path: Filesystem path to the ``.json`` Spec Lock file.

    Returns:
        The Spec Lock dict.

    Raises:
        FileNotFoundError: If *json_path* does not exist.
        json.JSONDecodeError: If the file is not valid JSON.
    """
    path = Path(json_path)
    if not path.exists():
        raise FileNotFoundError(f"Spec Lock file not found: {json_path}")

    with open(path, "r", encoding="utf-8") as fh:
        lock = json.load(fh)

    return lock


def validate_against_lock(decisions: Dict, lock: Dict) -> Dict:
    """Validate a set of design decisions against a locked Spec.

    Checks performed:
        - **Color**: referenced colors must exist in the palette; forbidden
          colors must not appear.
        - **Font**: referenced font families must match the locked families.
        - **Bounds**: element rectangles must fit within the content area.
        - **Border radius**: must match the locked value.
        - **Forbidden patterns**: text content must not contain banned strings.

    Each violation carries a ``severity``: ``critical``, ``major``, or
    ``minor``.  The overall ``passed`` flag is ``True`` only when there are
    zero ``critical`` or ``major`` violations.

    Args:
        decisions: Dict of design decisions to check.
        lock: The locked Spec Lock dict.

    Returns:
        Dict with ``passed`` (bool) and ``violations`` (list of dicts).
    """
    violations: List[Dict] = []

    canvas = lock.get("canvas", {})
    content_area = canvas.get("content_area", [40, 100, 1200, 590])
    color_spec = lock.get("color", {})
    font_spec = lock.get("font", {})
    shape_spec = lock.get("shape", {})
    forbidden = lock.get("forbidden_patterns", [])

    # Build the set of allowed colors
    palette_colors: Set[str] = set()
    forbidden_colors: Set[str] = set()
    for ck, cv in color_spec.items():
        if ck == "forbidden":
            if isinstance(cv, list):
                forbidden_colors = {
                    _hex_color(c) or c.upper() for c in cv
                }
        else:
            parsed = _hex_color(cv)
            if parsed:
                palette_colors.add(parsed)

    # Build allowed font families
    allowed_families: Set[str] = set()
    for slot_info in font_spec.values():
        if isinstance(slot_info, dict):
            fam = slot_info.get("family", "")
            if fam:
                allowed_families.add(fam.lower())

    # ── 1. Color checks ──
    colors_used = decisions.get("colors", [])
    if isinstance(colors_used, list):
        for color_ref in colors_used:
            hex_val = _hex_color(color_ref)
            if hex_val:
                if hex_val in forbidden_colors:
                    violations.append({
                        "field": "color",
                        "value": hex_val,
                        "rule": "forbidden_color",
                        "message": (
                            f"Color {hex_val} is in the forbidden list"
                        ),
                        "severity": "critical",
                    })
                elif hex_val not in palette_colors:
                    violations.append({
                        "field": "color",
                        "value": hex_val,
                        "rule": "not_in_palette",
                        "message": (
                            f"Color {hex_val} is not in the locked palette"
                        ),
                        "severity": "major",
                    })

    # ── 2. Font checks ──
    fonts_used = decisions.get("fonts", [])
    if isinstance(fonts_used, list):
        for font_ref in fonts_used:
            if isinstance(font_ref, str) and allowed_families:
                if font_ref.lower() not in allowed_families:
                    violations.append({
                        "field": "font",
                        "value": font_ref,
                        "rule": "font_mismatch",
                        "message": (
                            f"Font '{font_ref}' not in locked families: "
                            f"{sorted(allowed_families)}"
                        ),
                        "severity": "major",
                    })

    # ── 3. Bounds checks ──
    elements = decisions.get("elements", [])
    if isinstance(elements, list):
        ca_x, ca_y, ca_w, ca_h = content_area
        ca_right = ca_x + ca_w
        ca_bottom = ca_y + ca_h

        for idx, elem in enumerate(elements):
            if not isinstance(elem, dict):
                continue
            ex = elem.get("x", 0)
            ey = elem.get("y", 0)
            ew = elem.get("w", 0)
            eh = elem.get("h", 0)
            name = elem.get("name", f"element[{idx}]")

            if ex < ca_x or ey < ca_y:
                violations.append({
                    "field": "bounds",
                    "value": {"name": name, "x": ex, "y": ey},
                    "rule": "out_of_bounds_origin",
                    "message": (
                        f"'{name}' origin ({ex}, {ey}) is outside "
                        f"content area ({ca_x}, {ca_y})"
                    ),
                    "severity": "major",
                })
            if ex + ew > ca_right or ey + eh > ca_bottom:
                violations.append({
                    "field": "bounds",
                    "value": {
                        "name": name,
                        "right": ex + ew,
                        "bottom": ey + eh,
                    },
                    "rule": "out_of_bounds_extent",
                    "message": (
                        f"'{name}' extent ({ex + ew}, {ey + eh}) exceeds "
                        f"content area ({ca_right}, {ca_bottom})"
                    ),
                    "severity": "major",
                })

    # ── 4. Border radius check ──
    locked_radius = shape_spec.get("border_radius")
    radii_used = decisions.get("border_radii", [])
    if locked_radius is not None and isinstance(radii_used, list):
        for r in radii_used:
            if isinstance(r, (int, float)) and r != locked_radius:
                violations.append({
                    "field": "shape",
                    "value": r,
                    "rule": "border_radius_mismatch",
                    "message": (
                        f"Border radius {r} does not match "
                        f"locked value {locked_radius}"
                    ),
                    "severity": "minor",
                })

    # ── 5. Forbidden patterns ──
    texts = decisions.get("texts", [])
    if isinstance(texts, list):
        for text_item in texts:
            if not isinstance(text_item, str):
                continue
            for pattern in forbidden:
                if not isinstance(pattern, str) or not pattern:
                    continue
                if pattern in text_item:
                    violations.append({
                        "field": "text",
                        "value": text_item[:80] + (
                            "..." if len(text_item) > 80 else ""
                        ),
                        "rule": "forbidden_pattern",
                        "message": (
                            f"Text contains forbidden pattern "
                            f"'{pattern}'"
                        ),
                        "severity": "critical",
                    })

    # Aggregate result
    has_critical_or_major = any(
        v["severity"] in ("critical", "major") for v in violations
    )

    return {
        "passed": not has_critical_or_major,
        "violations": violations,
    }


def save_spec_lock(lock: Dict, output_path: str) -> None:
    """Save a Spec Lock dict to a JSON file.

    Parent directories are created automatically.

    Args:
        lock: The Spec Lock dict.
        output_path: Destination file path.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(lock, fh, indent=2, ensure_ascii=False)


# ────────────────────────────────────────────────────────────────────────────
# Module 3: Soul Sentence Validator
# ────────────────────────────────────────────────────────────────────────────

# Hedge words that weaken assertions
_HEDGE_WORDS: List[str] = [
    "可能", "也许", "或许", "大概", "似乎",
]

# Fence-sitting patterns (both...and... without taking a side)
_FENCE_PATTERNS: List[str] = [
    r"既.+又.+",
    r"一方面.+另一方面",
    r"有利.+有弊",
    r"好处.+坏处",
]

# Judgment / assertion markers
_JUDGMENT_WORDS: List[str] = [
    "必须", "应该", "需要", "本质", "核心", "关键",
    "才是", "不是", "就是", "才是", "源于", "取决于",
    "意味着", "决定了", "在于", "是", "有", "能",
    "将", "会", "必然", "绝不", "一定",
]

# Chinese verb indicators (for predicate detection)
# These cover common Chinese predicates used in declarative soul sentences.
_CHINESE_VERBS: List[str] = [
    # Copula / existential
    "是", "有", "在", "为",
    # Modal / auxiliary
    "能", "会", "可", "要", "应", "将", "须", "需",
    # Passive / causative
    "把", "被", "让", "使", "给",
    # Directional / prepositional verbs
    "从", "向", "对", "与", "和",
    # Common action verbs
    "成为", "变成", "产生", "影响", "推动", "决定", "导致", "改变",
    "服务", "创造", "提供", "实现", "帮助", "支持", "构建", "打造",
    "连接", "驱动", "引领", "定义", "塑造", "赋能", "解决", "优化",
    "提升", "包含", "属于", "代表", "源于", "基于", "依托", "围绕",
    "开创", "打破", "建立", "保障", "促进", "加速", "深化", "融合",
    "重构", "颠覆", "释放", "激发", "承载", "塑造", "转化", "落地",
]

# Chinese subject indicators (pronouns, demonstratives, and common topic nouns)
_CHINESE_SUBJECTS: List[str] = [
    # Pronouns
    "我们", "他们", "你们", "我", "你", "他", "她",
    "它", "其", "某",
    # Demonstratives
    "这", "那", "每", "所有", "任何", "每一个",
    # Common topic nouns in business / tech soul sentences
    "数据", "技术", "企业", "用户", "客户", "产品", "平台",
    "创新", "效率", "体验", "价值", "增长", "转型", "智能",
    "未来", "行业", "市场", "组织", "团队", "人才", "品牌",
    "数字化", "人工智能", "AI",
]

# Hard character limit (strict)
_MAX_CHARS_STRICT = 30
# Soft character limit (lenient)
_MAX_CHARS_LENIENT = 50


def validate_soul_sentence(sentence: str) -> Dict:
    """Validate the quality of a soul sentence (灵魂句).

    Rules checked (in order):
        1. Non-empty input
        2. Character count <= 50 lenient / <= 30 strict
        3. No hedge words (可能, 也许, 或许, 大概, 似乎)
        4. No fence-sitting constructions
        5. Presence of a judgment / assertion word
        6. Completeness (detectable subject + predicate)

    Args:
        sentence: The soul sentence string (Chinese text).

    Returns:
        Dict with keys:
            - **valid** (*bool*) -- ``True`` when score >= 6 and no
              critical issues.
            - **score** (*int*) -- 0--10 quality score.
            - **issues** (*list[str]*) -- Problems found.
            - **suggestions** (*list[str]*) -- Improvement recommendations.
    """
    if not sentence or not sentence.strip():
        return {
            "valid": False,
            "score": 0,
            "issues": ["Sentence is empty"],
            "suggestions": [
                "Write a concise, opinionated sentence that captures "
                "the core insight of the deck"
            ],
        }

    text = sentence.strip()
    score = 10
    issues: List[str] = []
    suggestions: List[str] = []

    # ── Character count ──
    char_count = len(text)
    if char_count > _MAX_CHARS_LENIENT:
        score -= 4
        issues.append(
            f"Too long: {char_count} characters "
            f"(maximum {_MAX_CHARS_LENIENT})"
        )
        suggestions.append(
            f"Reduce to at most {_MAX_CHARS_LENIENT} characters; "
            f"ideally {_MAX_CHARS_STRICT} or fewer"
        )
    elif char_count > _MAX_CHARS_STRICT:
        score -= 2
        issues.append(
            f"Length {char_count} exceeds the strict limit of "
            f"{_MAX_CHARS_STRICT} (lenient limit accepted)"
        )
        suggestions.append(
            f"Consider tightening to {_MAX_CHARS_STRICT} characters "
            f"or fewer for maximum impact"
        )

    # ── Hedge words ──
    found_hedges = [hw for hw in _HEDGE_WORDS if hw in text]
    if found_hedges:
        score -= 2 * len(found_hedges)
        issues.append(
            f"Contains hedge word(s): {', '.join(found_hedges)}"
        )
        suggestions.append(
            "Remove hedging language and state the assertion "
            "with confidence"
        )

    # ── Fence-sitting ──
    for pat in _FENCE_PATTERNS:
        if re.search(pat, text):
            score -= 2
            issues.append(
                "Fence-sitting construction detected "
                "(e.g. 既...又... / 一方面...另一方面)"
            )
            suggestions.append(
                "Take a clear stance instead of presenting "
                "both sides equally"
            )
            break

    # ── Judgment / assertion word ──
    has_judgment = any(jw for jw in _JUDGMENT_WORDS if jw in text)
    if not has_judgment:
        score -= 2
        issues.append(
            "No judgment or assertion word detected"
        )
        suggestions.append(
            "Include a decisive word such as: "
            + ", ".join(_JUDGMENT_WORDS[:8])
        )

    # ── Subject + predicate (completeness) ──
    has_subject = any(s for s in _CHINESE_SUBJECTS if s in text)
    has_predicate = any(v for v in _CHINESE_VERBS if v in text)

    if not has_predicate:
        score -= 2
        issues.append("No clear predicate / verb detected")
        suggestions.append(
            "Ensure the sentence contains a verb that forms "
            "a clear predicate"
        )
    if not has_subject and not has_predicate:
        score -= 1
        issues.append("Cannot detect a complete sentence structure")
        suggestions.append(
            "A soul sentence should have an identifiable subject "
            "and predicate"
        )

    # ── Bonus: good length ──
    if 10 <= char_count <= _MAX_CHARS_STRICT:
        score = min(score + 1, 10)

    score = max(0, min(10, score))

    # Determine critical issues
    critical = bool(found_hedges) or char_count > _MAX_CHARS_LENIENT

    return {
        "valid": score >= 6 and not critical,
        "score": score,
        "issues": issues,
        "suggestions": suggestions,
    }


# ────────────────────────────────────────────────────────────────────────────
# Module 4: Narrative Arc Classifier (v1.1 新增)
# ────────────────────────────────────────────────────────────────────────────
# Based on Reagan et al. (2016) "The emotional arcs of stories are dominated
# by six basic shapes" and Freytag's Pyramid for data stories (IEEE VIS 2021).

ARC_TYPES = {
    "rags_to_riches": {
        "label": "灰姑娘型（Rags to Riches）",
        "description": "持续上升的正面弧线。适合：产品发布、增长汇报、愿景展示",
        "tension_pattern": "low_to_high",  # tension increases monotonically
        "function_pattern": ["hook", "context", "evidence", "evidence", "insight", "resolution", "call"],
        "key_trait": "从低起点持续攀升，结尾达到最高点",
    },
    "tragedy": {
        "label": "悲剧型（Tragedy / Riches to Rags）",
        "description": "持续下降的弧线。适合：风险警示、失败复盘、危机分析",
        "tension_pattern": "high_to_low",
        "function_pattern": ["hook", "context", "evidence", "tension", "tension", "resolution"],
        "key_trait": "从高点持续下滑，以警示结尾",
    },
    "man_in_hole": {
        "label": "困境突破型（Man in a Hole）",
        "description": "先下降后上升。适合：问题解决、挑战应对、转型故事",
        "tension_pattern": "rise_fall_rise",
        "function_pattern": ["hook", "context", "tension", "tension", "insight", "evidence", "resolution", "call"],
        "key_trait": "先遇到问题跌入低谷，找到方案后反弹",
    },
    "icarus": {
        "label": "伊卡洛斯型（Icarus / Rise then Fall）",
        "description": "先上升后下降。适合：泡沫分析、过热警示、盛极而衰",
        "tension_pattern": "fall_rise_fall",
        "function_pattern": ["hook", "context", "evidence", "insight", "tension", "tension", "resolution"],
        "key_trait": "看似上升的趋势，但最终遭遇失败",
    },
    "cinderella_complex": {
        "label": "复杂灰姑娘型（Cinderella Complex）",
        "description": "上升-下降-上升。适合：复杂案例、多阶段转型、深度分析",
        "tension_pattern": "rise_fall_rise_fall_rise",
        "function_pattern": ["hook", "context", "tension", "insight", "tension", "insight", "evidence", "resolution", "call"],
        "key_trait": "多次起伏，最终走向正面结局",
    },
    "oedipus": {
        "label": "俄狄浦斯型（Oedipus / Fall then Rise then Fall）",
        "description": "下降-上升-下降。适合：深度警示、复杂风险分析",
        "tension_pattern": "fall_rise_fall_rise_fall",
        "function_pattern": ["hook", "tension", "context", "evidence", "tension", "insight", "tension", "resolution"],
        "key_trait": "起伏交替，以负面结局收尾",
    },
}


def classify_arc(functions: List[str]) -> Dict:
    """Classify the narrative arc shape from a sequence of function labels.

    Maps narrative functions to a tension curve, then identifies the closest
    matching arc type from the 6 archetypes.

    Args:
        functions: Ordered list of narrative function labels.

    Returns:
        Dict with keys:
            - arc_type (str): Best matching arc type key
            - arc_label (str): Chinese label
            - confidence (float): 0-1 match confidence
            - tension_curve (list[float]): Normalized tension values per position
            - all_scores (dict): Score for each arc type
            - recommendation (str): Usage recommendation
    """
    if not functions or len(functions) < 3:
        return {
            "arc_type": "unknown",
            "arc_label": "未知弧型",
            "confidence": 0.0,
            "tension_curve": [],
            "all_scores": {},
            "recommendation": "叙事功能序列过短，无法分类",
        }

    # Map functions to tension values
    # hook=0.5, context=0.3, tension=0.8, insight=0.6, evidence=0.4, resolution=0.2, call=0.9
    TENSION_MAP = {
        "hook": 0.5,
        "context": 0.3,
        "tension": 0.8,
        "insight": 0.6,
        "evidence": 0.4,
        "resolution": 0.2,
        "call": 0.9,
    }

    tension_curve = [TENSION_MAP.get(f.strip().lower(), 0.5) for f in functions]

    # Score against each arc type's expected pattern
    scores = {}
    for arc_key, arc_info in ARC_TYPES.items():
        pattern = arc_info["function_pattern"]
        # Normalize pattern to same length as input
        norm_pattern = _normalize_pattern(pattern, len(functions))
        # Compute similarity
        match_count = sum(
            1 for f, p in zip(functions, norm_pattern)
            if f.strip().lower() == p
        )
        # Tension shape similarity (correlation)
        pattern_tension = [TENSION_MAP.get(p, 0.5) for p in norm_pattern]
        tension_sim = _pearson_correlation(tension_curve, pattern_tension)

        # Combined score: 60% function match, 40% tension shape
        func_score = match_count / len(functions)
        shape_score = max(0, tension_sim)  # only positive correlation counts
        scores[arc_key] = round(func_score * 0.6 + shape_score * 0.4, 3)

    # Find best match
    best_type = max(scores, key=scores.get)
    best_score = scores[best_type]
    best_info = ARC_TYPES[best_type]

    return {
        "arc_type": best_type,
        "arc_label": best_info["label"],
        "confidence": round(best_score, 3),
        "tension_curve": [round(t, 2) for t in tension_curve],
        "all_scores": scores,
        "recommendation": best_info["description"],
    }


def _normalize_pattern(pattern: List[str], target_len: int) -> List[str]:
    """Stretch or compress a pattern to match target length."""
    if len(pattern) == target_len:
        return pattern
    if target_len < len(pattern):
        # Compress: keep first, last, and evenly spaced middle
        indices = [int(i * (len(pattern) - 1) / (target_len - 1)) for i in range(target_len)]
        return [pattern[i] for i in indices]
    # Stretch: duplicate middle elements
    result = list(pattern)
    while len(result) < target_len:
        mid = len(result) // 2
        result.insert(mid, result[mid])
    return result[:target_len]


def _pearson_correlation(x: List[float], y: List[float]) -> float:
    """Compute Pearson correlation coefficient between two lists."""
    n = min(len(x), len(y))
    if n < 2:
        return 0.0
    x = x[:n]
    y = y[:n]
    mean_x = sum(x) / n
    mean_y = sum(y) / n
    cov = sum((xi - mean_x) * (yi - mean_y) for xi, yi in zip(x, y))
    std_x = math.sqrt(sum((xi - mean_x) ** 2 for xi in x))
    std_y = math.sqrt(sum((yi - mean_y) ** 2 for yi in y))
    if std_x == 0 or std_y == 0:
        return 0.0
    return cov / (std_x * std_y)


def _extract_functions_from_text(text: str) -> List[str]:
    """Extract narrative function labels from Ghost Deck markdown text.

    Looks for patterns like 'Narrative Function: hook' or '- **Function**: context'
    in each slide card section.
    """
    functions = []
    for line in text.split("\n"):
        line_lower = line.lower().strip()
        # Match various patterns
        for pattern in [
            r"narrative\s*function\s*[:：]\s*(\w+)",
            r"\*\*function\*\*\s*[:：]\s*(\w+)",
            r"功能\s*[:：]\s*(\w+)",
        ]:
            m = re.search(pattern, line_lower)
            if m:
                fn = m.group(1).strip()
                if fn in _ALL_FUNCTIONS:
                    functions.append(fn)
                break
    return functions


# ────────────────────────────────────────────────────────────────────────────
# CLI helpers: Ghost Deck parsing
# ────────────────────────────────────────────────────────────────────────────

def _extract_functions_from_deck(deck_text: str) -> List[str]:
    """Extract narrative function labels from Ghost Deck Markdown.

    Recognised formats::

        ## [hook] Title text
        ## (hook) Title text
        <!-- function: hook -->
        ---narrative: hook---

    Falls back to splitting the first line by ``>`` or ``-`` if no
    structured labels are found.
    """
    functions: List[str] = []

    # Pattern 1:  ## [function] ... or ## (function) ...
    for m in re.finditer(
        r"^#{1,4}\s*[\[\(]\s*(\w+)\s*[\]\)]",
        deck_text,
        re.MULTILINE,
    ):
        functions.append(m.group(1).strip().lower())

    if functions:
        return functions

    # Pattern 2:  <!-- function: xxx --> or <!-- narrative: xxx -->
    for m in re.finditer(
        r"<!--\s*(?:function|narrative)\s*:\s*(\w+)\s*-->",
        deck_text,
        re.IGNORECASE,
    ):
        functions.append(m.group(1).strip().lower())

    if functions:
        return functions

    # Pattern 3:  ---narrative: xxx---
    for m in re.finditer(
        r"---\s*(?:function|narrative)\s*:\s*(\w+)\s*---",
        deck_text,
        re.IGNORECASE,
    ):
        functions.append(m.group(1).strip().lower())

    if functions:
        return functions

    # Pattern 4:  Lines like "1. hook > Title" or "1 | hook - Title"
    for m in re.finditer(
        r"^\s*\d+\s*[.>|)\-]\s*(\w+)\s*[>\-|]",
        deck_text,
        re.MULTILINE,
    ):
        label = m.group(1).strip().lower()
        if label in _ALL_FUNCTIONS:
            functions.append(label)

    return functions


def _extract_soul_sentence(deck_text: str) -> Optional[str]:
    """Extract the soul sentence from Ghost Deck Markdown.

    Search order:
        1. Lines starting with ``>`` (block-quote) -- first one wins
        2. A heading containing "soul" / "灵魂" followed by the next
           non-empty line
        3. First non-empty, non-heading line (fallback)
    """
    lines = deck_text.strip().splitlines()

    # 1. Block-quote
    for line in lines:
        stripped = line.strip()
        if stripped.startswith(">"):
            content = stripped.lstrip("> ").strip()
            if content and len(content) > 5:
                return content

    # 2. Soul section
    for i, line in enumerate(lines):
        if re.search(r"soul|灵魂|灵魂句", line, re.IGNORECASE):
            for j in range(i + 1, min(i + 5, len(lines))):
                candidate = lines[j].strip().lstrip("#> ").strip()
                if candidate and len(candidate) > 5:
                    return candidate

    # 3. First substantial line
    for line in lines:
        stripped = line.strip()
        if (stripped
                and not stripped.startswith("#")
                and not stripped.startswith("---")
                and not stripped.startswith("<!--")
                and len(stripped) > 5):
            return stripped

    return None


# ────────────────────────────────────────────────────────────────────────────
# CLI entry point
# ────────────────────────────────────────────────────────────────────────────

def _print_json(data, indent: int = 2) -> None:
    """Pretty-print a dict as JSON to stdout."""
    print(json.dumps(data, indent=indent, ensure_ascii=False))


def _cmd_validate_arc(args) -> None:
    """CLI handler for ``validate-arc``."""
    deck_path = Path(args.deck_file)
    if not deck_path.exists():
        print(f"Error: File not found: {args.deck_file}", file=sys.stderr)
        sys.exit(1)

    deck_text = deck_path.read_text(encoding="utf-8")
    functions = _extract_functions_from_deck(deck_text)

    if not functions:
        print(
            "Error: No narrative functions found in the Ghost Deck.\n"
            "Expected formats:\n"
            "  ## [hook] Opening slide\n"
            "  ## [context] Background\n"
            "  <!-- function: tension -->\n"
            "  ---narrative: insight---",
            file=sys.stderr,
        )
        sys.exit(1)

    result = validate_arc(functions)
    score = arc_score(functions)
    flat = detect_flat_arcs(functions)

    result["arc_score"] = score
    result["functions"] = functions
    result["flat_arcs"] = [
        {"start": s, "end": e, "function": f} for s, e, f in flat
    ]

    if args.json:
        _print_json(result)
    else:
        status = "VALID" if result["valid"] else "INVALID"
        print(f"Narrative Arc Validation: {status}")
        print(f"Slides: {len(functions)}    Score: {score:.2f}")
        print(f"Sequence: {' -> '.join(functions)}")
        print()

        if result["errors"]:
            print("ERRORS:")
            for err in result["errors"]:
                print(f"  [x] {err}")
            print()

        if result["warnings"]:
            print("WARNINGS:")
            for warn in result["warnings"]:
                print(f"  [!] {warn}")
            print()

        if flat:
            print("FLAT ARCS (3+ consecutive identical):")
            for start, end, fn in flat:
                print(f"  Positions {start}-{end}: '{fn}'")
            print()

        if result["transitions"]:
            print("TRANSITIONS:")
            for t in result["transitions"]:
                mark = "ok" if t["valid"] else "FAIL"
                print(f"  [{mark:>4}] {t['from']} -> {t['to']}")

    if not result["valid"]:
        sys.exit(1)


def _cmd_create_lock(args) -> None:
    """CLI handler for ``create-lock``."""
    theme_path = args.theme_file
    overrides: Dict[str, str] = {}
    if args.override:
        for item in args.override:
            if "=" in item:
                k, v = item.split("=", 1)
                overrides[k.strip()] = v.strip()

    try:
        lock = create_spec_lock(theme_path, **overrides)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    output = args.output
    if not output:
        base = Path(theme_path).stem
        output = f"{base}-spec-lock.json"

    save_spec_lock(lock, output)

    if args.json:
        _print_json(lock)
    else:
        print(f"Spec Lock created: {output}")
        print(f"  Version:    {lock.get('version', 'N/A')}")
        print(f"  Locked at:  {lock.get('locked_at', 'N/A')}")
        canvas = lock.get("canvas", {})
        print(
            f"  Canvas:     {canvas.get('slide_w', '?')}x"
            f"{canvas.get('slide_h', '?')}"
        )
        color = lock.get("color", {})
        print(f"  Primary:    {color.get('primary', 'N/A')}")
        print(f"  Accent:     {color.get('accent', 'N/A')}")
        font = lock.get("font", {})
        heading = font.get("heading", {})
        body = font.get("body", {})
        print(
            f"  Fonts:      {heading.get('family', 'N/A')} / "
            f"{body.get('family', 'N/A')}"
        )
        print(f"  Style tier: {lock.get('style_tier', 'N/A')}")
        pp = lock.get("page_plan", {})
        print(f"  Pages:      {pp.get('total_pages', 'N/A')}")


def _cmd_validate_lock(args) -> None:
    """CLI handler for ``validate-lock``."""
    try:
        decisions = load_spec_lock(args.decisions_file)
        lock = load_spec_lock(args.spec_lock_file)
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    result = validate_against_lock(decisions, lock)

    if args.json:
        _print_json(result)
    else:
        status = "PASSED" if result["passed"] else "FAILED"
        print(f"Spec Lock Validation: {status}")
        n = len(result["violations"])
        print(f"Violations: {n}")
        print()

        if result["violations"]:
            for v in result["violations"]:
                sev = v.get("severity", "?").upper()
                print(f"  [{sev:>8}] ({v.get('rule', '?')}) "
                      f"{v.get('message', '')}")
                print(f"            Field: {v.get('field', '?')}  "
                      f"Value: {v.get('value', '?')}")
                print()

    if not result["passed"]:
        sys.exit(1)


def _cmd_check_soul(args) -> None:
    """CLI handler for ``check-soul``."""
    deck_path = Path(args.deck_file)
    if not deck_path.exists():
        print(f"Error: File not found: {args.deck_file}", file=sys.stderr)
        sys.exit(1)

    deck_text = deck_path.read_text(encoding="utf-8")
    sentence = _extract_soul_sentence(deck_text)

    if not sentence:
        print(
            "Error: No soul sentence found in the Ghost Deck.\n"
            "Add a block-quote line (e.g. '> Your soul sentence here')\n"
            "or a '## Soul Sentence' section.",
            file=sys.stderr,
        )
        sys.exit(1)

    result = validate_soul_sentence(sentence)
    result["sentence"] = sentence
    result["char_count"] = len(sentence)

    if args.json:
        _print_json(result)
    else:
        print(f"Soul Sentence: \"{sentence}\"")
        print(
            f"Characters: {result['char_count']}    "
            f"Score: {result['score']}/10    "
            f"Status: {'VALID' if result['valid'] else 'INVALID'}"
        )
        print()

        if result["issues"]:
            print("ISSUES:")
            for issue in result["issues"]:
                print(f"  [x] {issue}")
            print()

        if result["suggestions"]:
            print("SUGGESTIONS:")
            for sug in result["suggestions"]:
                print(f"  [>] {sug}")

    if not result["valid"]:
        sys.exit(1)


def _cmd_classify_arc(args) -> None:
    """CLI handler for ``classify-arc``."""
    deck_path = Path(args.deck_file)
    if not deck_path.exists():
        print(f"Error: File not found: {args.deck_file}", file=sys.stderr)
        sys.exit(1)

    deck_text = deck_path.read_text(encoding="utf-8")

    # Try the standard deck extraction first, then the text-based one
    functions = _extract_functions_from_deck(deck_text)
    if not functions:
        functions = _extract_functions_from_text(deck_text)

    if not functions:
        print(
            "Error: No narrative functions found in the Ghost Deck.\n"
            "Expected formats:\n"
            "  ## [hook] Opening slide\n"
            "  ## [context] Background\n"
            "  <!-- function: tension -->\n"
            "  Narrative Function: insight\n"
            "  **Function**: evidence",
            file=sys.stderr,
        )
        sys.exit(1)

    result = classify_arc(functions)
    result["functions"] = functions

    if args.json:
        _print_json(result)
    else:
        print(f"Narrative Arc Classification")
        print(f"{'=' * 40}")
        print(f"Detected Arc: {result['arc_label']}")
        print(f"Arc Type Key: {result['arc_type']}")
        print(f"Confidence:   {result['confidence']:.1%}")
        print(f"Functions:    {' -> '.join(functions)}")
        print(f"Tension Curve: {result['tension_curve']}")
        print()
        print(f"Recommendation: {result['recommendation']}")
        print()

        if result["all_scores"]:
            print("ALL ARC SCORES:")
            sorted_scores = sorted(
                result["all_scores"].items(),
                key=lambda x: x[1],
                reverse=True,
            )
            for arc_key, score in sorted_scores:
                arc_label = ARC_TYPES[arc_key]["label"]
                marker = " <-- best" if arc_key == result["arc_type"] else ""
                print(f"  {arc_key:22s} {score:.3f}  {arc_label}{marker}")


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="narrative_engine",
        description=(
            "Narrative Engine v" + __version__ + " -- "
            "Arc validation, Spec Lock materialization, "
            "soul sentence verification, and arc classification "
            "for DeckStudio-Den."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command", help="Operation")

    # ── validate-arc ──
    arc_parser = subparsers.add_parser(
        "validate-arc",
        help="Validate narrative arc from a Ghost Deck file",
    )
    arc_parser.add_argument(
        "deck_file",
        help="Path to the Ghost Deck Markdown file",
    )
    arc_parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON",
    )

    # ── create-lock ──
    lock_parser = subparsers.add_parser(
        "create-lock",
        help="Create a Spec Lock from a theme YAML file",
    )
    lock_parser.add_argument(
        "theme_file",
        help="Path to the theme YAML file",
    )
    lock_parser.add_argument(
        "-o", "--output",
        help="Output JSON file path (default: <theme>-spec-lock.json)",
    )
    lock_parser.add_argument(
        "--override",
        action="append",
        metavar="key=value",
        help="Override a spec field (e.g. canvas.slide_w=1920). "
             "May be repeated.",
    )
    lock_parser.add_argument(
        "--json",
        action="store_true",
        help="Also print the full Spec Lock JSON to stdout",
    )

    # ── validate-lock ──
    vlock_parser = subparsers.add_parser(
        "validate-lock",
        help="Validate design decisions against a Spec Lock",
    )
    vlock_parser.add_argument(
        "decisions_file",
        help="Path to the design decisions JSON file",
    )
    vlock_parser.add_argument(
        "spec_lock_file",
        help="Path to the Spec Lock JSON file",
    )
    vlock_parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON",
    )

    # ── check-soul ──
    soul_parser = subparsers.add_parser(
        "check-soul",
        help="Validate soul sentence from a Ghost Deck file",
    )
    soul_parser.add_argument(
        "deck_file",
        help="Path to the Ghost Deck Markdown file",
    )
    soul_parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON",
    )

    # ── classify-arc ──
    classify_parser = subparsers.add_parser(
        "classify-arc",
        help="Classify narrative arc type from a Ghost Deck file",
    )
    classify_parser.add_argument(
        "deck_file",
        help="Path to the Ghost Deck Markdown file",
    )
    classify_parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON",
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    dispatch = {
        "validate-arc":  _cmd_validate_arc,
        "create-lock":   _cmd_create_lock,
        "validate-lock": _cmd_validate_lock,
        "check-soul":    _cmd_check_soul,
        "classify-arc":  _cmd_classify_arc,
    }

    handler = dispatch.get(args.command)
    if handler:
        handler(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
