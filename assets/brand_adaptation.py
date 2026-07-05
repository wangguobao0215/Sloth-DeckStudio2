#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
brand_adaptation.py
===================
Theme-aware brand asset adaptation system for the DeckStudio-Den PPT pipeline.

Reads brand-config.yaml for asset paths and presence settings, reads a theme YAML
for colour/font tokens, generates SVG filter definitions for theme-appropriate
asset rendering, and produces brand placement specs for each anchor point.

Pure stdlib -- no external dependencies (ships its own minimal YAML parser).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import textwrap
from typing import Any, Dict, List, Optional, Tuple, Union

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BRAND_ANCHORS: Dict[str, Dict[str, Any]] = {
    "cover_logo": {
        "position": "top-right",
        "x": 1170, "y": 22,
        "size": 80,
        "asset_key": "avatar",
        # Deprecated v2.6: dual-mode removed, SPC pages use simplified single-mode
        "condition": "formal",
        "page": "SPC-01",
    },
    "closing_qr_primary": {
        "position": "center",
        "x": 540, "y": 400,
        "size": 100,
        "asset_key": "wechat_official_qr",
        # Deprecated v2.6: dual-mode removed, SPC pages use simplified single-mode
        "condition": "formal",
        "page": "SPC-02",
    },
    "closing_qr_personal": {
        "position": "left-center",
        "x": 340, "y": 400,
        "size": 100,
        "asset_key": "wechat_personal_qr",
        # Deprecated v2.6: dual-mode removed, SPC pages use simplified single-mode
        "condition": "formal",
        "page": "SPC-02",
    },
    "closing_qr_website": {
        "position": "right-center",
        "x": 740, "y": 400,
        "size": 100,
        "asset_key": "website_qr",
        # Deprecated v2.6: dual-mode removed, SPC pages use simplified single-mode
        "condition": "formal",
        "page": "SPC-02",
    },
    # Disabled v2.6: brand assets restricted to SPC-01/SPC-02 only
    # "section_watermark": {
    #     "position": "bottom-right",
    #     "x": 1150, "y": 650,
    #     "size": 60,
    #     "asset_key": "avatar",
    #     "opacity": 0.12,
    #     "condition": "personal_watermark",
    #     "page": "section",
    # },
    # "footer_brand": {
    #     "position": "bottom-right",
    #     "x": 1180, "y": 705,
    #     "size": 10,  # font-size for brand name text
    #     "asset_key": "brand_name",
    #     "condition": "personal_footer",
    #     "page": "all",
    # },
}

THEME_FILTERS: Dict[str, Dict[str, Any]] = {
    "consulting-classic": {
        "filter": "none",
        "opacity": 1.0,
        "border_radius": 4,
        "stroke": "none",
    },
    "editorial-magazine": {
        "filter": "sepia(0.6) contrast(1.1)",
        "opacity": 0.95,
        "border_radius": 0,
        "stroke": "1px solid var(--c-medium)",
    },
    "tech-keynote": {
        "filter": "brightness(1.15)",  # tech-keynote: brightness boost only (no drop-shadow per design-system §9.1)
        "opacity": 1.0,
        "border_radius": 12,
        "stroke": "2px solid var(--c-primary)",
    },
    "corporate-clean": {
        "filter": "grayscale(0.7) brightness(1.05)",
        "opacity": 0.9,
        "border_radius": 2,
        "stroke": "0.5px solid var(--c-border)",
    },
    "data-story": {
        "filter": "none",
        "opacity": 1.0,
        "border_radius": 8,
        "stroke": "2px solid var(--c-primary)",
    },
}

# ---------------------------------------------------------------------------
# Minimal YAML Parser (stdlib only)
# ---------------------------------------------------------------------------


def _strip_comment(line: str) -> str:
    """Remove inline comments while respecting quoted strings."""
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


def _unquote(value: str) -> str:
    """Remove surrounding quotes from a YAML scalar value."""
    value = value.strip()
    if len(value) >= 2:
        if (value[0] == '"' and value[-1] == '"') or (
            value[0] == "'" and value[-1] == "'"
        ):
            return value[1:-1]
    return value


def _indent_level(line: str) -> int:
    """Return the number of leading spaces (tabs count as 2)."""
    count = 0
    for ch in line:
        if ch == " ":
            count += 1
        elif ch == "\t":
            count += 2
        else:
            break
    return count


def parse_yaml(text: str) -> Any:
    """
    Parse a subset of YAML sufficient for brand-config and theme files.

    Supports:
        - Key: value pairs (scalars)
        - Nested dicts via indentation
        - Lists (``- item`` syntax, including ``- key: val`` list-of-dicts)
        - Quoted strings
        - Comments (``#``)
        - Blank lines

    Returns a Python dict / list / str / int / float / bool / None.

    Raises
    ------
    ValueError
        On structurally invalid input.
    """
    lines = text.split("\n")
    # Pre-process: strip comments and skip blanks, keep (indent, content) pairs
    processed: List[Tuple[int, str]] = []
    for raw in lines:
        stripped = _strip_comment(raw)
        if stripped.strip() == "":
            continue
        processed.append((_indent_level(stripped), stripped.strip()))

    if not processed:
        return {}

    result, _ = _parse_block(processed, 0, 0)
    return result


def _parse_block(
    lines: List[Tuple[int, str]],
    idx: int,
    base_indent: int,
) -> Tuple[Any, int]:
    """
    Recursively parse a YAML block starting at *idx* with *base_indent*.

    Returns (parsed_value, next_index).
    """
    if idx >= len(lines):
        return {}, idx

    indent, content = lines[idx]

    # Determine if this block is a list or a mapping
    if content.startswith("- ") or content == "-":
        return _parse_list(lines, idx, indent)
    else:
        return _parse_mapping(lines, idx, indent)


def _parse_mapping(
    lines: List[Tuple[int, str]],
    idx: int,
    base_indent: int,
) -> Tuple[Dict[str, Any], int]:
    """Parse a YAML mapping block."""
    result: Dict[str, Any] = {}

    while idx < len(lines):
        indent, content = lines[idx]

        # If indent decreased, we've left this block
        if indent < base_indent:
            break

        # Skip lines at deeper indent that aren't part of our block
        if indent > base_indent:
            break

        # Must be a key: value line
        if content.startswith("- "):
            # This shouldn't happen in a mapping context at the same indent
            break

        colon_pos = content.find(":")
        if colon_pos == -1:
            # Bare scalar -- skip
            idx += 1
            continue

        key = content[:colon_pos].strip()
        rest = content[colon_pos + 1:].strip()

        if rest:
            # Inline value
            result[key] = _coerce_scalar(_unquote(rest))
            idx += 1
        else:
            # Value is on next lines (nested block)
            idx += 1
            if idx < len(lines):
                next_indent, next_content = lines[idx]
                if next_indent > base_indent:
                    value, idx = _parse_block(lines, idx, next_indent)
                    result[key] = value
                else:
                    result[key] = None
            else:
                result[key] = None

    return result, idx


def _parse_list(
    lines: List[Tuple[int, str]],
    idx: int,
    base_indent: int,
) -> Tuple[List[Any], int]:
    """Parse a YAML list block."""
    result: List[Any] = []

    while idx < len(lines):
        indent, content = lines[idx]

        if indent < base_indent:
            break
        if indent > base_indent:
            # Continuation of previous list item's nested block
            idx += 1
            continue

        if not (content.startswith("- ") or content == "-"):
            break

        # Strip the leading "- "
        item_content = content[2:].strip() if content != "-" else ""

        if not item_content:
            # The list item's value is a nested block on subsequent lines
            idx += 1
            if idx < len(lines):
                next_indent, _ = lines[idx]
                if next_indent > base_indent:
                    value, idx = _parse_block(lines, idx, next_indent)
                    result.append(value)
                else:
                    result.append(None)
            else:
                result.append(None)
        elif ":" in item_content:
            # Inline mapping start: "- key: value"
            item_dict: Dict[str, Any] = {}
            colon_pos = item_content.find(":")
            first_key = item_content[:colon_pos].strip()
            first_val = item_content[colon_pos + 1:].strip()
            item_dict[first_key] = _coerce_scalar(_unquote(first_val)) if first_val else None
            idx += 1

            # Check for continuation keys at deeper indent
            while idx < len(lines):
                ni, nc = lines[idx]
                if ni <= base_indent:
                    break
                if nc.startswith("- "):
                    break
                cp = nc.find(":")
                if cp == -1:
                    idx += 1
                    continue
                k = nc[:cp].strip()
                v = nc[cp + 1:].strip()
                if v:
                    item_dict[k] = _coerce_scalar(_unquote(v))
                    idx += 1
                else:
                    idx += 1
                    if idx < len(lines) and lines[idx][0] > ni:
                        nested_val, idx = _parse_block(lines, idx, lines[idx][0])
                        item_dict[k] = nested_val
                    else:
                        item_dict[k] = None

            result.append(item_dict)
        else:
            # Simple scalar list item
            result.append(_coerce_scalar(_unquote(item_content)))
            idx += 1

    return result, idx


def _coerce_scalar(value: str) -> Any:
    """Convert a YAML scalar string to the appropriate Python type."""
    if not isinstance(value, str):
        return value
    v = value.strip()
    if v.lower() in ("true", "yes", "on"):
        return True
    if v.lower() in ("false", "no", "off"):
        return False
    if v.lower() in ("null", "~", "none"):
        return None
    # Try int
    try:
        return int(v)
    except (ValueError, TypeError):
        pass
    # Try float
    try:
        return float(v)
    except (ValueError, TypeError):
        pass
    return v


# ---------------------------------------------------------------------------
# Brand Config Loading
# ---------------------------------------------------------------------------


def _normalize_brand_config(raw: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize a raw parsed brand-config YAML into the canonical internal schema.

    Maps contact list items to standard asset keys (wechat_personal_qr,
    wechat_official_qr, website_qr) and flattens identity/presence fields.
    """
    bp = raw.get("brand_profile", raw)

    identity = bp.get("identity", {})
    contact_list = bp.get("contact", [])
    presence = bp.get("presence", {})
    theme_adaptation = bp.get("theme_adaptation", "auto")

    # Build asset map
    assets: Dict[str, str] = {}
    if isinstance(identity, dict):
        for key in ("avatar", "logo", "brand_name"):
            if key in identity:
                assets[key] = str(identity[key])

    # Process contact list into standard QR asset keys
    _contact_type_to_asset_key = {
        "wechat_personal": "wechat_personal_qr",
        "wechat_official": "wechat_official_qr",
        "website": "website_qr",
    }
    if isinstance(contact_list, list):
        for item in contact_list:
            if isinstance(item, dict):
                ctype = item.get("type", "")
                image = item.get("image", "")
                url = item.get("url", "")
                asset_key = _contact_type_to_asset_key.get(ctype)
                if asset_key and image:
                    assets[asset_key] = str(image)
                elif asset_key and url:
                    assets[asset_key] = str(url)

    # Presence
    mode = "personal"
    watermark = True
    footer_brand = True
    signature = True
    if isinstance(presence, dict):
        mode = str(presence.get("mode", "personal"))
        watermark = bool(presence.get("watermark", True))
        footer_brand = bool(presence.get("footer_brand", True))
        signature = bool(presence.get("signature", True))

    return {
        "assets": assets,
        "presence": {
            "mode": mode,
            "watermark": watermark,
            "footer_brand": footer_brand,
            "signature": signature,
        },
        "theme_adaptation": str(theme_adaptation),
    }


def load_brand_config(yaml_path: str) -> Dict[str, Any]:
    """
    Load and normalize a brand-config YAML file.

    Parameters
    ----------
    yaml_path : str
        File path to the brand-config YAML.

    Returns
    -------
    dict
        Normalized brand config with keys: ``assets``, ``presence``,
        ``theme_adaptation``.

    Raises
    ------
    FileNotFoundError
        If *yaml_path* does not exist.
    ValueError
        If the YAML cannot be parsed.
    """
    with open(yaml_path, "r", encoding="utf-8") as fh:
        text = fh.read()
    raw = parse_yaml(text)
    if not isinstance(raw, dict):
        raise ValueError(f"Expected a YAML mapping at top level, got {type(raw).__name__}")
    return _normalize_brand_config(raw)


# ---------------------------------------------------------------------------
# Theme Adaptation Filters
# ---------------------------------------------------------------------------


def get_adaptation_filter(
    theme_name: str,
    adaptation_mode: str = "auto",
) -> Dict[str, Any]:
    """
    Return the SVG filter / opacity / stroke spec for a given theme.

    Parameters
    ----------
    theme_name : str
        One of the known theme keys (e.g. ``"tech-keynote"``).
    adaptation_mode : str
        ``"auto"`` uses the theme's built-in filter, ``"manual"`` returns
        a neutral pass-through, ``"none"`` disables adaptation.

    Returns
    -------
    dict
        Keys: ``filter``, ``opacity``, ``border_radius``, ``stroke``.
    """
    base = THEME_FILTERS.get(theme_name, THEME_FILTERS["consulting-classic"])

    if adaptation_mode == "none":
        return {
            "filter": "none",
            "opacity": 1.0,
            "border_radius": 0,
            "stroke": "none",
        }

    if adaptation_mode == "manual":
        return {
            "filter": "none",
            "opacity": base["opacity"],
            "border_radius": base["border_radius"],
            "stroke": "none",
        }

    # auto
    return dict(base)


def generate_svg_filter_def(theme_name: str) -> str:
    """
    Generate an SVG ``<defs>`` block containing the filter definition for a theme.

    The generated filter ID follows the convention ``brand-{theme_slug}``.
    For themes whose CSS ``filter`` property translates to SVG filter primitives,
    appropriate ``<feColorMatrix>``, ``<feComponentTransfer>``, and
    ``<feDropShadow>`` elements are emitted.

    Parameters
    ----------
    theme_name : str
        Theme key from :data:`THEME_FILTERS`.

    Returns
    -------
    str
        An SVG ``<defs>`` XML fragment.
    """
    filt = THEME_FILTERS.get(theme_name, THEME_FILTERS["consulting-classic"])
    css_filter = filt["filter"]
    slug = theme_name.replace(" ", "-").lower()
    filter_id = f"brand-{slug}"
    opacity = filt["opacity"]
    radius = filt["border_radius"]

    primitives: List[str] = []

    if css_filter == "none":
        # Identity filter (pass-through)
        primitives.append('    <feOffset in="SourceGraphic" dx="0" dy="0"/>')
    else:
        # Parse CSS filter functions into SVG primitives (best-effort)
        funcs = re.findall(r"(\w[\w-]*)\(([^)]*)\)", css_filter)
        for fname, fargs in funcs:
            fname_lower = fname.lower()
            if fname_lower == "grayscale":
                amount = _parse_css_amount(fargs)
                # feColorMatrix for grayscale
                r = 1 - amount
                primitives.append(
                    f'    <feColorMatrix type="matrix" '
                    f'values="{0.299 * amount + r:.3f} {0.587 * amount:.3f} {0.114 * amount:.3f} 0 0 '
                    f'{0.299 * amount:.3f} {0.587 * amount + r:.3f} {0.114 * amount:.3f} 0 0 '
                    f'{0.299 * amount:.3f} {0.587 * amount:.3f} {0.114 * amount + r:.3f} 0 0 '
                    f'0 0 0 1 0"/>'
                )
            elif fname_lower == "sepia":
                amount = _parse_css_amount(fargs)
                r = 1 - amount
                primitives.append(
                    f'    <feColorMatrix type="matrix" '
                    f'values="{0.393 * amount + r:.3f} {0.769 * amount:.3f} {0.189 * amount:.3f} 0 0 '
                    f'{0.349 * amount:.3f} {0.686 * amount + r:.3f} {0.168 * amount:.3f} 0 0 '
                    f'{0.272 * amount:.3f} {0.534 * amount:.3f} {0.131 * amount + r:.3f} 0 0 '
                    f'0 0 0 1 0"/>'
                )
            elif fname_lower == "brightness":
                amount = _parse_css_amount(fargs)
                primitives.append(
                    f'    <feComponentTransfer>'
                    f'<feFuncR type="linear" slope="{amount:.2f}"/>'
                    f'<feFuncG type="linear" slope="{amount:.2f}"/>'
                    f'<feFuncB type="linear" slope="{amount:.2f}"/>'
                    f'</feComponentTransfer>'
                )
            elif fname_lower == "contrast":
                amount = _parse_css_amount(fargs)
                offset = (1 - amount) / 2
                primitives.append(
                    f'    <feComponentTransfer>'
                    f'<feFuncR type="linear" slope="{amount:.2f}" intercept="{offset:.3f}"/>'
                    f'<feFuncG type="linear" slope="{amount:.2f}" intercept="{offset:.3f}"/>'
                    f'<feFuncB type="linear" slope="{amount:.2f}" intercept="{offset:.3f}"/>'
                    f'</feComponentTransfer>'
                )
            # NOTE: drop-shadow is prohibited by design-system §9.1. This handler is retained for backward compatibility only.
            elif fname_lower == "drop-shadow":
                # Parse "dx dy blur color"
                parts = fargs.strip().split()
                dx = parts[0] if len(parts) > 0 else "0"
                dy = parts[1] if len(parts) > 1 else "0"
                blur = parts[2] if len(parts) > 2 else "4"
                color = parts[3] if len(parts) > 3 else "#000000"
                primitives.append(
                    f'    <feDropShadow dx="{dx}" dy="{dy}" '
                    f'stdDeviation="{blur}" flood-color="{color}" flood-opacity="0.5"/>'
                )
            # Silently skip unknown filter functions

    if not primitives:
        primitives.append('    <feOffset in="SourceGraphic" dx="0" dy="0"/>')

    # Clip-path for border radius
    clip_def = ""
    if radius and radius > 0:
        clip_id = f"clip-{slug}"
        clip_def = (
            f'  <clipPath id="{clip_id}">\n'
            f'    <rect width="100%" height="100%" rx="{radius}" ry="{radius}"/>\n'
            f'  </clipPath>\n'
        )

    defs = (
        f'<defs>\n'
        f'  <filter id="{filter_id}" x="-10%" y="-10%" width="120%" height="120%">\n'
        + "\n".join(primitives) + "\n"
        f'  </filter>\n'
        + clip_def
        + f'</defs>'
    )
    return defs


def _parse_css_amount(value: str) -> float:
    """Parse a CSS amount like ``0.6`` or ``120%`` into a float."""
    value = value.strip()
    if value.endswith("%"):
        return float(value[:-1]) / 100.0
    try:
        return float(value)
    except ValueError:
        return 1.0


# ---------------------------------------------------------------------------
# Anchor Resolution
# ---------------------------------------------------------------------------


def resolve_anchors(
    brand_config: Dict[str, Any],
    theme_name: str,
    # Deprecated v2.6: dual-mode removed, SPC pages use simplified single-mode
    cover_mode: str = "formal",
    closing_mode: str = "formal",
) -> List[Dict[str, Any]]:
    """
    Resolve active brand anchor specs with positions, sizes, filters, and
    base64-ready asset paths.

    Parameters
    ----------
    brand_config : dict
        Normalized brand config (output of :func:`load_brand_config`).
    theme_name : str
        Active theme name.
    cover_mode : str
        Deprecated v2.6: SPC pages use simplified single-mode design.
    closing_mode : str
        Deprecated v2.6: SPC pages use simplified single-mode design.

    Returns
    -------
    list of dict
        Each dict has: ``anchor_id``, ``position``, ``x``, ``y``, ``size``,
        ``asset_key``, ``asset_path``, ``opacity``, ``filter``,
        ``border_radius``, ``stroke``, ``page``.
    """
    presence = brand_config.get("presence", {})
    mode = presence.get("mode", "personal")
    assets = brand_config.get("assets", {})
    adaptation_mode = brand_config.get("theme_adaptation", "auto")
    theme_filter = get_adaptation_filter(theme_name, adaptation_mode)

    resolved: List[Dict[str, Any]] = []

    for anchor_id, spec in BRAND_ANCHORS.items():
        # --- Presence gating --------------------------------------------------
        if mode == "ghost":
            # Ghost mode: no brand assets at all
            continue

        if mode == "shared":
            # Shared mode: only avatar / logo, no personal QR codes
            asset_key = spec["asset_key"]
            if asset_key in ("wechat_personal_qr", "wechat_official_qr", "website_qr"):
                continue

        # --- Condition gating -------------------------------------------------
        condition = spec.get("condition", "")
        page = spec.get("page", "all")

        # Cover / closing mode gating
        # Deprecated v2.6: dual-mode removed, SPC pages use simplified single-mode
        # if page == "SPC-01" and cover_mode != "formal":
        #     continue
        # if page == "SPC-02" and closing_mode != "formal":
        #     continue

        # Personal-only features
        if condition == "personal_watermark" and not presence.get("watermark", False):
            continue
        if condition == "personal_footer" and not presence.get("footer_brand", False):
            continue
        if condition == "personal_watermark" and mode != "personal":
            continue
        if condition == "personal_footer" and mode != "personal":
            continue

        # --- Build the anchor spec -------------------------------------------
        asset_key = spec["asset_key"]
        asset_path = assets.get(asset_key, "")

        anchor_opacity = spec.get("opacity", theme_filter["opacity"])

        entry: Dict[str, Any] = {
            "anchor_id": anchor_id,
            "position": spec["position"],
            "x": spec["x"],
            "y": spec["y"],
            "size": spec["size"],
            "asset_key": asset_key,
            "asset_path": asset_path,
            "opacity": anchor_opacity,
            "filter": theme_filter["filter"],
            "border_radius": theme_filter["border_radius"],
            "stroke": theme_filter["stroke"],
            "page": page,
            "theme": theme_name,
        }
        resolved.append(entry)

    return resolved


# ---------------------------------------------------------------------------
# SVG Snippet Generation
# ---------------------------------------------------------------------------


def generate_brand_snippet(
    anchor: Dict[str, Any],
    asset_base64: Optional[str] = None,
) -> str:
    """
    Generate an SVG snippet for a single brand anchor point.

    For image assets, produces an ``<image>`` element with filter, opacity,
    and optional clip-path.  For text assets (``brand_name``), produces a
    ``<text>`` element.

    Parameters
    ----------
    anchor : dict
        A resolved anchor spec from :func:`resolve_anchors`.
    asset_base64 : str, optional
        Base64-encoded image data URI.  If not supplied, the ``asset_path``
        is used as a file reference.

    Returns
    -------
    str
        SVG XML fragment.
    """
    anchor_id = anchor["anchor_id"]
    x = anchor["x"]
    y = anchor["y"]
    size = anchor["size"]
    opacity = anchor.get("opacity", 1.0)
    filt = anchor.get("filter", "none")
    radius = anchor.get("border_radius", 0)
    stroke = anchor.get("stroke", "none")
    theme = anchor.get("theme", "default")
    slug = theme.replace(" ", "-").lower()
    filter_id = f"brand-{slug}"

    # Determine the image source
    if asset_base64:
        href = asset_base64
    elif anchor.get("asset_path"):
        href = anchor["asset_path"]
    else:
        href = ""

    # Filter attribute
    filter_attr = f' filter="url(#{filter_id})"' if filt != "none" else ""

    # Stroke / border via CSS style
    style_parts: List[str] = []
    if stroke and stroke != "none":
        style_parts.append(f"border: {stroke}")
    style_attr = f' style="{"; ".join(style_parts)}"' if style_parts else ""

    # Clip-path for rounded corners
    clip_attr = ""
    if radius and radius > 0:
        clip_id = f"clip-{slug}"
        clip_attr = f' clip-path="url(#{clip_id})"'

    # Image-based anchor
    if anchor.get("asset_key") != "brand_name":
        snippet = (
            f'<g id="brand-{anchor_id}" opacity="{opacity}">\n'
            f'  <image\n'
            f'    x="{x}" y="{y}"\n'
            f'    width="{size}" height="{size}"\n'
            f'    href="{href}"\n'
            f'    preserveAspectRatio="xMidYMid meet"\n'
            f'    {filter_attr.strip()}{clip_attr}\n'
            f'  />\n'
            f'</g>'
        )
    else:
        # Text-based anchor (brand name)
        text_content = anchor.get("asset_path", "")
        snippet = (
            f'<g id="brand-{anchor_id}" opacity="{opacity}">\n'
            f'  <text\n'
            f'    x="{x}" y="{y}"\n'
            f'    font-size="{size}"\n'
            f'    text-anchor="end"\n'
            f'    fill="var(--c-text-secondary, #888)"\n'
            f'    font-family="var(--f-body, sans-serif)"\n'
            f'  >{_xml_escape(text_content)}</text>\n'
            f'</g>'
        )

    return snippet


def _xml_escape(text: str) -> str:
    """Escape special XML characters."""
    text = text.replace("&", "&amp;")
    text = text.replace("<", "&lt;")
    text = text.replace(">", "&gt;")
    text = text.replace('"', "&quot;")
    text = text.replace("'", "&apos;")
    return text


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="brand_adaptation",
        description="Theme-aware brand asset adaptation for DeckStudio-Den.",
    )
    sub = parser.add_subparsers(dest="command")

    # --- resolve sub-command --------------------------------------------------
    resolve_p = sub.add_parser(
        "resolve",
        help="Resolve brand anchor specs for a given config and theme.",
    )
    resolve_p.add_argument(
        "--config", required=True,
        help="Path to brand-config.yaml.",
    )
    resolve_p.add_argument(
        "--theme", required=True,
        choices=list(THEME_FILTERS.keys()),
        help="Theme name.",
    )
    # Deprecated v2.6: dual-mode removed, SPC pages use simplified single-mode
    resolve_p.add_argument(
        "--cover", default="formal", choices=["formal", "clean"],
        help="Deprecated v2.6: SPC pages use simplified single-mode design.",
    )
    resolve_p.add_argument(
        "--closing", default="formal", choices=["formal", "clean"],
        help="Deprecated v2.6: SPC pages use simplified single-mode design.",
    )
    resolve_p.add_argument(
        "--svg", action="store_true",
        help="Also generate SVG snippets for each resolved anchor.",
    )

    # --- filter sub-command ---------------------------------------------------
    filter_p = sub.add_parser(
        "filter",
        help="Display the adaptation filter spec for a theme.",
    )
    filter_p.add_argument(
        "--theme", required=True,
        choices=list(THEME_FILTERS.keys()),
        help="Theme name.",
    )
    filter_p.add_argument(
        "--svg-defs", action="store_true",
        help="Output the SVG <defs> block instead of JSON.",
    )

    # --- anchors sub-command --------------------------------------------------
    sub.add_parser(
        "anchors",
        help="List all defined brand anchor points.",
    )

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entry point."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 1

    try:
        if args.command == "resolve":
            config = load_brand_config(args.config)
            anchors = resolve_anchors(config, args.theme, args.cover, args.closing)

            if args.svg:
                for anchor in anchors:
                    print(f"<!-- {anchor['anchor_id']} -->")
                    print(generate_brand_snippet(anchor))
                    print()
                # Also print the filter defs
                print("<!-- SVG Filter Definitions -->")
                print(generate_svg_filter_def(args.theme))
            else:
                print(json.dumps(anchors, ensure_ascii=False, indent=2))
            return 0

        elif args.command == "filter":
            if args.svg_defs:
                print(generate_svg_filter_def(args.theme))
            else:
                filt = get_adaptation_filter(args.theme)
                print(json.dumps(filt, ensure_ascii=False, indent=2))
            return 0

        elif args.command == "anchors":
            print(json.dumps(BRAND_ANCHORS, ensure_ascii=False, indent=2))
            return 0

    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
