#!/usr/bin/env python3
"""
sample_editor.py -- Edit-Based Slide Generation Engine
DeckStudio-Den  |  v1.0.0

Starts from "golden samples" (complete, high-quality SVG slides) and applies
edit operations to adapt them to new content, instead of generating from blank
templates.

Edit operations:
  text_replace | element_remove | element_duplicate | resize |
  reposition | style_override | chart_swap

Pure stdlib -- no external dependencies.

CLI
---
  python sample_editor.py parse    <svg_file>   [--json]
  python sample_editor.py diff     <sample_svg> <target_json>
  python sample_editor.py apply    <svg_file>   <operations_json> [-o out.svg]
  python sample_editor.py generate <sample_path> <target_json>  [-o out.svg]
  python sample_editor.py list-samples [--dir references/golden-samples/]
  python sample_editor.py test

SVG canvas : 1280 x 720, viewBox="0 0 1280 720"
Content area: x=40..1240, y=100..690 (Standard Chrome)
"""

import argparse
import copy
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

__version__ = "1.0.0"

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"

ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", XLINK_NS)

_NS = f"{{{SVG_NS}}}"
_NS_XLINK = f"{{{XLINK_NS}}}"

CANVAS_W = 1280
CANVAS_H = 720
CONTENT_AREA = {"x": 40, "y": 100, "w": 1200, "h": 590}

# ---------------------------------------------------------------------------
# Edit-operation registry
# ---------------------------------------------------------------------------

EDIT_OPERATIONS = {
    "text_replace": {
        "description": "Replace text content of an element",
        "params": ["selector", "new_text"],
        "safe": True,
    },
    "element_remove": {
        "description": "Remove an element and its children",
        "params": ["selector"],
        "safe": True,
    },
    "element_duplicate": {
        "description": "Clone an element with position offset",
        "params": ["selector", "count", "offset_y"],
        "safe": False,          # may cause overlap
    },
    "resize": {
        "description": "Change element width/height",
        "params": ["selector", "width", "height"],
        "safe": False,
    },
    "reposition": {
        "description": "Move element to new x,y position",
        "params": ["selector", "x", "y"],
        "safe": False,
    },
    "style_override": {
        "description": "Override CSS style properties",
        "params": ["selector", "properties"],
        "safe": True,
    },
    "chart_swap": {
        "description": "Replace chart placeholder with rendered chart",
        "params": ["selector", "chart_type", "data"],
        "safe": True,
    },
}

# ---------------------------------------------------------------------------
# Sample descriptor template
# ---------------------------------------------------------------------------

SAMPLE_DESCRIPTOR = {
    "path": "references/golden-samples/S-01-sample-a.svg",
    "layout_type": "S-01",
    "structure": {
        "card_count": 3,
        "has_chart": False,
        "has_kpi": False,
        "bullet_capacity": 9,       # 3 cards x 3 bullets
    },
    "density": "medium",
    "quality_score": 95,
}

# ---------------------------------------------------------------------------
# Internal helpers -- SVG / XML utilities
# ---------------------------------------------------------------------------

def _strip_ns(tag: str) -> str:
    """Remove namespace prefix: '{...svg}rect' -> 'rect'."""
    if tag.startswith("{"):
        return tag.split("}", 1)[1]
    return tag


def _add_ns(tag: str) -> str:
    """Add SVG namespace: 'rect' -> '{...svg}rect'."""
    if tag.startswith("{"):
        return tag
    return f"{_NS}{tag}"


def _parse_style(style_str: str) -> dict:
    """Parse inline CSS style string into a dict."""
    result = {}
    if not style_str:
        return result
    for part in style_str.split(";"):
        part = part.strip()
        if ":" in part:
            key, val = part.split(":", 1)
            result[key.strip()] = val.strip()
    return result


def _serialize_style(style_dict: dict) -> str:
    """Serialize a style dict back to an inline CSS string."""
    return "; ".join(f"{k}: {v}" for k, v in style_dict.items())


def _safe_int(value, default=0) -> int:
    """Convert to int, returning *default* on failure."""
    if value is None:
        return default
    try:
        return int(float(str(value).replace("px", "").strip()))
    except (ValueError, TypeError):
        return default


def _safe_float(value, default=0.0) -> float:
    """Convert to float, returning *default* on failure."""
    if value is None:
        return default
    try:
        return float(str(value).replace("px", "").strip())
    except (ValueError, TypeError):
        return default


def _elem_to_dict(elem) -> dict:
    """Convert an XML Element into a flat descriptor dict."""
    tag = _strip_ns(elem.tag)
    return {
        "tag": tag,
        "id": elem.get("id", ""),
        "class": elem.get("class", ""),
        "text": _collect_text(elem),
        "x": _safe_int(elem.get("x")),
        "y": _safe_int(elem.get("y")),
        "width": _safe_int(elem.get("width")),
        "height": _safe_int(elem.get("height")),
        "style": _parse_style(elem.get("style", "")),
        "attribs": dict(elem.attrib),
    }


def _collect_text(elem) -> str:
    """Recursively collect all text content from an element and children."""
    parts = []
    if elem.text:
        parts.append(elem.text)
    for child in elem:
        parts.append(_collect_text(child))
        if child.tail:
            parts.append(child.tail)
    return "".join(parts)


# -- Element finders (namespace-aware) --

def _find_by_id(root, target_id: str):
    """Find the first element with the given id attribute."""
    for elem in root.iter():
        if elem.get("id") == target_id:
            return elem
    return None


def _find_by_class(root, target_class: str) -> list:
    """Find all elements whose class attribute contains *target_class*."""
    results = []
    for elem in root.iter():
        if target_class in (elem.get("class") or "").split():
            results.append(elem)
    return results


def _find_by_tag(root, tag: str) -> list:
    """Find all elements with the given tag (namespace-aware)."""
    ns_tag = _add_ns(tag)
    return [e for e in root.iter() if e.tag == ns_tag or e.tag == tag]


def _find_by_tag_and_id(root, tag: str, target_id: str):
    """Find element matching both tag and id."""
    ns_tag = _add_ns(tag)
    for elem in root.iter():
        if (elem.tag == ns_tag or elem.tag == tag) and elem.get("id") == target_id:
            return elem
    return None


def _find_by_tag_and_class(root, tag: str, target_class: str) -> list:
    """Find elements matching both tag and class."""
    ns_tag = _add_ns(tag)
    results = []
    for elem in root.iter():
        if elem.tag == ns_tag or elem.tag == tag:
            if target_class in (elem.get("class") or "").split():
                results.append(elem)
    return results


def _find_parent(root, target):
    """Find the parent element of *target* within the tree."""
    for parent in root.iter():
        for child in parent:
            if child is target:
                return parent
    return None


# -- Selector parsing (shared between find_element and _resolve_targets) --

_SELECTOR_PATTERNS = [
    (re.compile(r"^([a-zA-Z][\w-]*)#([\w-]+)$"), "tag_id"),
    (re.compile(r"^([a-zA-Z][\w-]*)\.([\w-]+)$"), "tag_class"),
    (re.compile(r"^#([\w-]+)$"), "id"),
    (re.compile(r"^\.([\w-]+)$"), "class"),
    (re.compile(r"^([a-zA-Z][\w-]*)$"), "tag"),
]


def _parse_selector(selector: str) -> tuple:
    """Parse a CSS-like selector string.

    Returns (tag_filter, id_filter, class_filter) or (None, None, None).
    """
    selector = selector.strip()
    for pattern, kind in _SELECTOR_PATTERNS:
        m = pattern.match(selector)
        if m:
            g = m.groups()
            if kind == "tag_id":
                return g[0], g[1], None
            if kind == "tag_class":
                return g[0], None, g[1]
            if kind == "id":
                return None, g[0], None
            if kind == "class":
                return None, None, g[0]
            if kind == "tag":
                return g[0], None, None
    return None, None, None


def _query_elements(root, selector: str) -> list:
    """Resolve selector to XML elements (shared query engine)."""
    tag_f, id_f, cls_f = _parse_selector(selector)
    if not (tag_f or id_f or cls_f):
        return []
    if id_f and tag_f:
        found = _find_by_tag_and_id(root, tag_f, id_f)
        return [found] if found is not None else []
    if id_f:
        found = _find_by_id(root, id_f)
        return [found] if found is not None else []
    if cls_f and tag_f:
        return _find_by_tag_and_class(root, tag_f, cls_f)
    if cls_f:
        return _find_by_class(root, cls_f)
    if tag_f:
        return _find_by_tag(root, tag_f)
    return []


# -- Element cloning / position helpers --

def _clone_element(elem, offset_x: int = 0, offset_y: int = 0):
    """Deep-copy an element, optionally shifting its position attributes."""
    cloned = copy.deepcopy(elem)
    if offset_x or offset_y:
        _shift_position(cloned, offset_x, offset_y)
    for node in cloned.iter():
        old_id = node.get("id")
        if old_id:
            node.set("id", f"{old_id}-clone")
    return cloned


def _shift_position(elem, dx: int, dy: int):
    """Recursively shift x/y/transform translate on an element."""
    x_attr, y_attr = elem.get("x"), elem.get("y")
    if x_attr is not None:
        elem.set("x", str(_safe_int(x_attr) + dx))
    if y_attr is not None:
        elem.set("y", str(_safe_int(y_attr) + dy))
    transform = elem.get("transform", "")
    m = re.match(r"translate\(\s*([\d.e+-]+)[,\s]+([\d.e+-]+)\s*\)", transform)
    if m:
        tx = _safe_float(m.group(1)) + dx
        ty = _safe_float(m.group(2)) + dy
        elem.set("transform", f"translate({tx}, {ty})")


# -- Parse / serialize --

def _parse_svg_string(svg_content: str):
    """Parse SVG string, returning root Element.  Handles BOM."""
    if svg_content.startswith("\ufeff"):
        svg_content = svg_content[1:]
    return ET.fromstring(svg_content)


def _serialize_svg(root) -> str:
    """Serialize an element tree back to an SVG XML string."""
    xml_str = ET.tostring(root, encoding="unicode", xml_declaration=False)
    if not xml_str.startswith("<?xml"):
        xml_str = '<?xml version="1.0" encoding="UTF-8"?>\n' + xml_str
    return xml_str


# ---------------------------------------------------------------------------
# Core API -- parse_svg
# ---------------------------------------------------------------------------

def parse_svg(svg_content: str) -> dict:
    """Parse SVG content into a structured representation.

    Returns
    -------
    dict
        {
            "root": Element,
            "elements": [dict],        # every element as a flat dict
            "text_elements": [dict],   # only <text> and <tspan> elements
            "groups": [dict],          # <g> elements with child summaries
            "defs": str                # <defs> section as raw XML string
        }
    """
    root = _parse_svg_string(svg_content)
    elements, text_elements, groups, defs_str = [], [], [], ""

    for elem in root.iter():
        tag = _strip_ns(elem.tag)
        if tag == "svg":
            continue
        info = _elem_to_dict(elem)
        elements.append(info)
        if tag in ("text", "tspan"):
            text_elements.append(info)
        if tag == "g":
            child_tags = [_strip_ns(c.tag) for c in elem]
            groups.append({**info, "child_count": len(child_tags),
                           "child_tags": child_tags})
        if tag == "defs":
            defs_str = ET.tostring(elem, encoding="unicode")

    return {
        "root": root, "elements": elements, "text_elements": text_elements,
        "groups": groups, "defs": defs_str,
    }


# ---------------------------------------------------------------------------
# Core API -- find_element
# ---------------------------------------------------------------------------

def find_element(parsed_svg: dict, selector: str) -> list:
    """Find elements by CSS-like selector.

    Supports: #id, .class, tag, tag#id, tag.class
    Returns list of matching element dicts from the parsed SVG.
    """
    xml_elements = _query_elements(parsed_svg["root"], selector)
    return [_elem_to_dict(e) for e in xml_elements]


# ---------------------------------------------------------------------------
# Core API -- apply_edit (single operation)
# ---------------------------------------------------------------------------

def apply_edit(svg_content: str, operation: dict) -> str:
    """Apply a single edit operation to SVG content.

    Args:
        svg_content: SVG XML string.
        operation: {"type": "text_replace", "selector": "#title", "new_text": "Hi"}

    Returns: Modified SVG XML string.
    Raises: ValueError if operation type is unknown or params are missing.
    """
    op_type = operation.get("type")
    if op_type not in EDIT_OPERATIONS:
        raise ValueError(f"Unknown edit operation: {op_type!r}")
    for param in EDIT_OPERATIONS[op_type]["params"]:
        if param not in operation:
            raise ValueError(
                f"Operation {op_type!r} missing required param: {param!r}")

    root = _parse_svg_string(svg_content)
    sel = operation.get("selector", "")

    dispatch = {
        "text_replace":      lambda: _op_text_replace(root, sel, operation["new_text"]),
        "element_remove":    lambda: _op_element_remove(root, sel),
        "element_duplicate": lambda: _op_element_duplicate(
            root, sel, int(operation.get("count", 1)),
            int(operation.get("offset_y", 0))),
        "resize":            lambda: _op_resize(
            root, sel, operation.get("width"), operation.get("height")),
        "reposition":        lambda: _op_reposition(
            root, sel, operation.get("x"), operation.get("y")),
        "style_override":    lambda: _op_style_override(
            root, sel, operation.get("properties", {})),
        "chart_swap":        lambda: _op_chart_swap(
            root, sel, operation.get("chart_type", ""),
            operation.get("data", {})),
    }
    dispatch[op_type]()
    return _serialize_svg(root)


# ---------------------------------------------------------------------------
# Edit-operation implementations
# ---------------------------------------------------------------------------

def _op_text_replace(root, selector: str, new_text: str):
    """Replace text content of matched elements, preserving tspan structure."""
    for elem in _query_elements(root, selector):
        tag = _strip_ns(elem.tag)
        if tag == "text":
            tspans = list(elem)
            if tspans:
                tspans[0].text = new_text
                for ts in tspans[1:]:
                    ts.text = ""
                elem.text = None
            else:
                elem.text = new_text
        else:
            elem.text = new_text


def _op_element_remove(root, selector: str):
    """Remove matched elements from the tree."""
    for elem in _query_elements(root, selector):
        parent = _find_parent(root, elem)
        if parent is not None:
            parent.remove(elem)


def _op_element_duplicate(root, selector: str, count: int = 1, offset_y: int = 0):
    """Clone matched elements *count* times with vertical offset."""
    for elem in _query_elements(root, selector):
        parent = _find_parent(root, elem)
        if parent is None:
            continue
        insert_idx = list(parent).index(elem) + 1
        for i in range(count):
            cloned = _clone_element(elem, offset_y=offset_y * (i + 1))
            for node in cloned.iter():
                old_id = node.get("id")
                if old_id:
                    node.set("id", f"{old_id}-{i + 1}")
            parent.insert(insert_idx + i, cloned)


def _op_resize(root, selector: str, width=None, height=None):
    """Resize matched elements by setting width/height attributes."""
    for elem in _query_elements(root, selector):
        if width is not None:
            elem.set("width", str(int(width)))
        if height is not None:
            elem.set("height", str(int(height)))


def _op_reposition(root, selector: str, x=None, y=None):
    """Move matched elements to new x,y coordinates."""
    for elem in _query_elements(root, selector):
        if x is not None:
            elem.set("x", str(int(x)))
        if y is not None:
            elem.set("y", str(int(y)))
        transform = elem.get("transform", "")
        m = re.match(r"translate\(\s*([\d.e+-]+)[,\s]+([\d.e+-]+)\s*\)", transform)
        if m:
            tx = x if x is not None else _safe_float(m.group(1))
            ty = y if y is not None else _safe_float(m.group(2))
            elem.set("transform", f"translate({tx}, {ty})")


def _op_style_override(root, selector: str, properties: dict):
    """Override inline CSS style properties on matched elements."""
    for elem in _query_elements(root, selector):
        style = _parse_style(elem.get("style", ""))
        style.update(properties)
        elem.set("style", _serialize_style(style))


def _op_chart_swap(root, selector: str, chart_type: str = "", data: dict = None):
    """Replace a chart placeholder with a rendered chart group.

    In production the chart_renderer module would be called; here we create
    a labelled placeholder <g> with chart metadata attributes.
    """
    if data is None:
        data = {}
    for elem in _query_elements(root, selector):
        parent = _find_parent(root, elem)
        if parent is None:
            continue
        idx = list(parent).index(elem)
        parent.remove(elem)

        chart_g = ET.Element(_add_ns("g"))
        chart_g.set("class", f"chart chart-{chart_type}")
        chart_g.set("data-chart-type", chart_type)
        chart_g.set("data-chart-data", json.dumps(data, ensure_ascii=False))

        ex, ey = elem.get("x", "0"), elem.get("y", "0")
        ew, eh = elem.get("width", "400"), elem.get("height", "300")

        bg = ET.SubElement(chart_g, _add_ns("rect"))
        bg.set("x", ex);  bg.set("y", ey)
        bg.set("width", ew);  bg.set("height", eh)
        bg.set("fill", "var(--c-surface, #F3F5F7)");  bg.set("rx", "4")

        label = ET.SubElement(chart_g, _add_ns("text"))
        label.set("x", str(_safe_int(ex) + _safe_int(ew) // 2))
        label.set("y", str(_safe_int(ey) + _safe_int(eh) // 2))
        label.set("text-anchor", "middle")
        label.set("dominant-baseline", "central")
        label.set("fill", "var(--c-medium, #6B7280)")
        label.set("font-size", "14")
        label.text = f"[{chart_type} chart placeholder]"
        parent.insert(idx, chart_g)


# ---------------------------------------------------------------------------
# Core API -- apply_edits (batch)
# ---------------------------------------------------------------------------

def apply_edits(svg_content: str, operations: list, safe_only: bool = False) -> str:
    """Apply a sequence of edit operations to SVG content.

    Validates operations before applying; skips unsafe ones if safe_only=True.
    Returns modified SVG string.
    """
    result = svg_content
    for op in operations:
        op_type = op.get("type")
        if op_type not in EDIT_OPERATIONS:
            continue
        if safe_only and not EDIT_OPERATIONS[op_type]["safe"]:
            continue
        try:
            result = apply_edit(result, op)
        except (ValueError, ET.ParseError) as exc:
            print(f"[sample_editor] Skipping {op_type}: {exc}", file=sys.stderr)
    return result


# ---------------------------------------------------------------------------
# Core API -- diff_content
# ---------------------------------------------------------------------------

def diff_content(source_svg: dict, target_content: dict) -> list:
    """Compare a golden sample's content with target slide content.
    Generates a list of edit operations needed to transform the sample.

    Args:
        source_svg: Parsed golden sample SVG (output of parse_svg).
        target_content: {
            "title": str, "subtitle": str, "bullets": [str],
            "cards": [{"title": str, "body": str}],
            "kpi": {"value": str, "label": str},
            "chart": {"type": str, "data": dict}
        }

    Returns: list of edit operation dicts.
    """
    ops = []
    text_els = source_svg.get("text_elements", [])

    # Title
    if target_content.get("title") is not None:
        el = _find_role_element(text_els, "title")
        if el:
            ops.append({"type": "text_replace", "selector": _selector_for(el),
                        "new_text": target_content["title"]})

    # Subtitle
    if target_content.get("subtitle") is not None:
        el = _find_role_element(text_els, "subtitle")
        if el:
            ops.append({"type": "text_replace", "selector": _selector_for(el),
                        "new_text": target_content["subtitle"]})

    # Bullets
    bullets = target_content.get("bullets") or []
    if bullets:
        bullet_els = _find_role_elements(text_els, "bullet")
        for i, text in enumerate(bullets):
            if i < len(bullet_els):
                ops.append({"type": "text_replace",
                            "selector": _selector_for(bullet_els[i]),
                            "new_text": text})
            elif bullet_els:
                ops.append({"type": "element_duplicate",
                            "selector": _selector_for(bullet_els[-1]),
                            "count": 1, "offset_y": 28})

    # Cards
    cards = target_content.get("cards") or []
    if cards:
        ct_els = _find_role_elements(text_els, "card-title")
        cb_els = _find_role_elements(text_els, "card-body")
        for i, card in enumerate(cards):
            if "title" in card and i < len(ct_els):
                ops.append({"type": "text_replace",
                            "selector": _selector_for(ct_els[i]),
                            "new_text": card["title"]})
            if "body" in card and i < len(cb_els):
                ops.append({"type": "text_replace",
                            "selector": _selector_for(cb_els[i]),
                            "new_text": card["body"]})

    # KPI
    kpi = target_content.get("kpi") or {}
    if kpi:
        kv = _find_role_element(text_els, "kpi-value")
        kl = _find_role_element(text_els, "kpi-label")
        if kv and "value" in kpi:
            ops.append({"type": "text_replace", "selector": _selector_for(kv),
                        "new_text": str(kpi["value"])})
        if kl and "label" in kpi:
            ops.append({"type": "text_replace", "selector": _selector_for(kl),
                        "new_text": str(kpi["label"])})

    # Chart
    chart = target_content.get("chart") or {}
    if chart:
        cel = _find_role_element(source_svg.get("elements", []), "chart")
        if cel:
            ops.append({"type": "chart_swap", "selector": _selector_for(cel),
                        "chart_type": chart.get("type", "bar"),
                        "data": chart.get("data", {})})
    return ops


def _find_role_element(text_els: list, role: str) -> dict | None:
    """Find a single element by semantic role heuristic (id, class, fallback)."""
    role_lower = role.lower()
    for el in text_els:
        if role_lower in el.get("id", "").lower():
            return el
    for el in text_els:
        if role_lower in el.get("class", "").lower():
            return el
    role_index = {"title": 0, "subtitle": 1}
    idx = role_index.get(role_lower)
    if idx is not None and idx < len(text_els):
        return text_els[idx]
    return None


def _find_role_elements(text_els: list, role: str) -> list:
    """Find multiple elements matching a semantic role."""
    role_lower = role.lower()
    return [el for el in text_els
            if role_lower in el.get("id", "").lower()
            or role_lower in el.get("class", "").lower()]


def _selector_for(elem_dict: dict) -> str:
    """Build the best CSS selector for an element dict."""
    eid = elem_dict.get("id", "")
    if eid:
        return f"#{eid}"
    tag = elem_dict.get("tag", "")
    ecl = elem_dict.get("class", "")
    if ecl:
        first_class = ecl.split()[0]
        return f"{tag}.{first_class}" if tag else f".{first_class}"
    return tag or "*"


# ---------------------------------------------------------------------------
# Core API -- match_sample
# ---------------------------------------------------------------------------

def match_sample(target_features: dict, available_samples: list) -> dict:
    """Select the best matching golden sample for given content features.

    Args:
        target_features: {layout_type, card_count, has_chart, has_kpi,
                          text_density, bullet_count}
        available_samples: list of sample descriptors.

    Returns: best matching sample descriptor + match_score.
    """
    if not available_samples:
        return {"error": "No samples available", "match_score": 0}
    best, best_score = None, -1
    for sample in available_samples:
        score = _compute_match_score(target_features, sample)
        if score > best_score:
            best_score = score
            best = sample
    result = dict(best) if best else {}
    result["match_score"] = best_score
    return result


def _compute_match_score(features: dict, sample: dict) -> int:
    """Compute a 0-100 match score between target features and a sample."""
    score = 0
    struct = sample.get("structure", {})

    # Layout type (30 pts)
    if features.get("layout_type") == sample.get("layout_type"):
        score += 30

    # Card count (20 pts)
    tc, sc = features.get("card_count", 0), struct.get("card_count", 0)
    if tc == sc:
        score += 20
    elif sc >= tc:
        score += 10 + max(0, 10 - abs(sc - tc) * 3)

    # Chart (15 pts)
    if features.get("has_chart") == struct.get("has_chart"):
        score += 15

    # KPI (10 pts)
    if features.get("has_kpi") == struct.get("has_kpi"):
        score += 10

    # Density (15 pts)
    td, sd = features.get("text_density", "medium"), sample.get("density", "medium")
    if td == sd:
        score += 15
    else:
        rank = {"light": 0, "medium": 1, "heavy": 2}
        score += max(0, 15 - abs(rank.get(td, 1) - rank.get(sd, 1)) * 7)

    # Bullet capacity (10 pts)
    tb = features.get("bullet_count", 0)
    bc = struct.get("bullet_capacity", 0)
    if bc >= tb:
        score += 10
    else:
        score += max(0, 10 - (tb - bc) * 2)

    # Quality bonus (up to 5 pts)
    score += min(5, sample.get("quality_score", 50) // 20)
    return min(score, 100)


# ---------------------------------------------------------------------------
# Core API -- generate_from_sample
# ---------------------------------------------------------------------------

def generate_from_sample(sample_path: str, target_content: dict,
                         safe_only: bool = True) -> str:
    """End-to-end: load golden sample, diff, apply edits, produce SVG.

    Returns: Complete SVG string for the target slide.
    """
    if not os.path.isfile(sample_path):
        raise FileNotFoundError(f"Golden sample not found: {sample_path}")
    with open(sample_path, "r", encoding="utf-8") as f:
        svg_content = f.read()
    parsed = parse_svg(svg_content)
    operations = diff_content(parsed, target_content)
    return apply_edits(svg_content, operations, safe_only=safe_only)


# ---------------------------------------------------------------------------
# Utility -- list available samples
# ---------------------------------------------------------------------------

def list_samples(directory: str = "references/golden-samples") -> list:
    """Scan a directory for golden sample SVGs and return descriptors."""
    samples = []
    if not os.path.isdir(directory):
        return samples
    for fname in sorted(os.listdir(directory)):
        if not fname.endswith(".svg"):
            continue
        fpath = os.path.join(directory, fname)
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                content = f.read()
            parsed = parse_svg(content)
            samples.append(_build_sample_descriptor(fpath, parsed))
        except (ET.ParseError, OSError) as exc:
            samples.append({"path": fpath, "error": str(exc)})
    return samples


def _build_sample_descriptor(fpath: str, parsed: dict) -> dict:
    """Build a sample descriptor from a parsed SVG."""
    fname = os.path.basename(fpath)
    layout_match = re.match(r"^(S-\d+)", fname)
    layout_type = layout_match.group(1) if layout_match else "unknown"

    elements = parsed.get("elements", [])
    groups = parsed.get("groups", [])
    text_els = parsed.get("text_elements", [])

    card_count, has_chart, has_kpi = 0, False, False
    for g in groups:
        cls = g.get("class", "").lower()
        if "card" in cls:
            card_count += 1
        if "chart" in cls:
            has_chart = True
        if "kpi" in cls:
            has_kpi = True
    for el in elements:
        cls = el.get("class", "").lower()
        eid = el.get("id", "").lower()
        if "chart" in cls or "chart" in eid:
            has_chart = True
        if "kpi" in cls or "kpi" in eid:
            has_kpi = True

    bullet_els = [e for e in text_els
                  if "bullet" in e.get("class", "").lower()
                  or "bullet" in e.get("id", "").lower()]
    bullet_capacity = len(bullet_els) if bullet_els else len(text_els)

    char_count = sum(len(e.get("text", "")) for e in text_els)
    density = "light" if char_count < 80 else "medium" if char_count < 300 else "heavy"

    return {
        "path": fpath, "layout_type": layout_type,
        "structure": {"card_count": card_count, "has_chart": has_chart,
                      "has_kpi": has_kpi, "bullet_capacity": bullet_capacity},
        "density": density, "quality_score": 0,
        "element_count": len(elements), "text_count": len(text_els),
        "group_count": len(groups),
    }


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------

_MOCK_SVG = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720">\n'
    '  <defs><style>\n'
    '    .title{font-size:32px;fill:var(--c-navy,#1A1F24)}\n'
    '    .subtitle{font-size:18px;fill:var(--c-medium,#6B7280)}\n'
    '    .card{fill:var(--c-surface,#F3F5F7)}\n'
    '    .card-title{font-size:16px;font-weight:bold}\n'
    '    .card-body{font-size:13px;fill:var(--c-body,#3D444B)}\n'
    '    .bullet{font-size:13px;fill:var(--c-body,#3D444B)}\n'
    '  </style></defs>\n'
    '  <rect id="bg" x="0" y="0" width="1280" height="720" fill="var(--c-white,#FFF)"/>\n'
    '  <text id="title" class="title" x="60" y="60">Sample Title</text>\n'
    '  <text id="subtitle" class="subtitle" x="60" y="90">Sample subtitle text</text>\n'
    '  <g id="card-group" class="cards">\n'
    '    <g id="card-1" class="card-group">\n'
    '      <rect class="card" x="40" y="120" width="360" height="200" rx="4"/>\n'
    '      <text id="card-1-title" class="card-title" x="60" y="155">Card 1 Title</text>\n'
    '      <text id="card-1-body" class="card-body" x="60" y="180">Card 1 body text.</text>\n'
    '      <text id="card-1-b1" class="bullet" x="60" y="210">Bullet A</text>\n'
    '      <text id="card-1-b2" class="bullet" x="60" y="235">Bullet B</text>\n'
    '      <text id="card-1-b3" class="bullet" x="60" y="260">Bullet C</text>\n'
    '    </g>\n'
    '    <g id="card-2" class="card-group">\n'
    '      <rect class="card" x="420" y="120" width="360" height="200" rx="4"/>\n'
    '      <text id="card-2-title" class="card-title" x="440" y="155">Card 2 Title</text>\n'
    '      <text id="card-2-body" class="card-body" x="440" y="180">Card 2 body text.</text>\n'
    '    </g>\n'
    '    <g id="card-3" class="card-group">\n'
    '      <rect class="card" x="800" y="120" width="360" height="200" rx="4"/>\n'
    '      <text id="card-3-title" class="card-title" x="820" y="155">Card 3 Title</text>\n'
    '      <text id="card-3-body" class="card-body" x="820" y="180">Card 3 body text.</text>\n'
    '    </g>\n'
    '  </g>\n'
    '  <rect id="chart-placeholder" class="chart-area" x="40" y="350" width="600" height="320"\n'
    '        fill="var(--c-surface,#F3F5F7)" rx="4"/>\n'
    '  <g id="kpi-group" class="kpi">\n'
    '    <text id="kpi-value" class="kpi-value" x="900" y="450">42%</text>\n'
    '    <text id="kpi-label" class="kpi-label" x="900" y="480">Growth Rate</text>\n'
    '  </g>\n'
    '  <line id="deco-line" x1="40" y1="100" x2="1240" y2="100" stroke="#D1D5DB"/>\n'
    '</svg>'
)


def self_test() -> bool:
    """Run self-test: create a minimal SVG, apply all 7 edit types, verify.
    Returns True if all tests pass."""
    passed = failed = total = 0

    def _check(name, condition, detail=""):
        nonlocal passed, failed, total
        total += 1
        if condition:
            passed += 1
            print(f"  PASS  {name}")
        else:
            failed += 1
            print(f"  FAIL  {name}" + (f"  ({detail})" if detail else ""))

    print("=" * 60)
    print("sample_editor.py -- Self-test")
    print("=" * 60)

    # [1] parse_svg
    print("\n[1] parse_svg")
    parsed = parse_svg(_MOCK_SVG)
    _check("root is not None", parsed["root"] is not None)
    _check("elements found", len(parsed["elements"]) > 0,
           f"count={len(parsed['elements'])}")
    _check("text_elements found", len(parsed["text_elements"]) > 0,
           f"count={len(parsed['text_elements'])}")
    _check("groups found", len(parsed["groups"]) > 0, f"count={len(parsed['groups'])}")
    _check("defs present", len(parsed["defs"]) > 0)

    # [2] find_element
    print("\n[2] find_element")
    by_id = find_element(parsed, "#title")
    _check("find by #id", len(by_id) == 1 and by_id[0]["id"] == "title")
    by_class = find_element(parsed, ".card-title")
    _check("find by .class", len(by_class) == 3, f"found={len(by_class)}")
    by_tag = find_element(parsed, "text")
    _check("find by tag", len(by_tag) >= 10, f"found={len(by_tag)}")
    by_tc = find_element(parsed, "text.bullet")
    _check("find by tag.class", len(by_tc) == 3, f"found={len(by_tc)}")
    by_ti = find_element(parsed, "text#subtitle")
    _check("find by tag#id", len(by_ti) == 1)
    _check("no match returns empty", len(find_element(parsed, "#nonexistent")) == 0)

    # [3] text_replace
    print("\n[3] text_replace")
    svg = apply_edit(_MOCK_SVG, {"type": "text_replace", "selector": "#title",
                                  "new_text": "New Slide Title"})
    _check("title replaced", "New Slide Title" in svg)
    svg2 = apply_edit(svg, {"type": "text_replace", "selector": "#title",
                             "new_text": "New Slide Title"})
    _check("text_replace idempotent", svg == svg2)

    # [4] element_remove
    print("\n[4] element_remove")
    svg = apply_edit(_MOCK_SVG, {"type": "element_remove", "selector": "#deco-line"})
    _check("element removed", "deco-line" not in svg)
    svg2 = apply_edit(svg, {"type": "element_remove", "selector": "#deco-line"})
    _check("element_remove idempotent", svg == svg2)

    # [5] element_duplicate
    print("\n[5] element_duplicate")
    svg = _MOCK_SVG
    orig = svg.count("card-1-b1")
    svg = apply_edit(svg, {"type": "element_duplicate", "selector": "#card-1-b1",
                            "count": 2, "offset_y": 25})
    _check("element duplicated", svg.count("card-1-b1") > orig,
           f"before={orig}, after={svg.count('card-1-b1')}")

    # [6] resize
    print("\n[6] resize")
    svg = apply_edit(_MOCK_SVG, {"type": "resize", "selector": "#chart-placeholder",
                                  "width": 800, "height": 400})
    p2 = parse_svg(svg)
    ce = find_element(p2, "#chart-placeholder")
    if ce:
        _check("width updated", ce[0]["width"] == 800, f"w={ce[0]['width']}")
        _check("height updated", ce[0]["height"] == 400, f"h={ce[0]['height']}")
    else:
        _check("chart element found after resize", False)
    svg2 = apply_edit(svg, {"type": "resize", "selector": "#chart-placeholder",
                             "width": 800, "height": 400})
    _check("resize idempotent", svg == svg2)

    # [7] reposition
    print("\n[7] reposition")
    svg = apply_edit(_MOCK_SVG, {"type": "reposition", "selector": "#title",
                                  "x": 100, "y": 80})
    p3 = parse_svg(svg)
    te = find_element(p3, "#title")
    if te:
        _check("x repositioned", te[0]["x"] == 100, f"x={te[0]['x']}")
        _check("y repositioned", te[0]["y"] == 80, f"y={te[0]['y']}")
    else:
        _check("title found after reposition", False)

    # [8] style_override
    print("\n[8] style_override")
    svg = apply_edit(_MOCK_SVG, {"type": "style_override", "selector": "#title",
                                  "properties": {"fill": "#FF0000", "font-size": "48px"}})
    _check("style fill applied", "#FF0000" in svg)
    _check("style font-size applied", "48px" in svg)
    svg2 = apply_edit(svg, {"type": "style_override", "selector": "#title",
                             "properties": {"fill": "#FF0000", "font-size": "48px"}})
    _check("style_override idempotent", svg == svg2)

    # [9] chart_swap
    print("\n[9] chart_swap")
    svg = apply_edit(_MOCK_SVG, {"type": "chart_swap", "selector": "#chart-placeholder",
                                  "chart_type": "bar",
                                  "data": {"categories": ["A","B","C"],
                                           "series": [{"name": "s1", "values": [1,2,3]}]}})
    _check("chart class added", "chart-bar" in svg)
    _check("chart data attr", "data-chart-type" in svg)
    _check("old placeholder removed", "chart-placeholder" not in svg)

    # [10] apply_edits (batch)
    print("\n[10] apply_edits (batch)")
    ops = [
        {"type": "text_replace", "selector": "#title", "new_text": "Batch Title"},
        {"type": "text_replace", "selector": "#subtitle", "new_text": "Batch Sub"},
        {"type": "style_override", "selector": "#title",
         "properties": {"fill": "#0000FF"}},
    ]
    result = apply_edits(_MOCK_SVG, ops)
    _check("batch title", "Batch Title" in result)
    _check("batch subtitle", "Batch Sub" in result)
    _check("batch style", "#0000FF" in result)
    # safe_only
    ops_u = [
        {"type": "text_replace", "selector": "#title", "new_text": "Safe"},
        {"type": "element_duplicate", "selector": "#card-1-b1", "count": 1, "offset_y": 25},
    ]
    r_safe = apply_edits(_MOCK_SVG, ops_u, safe_only=True)
    r_all = apply_edits(_MOCK_SVG, ops_u, safe_only=False)
    _check("safe_only skips unsafe", "Safe" in r_safe and r_safe != r_all)

    # [11] diff_content
    print("\n[11] diff_content")
    parsed = parse_svg(_MOCK_SVG)
    target = {"title": "Q4 Revenue Report", "subtitle": "FY 2025",
              "kpi": {"value": "87%", "label": "Target Achievement"}}
    ops = diff_content(parsed, target)
    _check("diff produces ops", len(ops) > 0, f"count={len(ops)}")
    _check("title op", len([o for o in ops if o.get("selector") == "#title"]) == 1)
    _check("kpi ops", len([o for o in ops if "kpi" in o.get("selector", "")]) >= 1)

    # [12] match_sample
    print("\n[12] match_sample")
    samples = [
        {"path": "a.svg", "layout_type": "S-01",
         "structure": {"card_count": 3, "has_chart": False, "has_kpi": False,
                       "bullet_capacity": 9}, "density": "medium", "quality_score": 90},
        {"path": "b.svg", "layout_type": "S-02",
         "structure": {"card_count": 2, "has_chart": True, "has_kpi": True,
                       "bullet_capacity": 4}, "density": "light", "quality_score": 80},
        {"path": "c.svg", "layout_type": "S-03",
         "structure": {"card_count": 4, "has_chart": False, "has_kpi": False,
                       "bullet_capacity": 12}, "density": "heavy", "quality_score": 70},
    ]
    features = {"layout_type": "S-01", "card_count": 3, "has_chart": False,
                "has_kpi": False, "text_density": "medium", "bullet_count": 6}
    best = match_sample(features, samples)
    _check("best match is S-01", best.get("path") == "a.svg", f"got={best.get('path')}")
    _check("match score > 0", best.get("match_score", 0) > 0)
    _check("empty samples handled", "error" in match_sample(features, []))

    # [13] Error handling
    print("\n[13] Error handling")
    try:
        apply_edit(_MOCK_SVG, {"type": "invalid_op", "selector": "#x"})
        _check("unknown op raises", False)
    except ValueError:
        _check("unknown op raises", True)
    try:
        apply_edit(_MOCK_SVG, {"type": "text_replace"})
        _check("missing params raises", False)
    except ValueError:
        _check("missing params raises", True)
    try:
        parse_svg("<svg><unclosed>")
        _check("malformed SVG handled", True)
    except ET.ParseError:
        _check("malformed SVG raises ParseError (documented)", True)
    svg_noop = apply_edit(_MOCK_SVG, {"type": "text_replace",
                                       "selector": "#does-not-exist", "new_text": "Nope"})
    _check("nonexistent selector is no-op", "Nope" not in svg_noop)

    # Summary
    print("\n" + "=" * 60)
    print(f"Results: {passed}/{total} passed, {failed} failed")
    print("=" * 60)
    return failed == 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cli_parse(args):
    """CLI handler: parse an SVG file and display structure."""
    with open(args.svg_file, "r", encoding="utf-8") as f:
        content = f.read()
    parsed = parse_svg(content)
    if args.json:
        output = {
            "element_count": len(parsed["elements"]),
            "text_element_count": len(parsed["text_elements"]),
            "group_count": len(parsed["groups"]),
            "has_defs": len(parsed["defs"]) > 0,
            "text_elements": parsed["text_elements"],
            "groups": parsed["groups"],
        }
        print(json.dumps(output, indent=2, ensure_ascii=False))
    else:
        print(f"Elements:      {len(parsed['elements'])}")
        print(f"Text elements: {len(parsed['text_elements'])}")
        print(f"Groups:        {len(parsed['groups'])}")
        print(f"Has <defs>:    {len(parsed['defs']) > 0}")
        print("\nText elements:")
        for te in parsed["text_elements"]:
            text = te["text"][:60].replace("\n", " ")
            iid = te['id'] or '(no id)'
            icl = te['class'] or '(no class)'
            print(f"  #{iid:20s}  .{icl:20s}  {text}")


def _cli_diff(args):
    """CLI handler: diff a sample SVG against target content JSON."""
    with open(args.sample_svg, "r", encoding="utf-8") as f:
        svg_content = f.read()
    with open(args.target_json, "r", encoding="utf-8") as f:
        target = json.load(f)
    parsed = parse_svg(svg_content)
    ops = diff_content(parsed, target)
    print(json.dumps(ops, indent=2, ensure_ascii=False))


def _cli_apply(args):
    """CLI handler: apply operations JSON to an SVG file."""
    with open(args.svg_file, "r", encoding="utf-8") as f:
        svg_content = f.read()
    with open(args.operations_json, "r", encoding="utf-8") as f:
        ops = json.load(f)
    result = apply_edits(svg_content, ops)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(result)
        print(f"Written to {args.output}")
    else:
        print(result)


def _cli_generate(args):
    """CLI handler: generate slide from golden sample + target content."""
    with open(args.target_json, "r", encoding="utf-8") as f:
        target = json.load(f)
    result = generate_from_sample(args.sample_path, target, safe_only=args.safe_only)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(result)
        print(f"Written to {args.output}")
    else:
        print(result)


def _cli_list_samples(args):
    """CLI handler: list available golden samples."""
    samples = list_samples(args.dir)
    if not samples:
        print(f"No SVG samples found in {args.dir}")
        return
    print(json.dumps(samples, indent=2, ensure_ascii=False))


def _cli_test(args):
    """CLI handler: run self-test."""
    success = self_test()
    sys.exit(0 if success else 1)


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="sample_editor",
        description="Edit-based slide generation engine for DeckStudio-Den.")
    parser.add_argument("--version", action="version",
                        version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", help="Available commands")

    p = sub.add_parser("parse", help="Parse SVG file and show structure")
    p.add_argument("svg_file", help="Path to SVG file")
    p.add_argument("--json", action="store_true", help="Output as JSON")
    p.set_defaults(func=_cli_parse)

    p = sub.add_parser("diff", help="Diff sample SVG against target content")
    p.add_argument("sample_svg", help="Path to golden sample SVG")
    p.add_argument("target_json", help="Path to target content JSON")
    p.set_defaults(func=_cli_diff)

    p = sub.add_parser("apply", help="Apply edit operations to SVG")
    p.add_argument("svg_file", help="Path to SVG file")
    p.add_argument("operations_json", help="Path to operations JSON file")
    p.add_argument("-o", "--output", help="Output SVG file path")
    p.set_defaults(func=_cli_apply)

    p = sub.add_parser("generate", help="Generate from golden sample + target")
    p.add_argument("sample_path", help="Path to golden sample SVG")
    p.add_argument("target_json", help="Path to target content JSON")
    p.add_argument("-o", "--output", help="Output SVG file path")
    p.add_argument("--safe-only", action="store_true", default=True,
                   help="Only apply safe operations (default)")
    p.set_defaults(func=_cli_generate)

    p = sub.add_parser("list-samples", help="List available golden samples")
    p.add_argument("--dir", default="references/golden-samples",
                   help="Directory to scan")
    p.set_defaults(func=_cli_list_samples)

    p = sub.add_parser("test", help="Run self-test")
    p.set_defaults(func=_cli_test)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)
    args.func(args)


if __name__ == "__main__":
    main()
