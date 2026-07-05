#!/usr/bin/env python3
"""
slide_render_log.py -- Slide Rendering Log and Trace System
DeckStudio-Den  |  v1.0.0

Records every slide's generation parameters to disk as JSON files,
enabling reproducibility, debugging, and Compass quality review traceability.

Each slide is logged through the full pipeline:
  layout retrieval -> content features -> visual strategy ->
  layout solver -> edit operations -> rendering -> quality metrics

Inspired by the baoyu-* skill family's prompt-traceability pattern
(save prompts to files BEFORE generation for full provenance).

File layout:
  {output_dir}/render-logs/
    page-01.json      SPC-01 cover
    page-02.json      first content page
    ...
    page-NN.json      last content page
    page-NN+1.json    SPC-02 closing
    _summary.json     deck-level summary

Pure stdlib -- no external dependencies.

Concurrency note: file-level locking is attempted via msvcrt (Windows)
or fcntl (Unix).  If neither is available, concurrent writes to the
same page log are NOT safe -- the caller must serialise access.

CLI
---
  python slide_render_log.py init    <output_dir>
  python slide_render_log.py log     <page_number> <json_file> <output_dir>
  python slide_render_log.py get     <page_number> <output_dir> [--json]
  python slide_render_log.py update  <page_number> <json_file> <output_dir>
  python slide_render_log.py summary <output_dir> [--json]
  python slide_render_log.py similar <page_number> <output_dir> [--top-k 3] [--json]
  python slide_render_log.py replay  <page_number> <output_dir> [--json]
  python slide_render_log.py test
"""

import argparse
import json
import math
import os
import sys
import tempfile
from datetime import datetime, timezone

__version__ = "1.0.0"

# ---------------------------------------------------------------------------
# Windows UTF-8 console
# ---------------------------------------------------------------------------
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# ---------------------------------------------------------------------------
# File-level locking helpers
# ---------------------------------------------------------------------------
_LOCK_AVAILABLE = False

if sys.platform == "win32":
    try:
        import msvcrt

        def _lock_file(fh):
            """Acquire an exclusive lock on Windows."""
            msvcrt.locking(fh.fileno(), msvcrt.LK_LOCK, 1)

        def _unlock_file(fh):
            """Release lock on Windows."""
            try:
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            except OSError:
                pass

        _LOCK_AVAILABLE = True
    except ImportError:
        pass
else:
    try:
        import fcntl

        def _lock_file(fh):
            """Acquire an exclusive lock on Unix."""
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)

        def _unlock_file(fh):
            """Release lock on Unix."""
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)

        _LOCK_AVAILABLE = True
    except ImportError:
        pass

if not _LOCK_AVAILABLE:
    def _lock_file(fh):
        pass

    def _unlock_file(fh):
        pass

# ---------------------------------------------------------------------------
# Schema documentation (for reference -- not enforced at runtime)
# ---------------------------------------------------------------------------

RENDER_LOG_SCHEMA = """
{
    "page_number":       int,
    "layout_id":         str,
    "layout_retrieval":  {
        "score":             float,
        "alternatives":      [{"id": str, "score": float}],
        "keyword_matches":   [str]
    },
    "content_features":  {
        "title":               str,
        "bullet_count":        int,
        "card_count":          int,
        "has_chart":           bool,
        "has_kpi":             bool,
        "text_density":        str,
        "narrative_function":  str,
        "emotion":             str
    },
    "visual_strategy":   {
        "chart_type":       str,
        "color_emphasis":   str,
        "visual_weight":    str
    },
    "layout_solver_params": {
        "layout_type":          str,
        "overrides":            dict,
        "solved_coordinates":   dict
    },
    "edit_operations":   [
        {"type": str, "selector": str, "params": dict}
    ],
    "theme":             {
        "theme_name":     str,
        "primary_color":  str,
        "font_title":     str,
        "font_body":      str
    },
    "rendering":         {
        "svg_file":          str,
        "render_time_ms":    float,
        "svg_size_bytes":    int,
        "element_count":     int
    },
    "quality":           {
        "aesthetic_score":      float,
        "density_score":        float,
        "validation_issues":    int
    },
    "style_anchors":     Optional[dict],  # Style anchor parameters extracted
                                           # from first rendered page for
                                           # cross-page consistency
    "timestamp":         str,
    "version":           str
}
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_LOG_DIR_NAME = "render-logs"
_SUMMARY_FILE = "_summary.json"


def _log_dir(output_dir: str) -> str:
    """Return the path to the render-logs sub-directory."""
    return os.path.join(output_dir, _LOG_DIR_NAME)


def _page_filename(page_number: int) -> str:
    """Return the canonical file name for a given page number."""
    return f"page-{page_number:02d}.json"


def _page_path(page_number: int, output_dir: str) -> str:
    """Return the full path for a page log file."""
    return os.path.join(_log_dir(output_dir), _page_filename(page_number))


def _read_json(path: str) -> dict:
    """Read and parse a JSON file.  Returns {} if the file does not exist."""
    if not os.path.isfile(path):
        return {}
    with open(path, "r", encoding="utf-8") as fh:
        _lock_file(fh)
        try:
            data = json.load(fh)
        finally:
            _unlock_file(fh)
    return data if isinstance(data, dict) else {}


def _write_json(path: str, data: dict) -> None:
    """Atomically-ish write a dict as JSON (indent=2, ensure_ascii=False)."""
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as fh:
        _lock_file(fh)
        try:
            json.dump(data, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        finally:
            _unlock_file(fh)
    # Best-effort atomic rename (works on same filesystem)
    if os.path.exists(path):
        os.replace(tmp_path, path)
    else:
        os.rename(tmp_path, path)


def _now_iso() -> str:
    """Return current UTC time in ISO 8601 format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _shallow_merge(base: dict, overlay: dict) -> dict:
    """Merge *overlay* into *base* (shallow).  Returns a new dict."""
    merged = dict(base)
    for key, value in overlay.items():
        if (
            key in merged
            and isinstance(merged[key], dict)
            and isinstance(value, dict)
        ):
            # One level deeper for nested dicts (layout_retrieval, quality, etc.)
            merged[key] = _shallow_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _enumerate_page_logs(output_dir: str) -> list:
    """Return sorted list of (page_number, filepath) for all page-NN.json files."""
    log_dir = _log_dir(output_dir)
    if not os.path.isdir(log_dir):
        return []
    results = []
    for fname in os.listdir(log_dir):
        if fname.startswith("page-") and fname.endswith(".json"):
            try:
                num = int(fname[5:7])
                results.append((num, os.path.join(log_dir, fname)))
            except (ValueError, IndexError):
                continue
    results.sort(key=lambda t: t[0])
    return results


# ---------------------------------------------------------------------------
# Content feature similarity helpers
# ---------------------------------------------------------------------------

_FEATURE_KEYS_NUMERIC = [
    "bullet_count", "card_count",
]
_FEATURE_KEYS_BOOL = [
    "has_chart", "has_kpi",
]
_FEATURE_KEYS_CATEGORICAL = [
    "text_density", "narrative_function", "emotion",
]


def _feature_vector(features: dict) -> list:
    """Convert content_features dict into a numeric vector for comparison."""
    vec = []
    for k in _FEATURE_KEYS_NUMERIC:
        vec.append(float(features.get(k, 0)))
    for k in _FEATURE_KEYS_BOOL:
        vec.append(1.0 if features.get(k, False) else 0.0)
    # Categorical: hash to a stable numeric (mod 1000 to keep scale small)
    for k in _FEATURE_KEYS_CATEGORICAL:
        val = features.get(k, "")
        vec.append(float(hash(val) % 1000) / 1000.0)
    return vec


def _cosine_similarity(a: list, b: list) -> float:
    """Compute cosine similarity between two numeric vectors."""
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a))
    mag_b = math.sqrt(sum(x * x for x in b))
    if mag_a == 0.0 or mag_b == 0.0:
        return 0.0
    return dot / (mag_a * mag_b)


# ---------------------------------------------------------------------------
# Core API
# ---------------------------------------------------------------------------

def create_render_log(output_dir: str) -> str:
    """Create or initialize the render log directory.

    Creates: {output_dir}/render-logs/
    Returns: path to render-logs directory.
    """
    log_dir = _log_dir(output_dir)
    os.makedirs(log_dir, exist_ok=True)
    return log_dir


def log_slide_render(page_number: int, log_data: dict, output_dir: str) -> str:
    """Write a single slide's render parameters to disk.

    Creates: {output_dir}/render-logs/page-{NN:02d}.json

    Merges partial data -- can be called multiple times per page
    as different pipeline stages complete (layout retrieval -> rendering -> quality).

    Returns: path to the JSON file.
    """
    log_dir = create_render_log(output_dir)
    path = _page_path(page_number, output_dir)

    # Merge with existing data if present (supports incremental logging)
    existing = _read_json(path)
    merged = _shallow_merge(existing, log_data)

    # Always stamp page_number, timestamp, and version
    merged["page_number"] = page_number
    merged.setdefault("timestamp", _now_iso())
    merged["version"] = __version__

    _write_json(path, merged)
    return path


def get_slide_log(page_number: int, output_dir: str) -> dict:
    """Read a slide's render log from disk.

    Returns the log dict, or empty dict if not found.
    """
    path = _page_path(page_number, output_dir)
    return _read_json(path)


def update_slide_log(page_number: int, updates: dict, output_dir: str) -> str:
    """Update an existing slide log with additional data.

    Useful for adding quality metrics after Compass review.
    Merges new data into existing log (shallow merge, one level deep
    for nested dicts).

    Returns: path to the JSON file.
    """
    path = _page_path(page_number, output_dir)
    existing = _read_json(path)
    if not existing:
        # If no existing log, create a fresh one
        existing["page_number"] = page_number

    merged = _shallow_merge(existing, updates)
    merged["timestamp"] = _now_iso()
    merged["version"] = __version__

    _write_json(path, merged)
    return path


def generate_summary(output_dir: str) -> dict:
    """Generate a deck-level summary from all slide logs.

    Creates: {output_dir}/render-logs/_summary.json

    Returns summary dict with aggregated metrics.
    """
    pages = _enumerate_page_logs(output_dir)
    if not pages:
        summary = {
            "total_pages": 0,
            "layout_distribution": {},
            "avg_aesthetic_score": 0.0,
            "avg_density_score": 0.0,
            "total_validation_issues": 0,
            "theme_used": "",
            "total_render_time_ms": 0.0,
            "total_svg_size_bytes": 0,
            "pages_with_charts": 0,
            "pages_with_kpi": 0,
            "edit_operations_count": 0,
            "style_anchors": None,
            "pages": [],
        }
        return summary

    layout_dist = {}
    aesthetic_scores = []
    density_scores = []
    total_issues = 0
    theme_name = ""
    total_render_ms = 0.0
    total_svg_bytes = 0
    chart_pages = 0
    kpi_pages = 0
    edit_ops_count = 0
    page_summaries = []
    canonical_style_anchors = None  # first page's anchors win

    for pnum, fpath in pages:
        data = _read_json(fpath)
        if not data:
            continue

        # Layout distribution
        layout_id = data.get("layout_id", "unknown")
        layout_dist[layout_id] = layout_dist.get(layout_id, 0) + 1

        # Quality metrics
        quality = data.get("quality", {})
        aes = quality.get("aesthetic_score")
        if aes is not None:
            aesthetic_scores.append(float(aes))
        dens = quality.get("density_score")
        if dens is not None:
            density_scores.append(float(dens))
        issues = quality.get("validation_issues", 0)
        total_issues += int(issues)

        # Theme (take first non-empty)
        if not theme_name:
            theme = data.get("theme", {})
            theme_name = theme.get("theme_name", "")

        # Rendering stats
        rendering = data.get("rendering", {})
        total_render_ms += float(rendering.get("render_time_ms", 0))
        total_svg_bytes += int(rendering.get("svg_size_bytes", 0))

        # Content features
        features = data.get("content_features", {})
        if features.get("has_chart", False):
            chart_pages += 1
        if features.get("has_kpi", False):
            kpi_pages += 1

        # Edit operations
        edit_ops = data.get("edit_operations", [])
        edit_ops_count += len(edit_ops) if isinstance(edit_ops, list) else 0

        # Style anchors -- keep the first page's anchors as the canonical set
        # (anchors are typically extracted from the first content page and
        # reused across all subsequent pages for visual consistency)
        if canonical_style_anchors is None and "style_anchors" in data:
            canonical_style_anchors = data["style_anchors"]

        # Per-page summary entry
        page_summaries.append({
            "page": pnum,
            "layout": layout_id,
            "aesthetic": round(float(aes), 4) if aes is not None else None,
            "issues": int(issues),
        })

    n_pages = len(pages)
    avg_aesthetic = (
        round(sum(aesthetic_scores) / len(aesthetic_scores), 4)
        if aesthetic_scores else 0.0
    )
    avg_density = (
        round(sum(density_scores) / len(density_scores), 4)
        if density_scores else 0.0
    )

    summary = {
        "total_pages": n_pages,
        "layout_distribution": layout_dist,
        "avg_aesthetic_score": avg_aesthetic,
        "avg_density_score": avg_density,
        "total_validation_issues": total_issues,
        "theme_used": theme_name,
        "total_render_time_ms": round(total_render_ms, 2),
        "total_svg_size_bytes": total_svg_bytes,
        "pages_with_charts": chart_pages,
        "pages_with_kpi": kpi_pages,
        "edit_operations_count": edit_ops_count,
        "style_anchors": canonical_style_anchors,
        "pages": page_summaries,
    }

    # Write summary file
    log_dir = create_render_log(output_dir)
    summary_path = os.path.join(log_dir, _SUMMARY_FILE)
    _write_json(summary_path, summary)

    return summary


def find_similar_pages(
    output_dir: str, page_number: int, top_k: int = 3
) -> list:
    """Find pages with similar content features (for consistency checking).

    Useful for Compass to detect when similar content gets very different layouts.
    Returns list of {"page": int, "similarity": float, "layout": str}
    sorted by descending similarity, excluding the query page itself.
    """
    target_log = get_slide_log(page_number, output_dir)
    if not target_log:
        return []

    target_features = target_log.get("content_features", {})
    if not target_features:
        return []

    target_vec = _feature_vector(target_features)

    pages = _enumerate_page_logs(output_dir)
    candidates = []

    for pnum, fpath in pages:
        if pnum == page_number:
            continue
        data = _read_json(fpath)
        if not data:
            continue
        features = data.get("content_features", {})
        if not features:
            continue
        cand_vec = _feature_vector(features)
        sim = _cosine_similarity(target_vec, cand_vec)
        candidates.append({
            "page": pnum,
            "similarity": round(sim, 4),
            "layout": data.get("layout_id", "unknown"),
        })

    candidates.sort(key=lambda c: c["similarity"], reverse=True)
    return candidates[:top_k]


def replay_parameters(page_number: int, output_dir: str) -> dict:
    """Extract the minimal parameters needed to re-render a specific page.

    Returns a dict that can be fed back into the rendering pipeline.
    Useful for partial re-rendering when Compass flags issues.
    """
    log = get_slide_log(page_number, output_dir)
    if not log:
        return {}

    replay = {
        "page_number": page_number,
        "layout_id": log.get("layout_id", ""),
        "content_features": log.get("content_features", {}),
        "visual_strategy": log.get("visual_strategy", {}),
        "layout_solver_params": log.get("layout_solver_params", {}),
        "edit_operations": log.get("edit_operations", []),
        "theme": log.get("theme", {}),
    }

    # Include layout retrieval info if present (useful for re-ranking)
    if "layout_retrieval" in log:
        replay["layout_retrieval"] = log["layout_retrieval"]

    # Include style anchors if present (cross-page visual consistency params)
    if "style_anchors" in log:
        replay["style_anchors"] = log["style_anchors"]

    return replay


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------

def self_test() -> bool:
    """Run a comprehensive self-test.

    Creates a temporary directory, logs 5 sample pages, generates a
    summary, finds similar pages, extracts replay parameters, and
    verifies update behaviour.

    Returns True on success, False on any failure.
    """
    print("=" * 60)
    print("slide_render_log.py -- self-test")
    print("=" * 60)

    passed = 0
    failed = 0

    def _check(label: str, condition: bool, detail: str = ""):
        nonlocal passed, failed
        status = "PASS" if condition else "FAIL"
        if not condition:
            failed += 1
        else:
            passed += 1
        msg = f"  [{status}] {label}"
        if detail and not condition:
            msg += f"  -- {detail}"
        print(msg)

    tmp_dir = tempfile.mkdtemp(prefix="slide_render_log_test_")
    try:
        # ---- init ----
        log_dir = create_render_log(tmp_dir)
        _check("create_render_log creates directory", os.path.isdir(log_dir))

        # ---- log 5 pages ----
        sample_pages = [
            {
                "page_number": 1,
                "layout_id": "SPC-01",
                "content_features": {
                    "title": "Quarterly Business Review",
                    "bullet_count": 0,
                    "card_count": 0,
                    "has_chart": False,
                    "has_kpi": False,
                    "text_density": "low",
                    "narrative_function": "cover",
                    "emotion": "confident",
                },
                "theme": {
                    "theme_name": "Consulting Navy",
                    "primary_color": "#0A2E5A",
                    "font_title": "Microsoft YaHei",
                    "font_body": "Microsoft YaHei",
                },
                "rendering": {
                    "svg_file": "slides/page-01.svg",
                    "render_time_ms": 120.5,
                    "svg_size_bytes": 8200,
                    "element_count": 15,
                },
            },
            {
                "page_number": 2,
                "layout_id": "S-01",
                "content_features": {
                    "title": "Market Overview",
                    "bullet_count": 4,
                    "card_count": 0,
                    "has_chart": False,
                    "has_kpi": False,
                    "text_density": "medium",
                    "narrative_function": "context",
                    "emotion": "neutral",
                },
                "layout_retrieval": {
                    "score": 0.92,
                    "alternatives": [
                        {"id": "S-02", "score": 0.85},
                        {"id": "V-01", "score": 0.71},
                    ],
                    "keyword_matches": ["market", "overview", "trends"],
                },
                "style_anchors": {
                    "primary_palette": ["#0A2E5A", "#1A5276", "#D4E6F1"],
                    "title_font_size": 28,
                    "body_font_size": 14,
                    "card_border_radius": 8,
                    "section_divider_style": "gradient",
                },
                "rendering": {
                    "svg_file": "slides/page-02.svg",
                    "render_time_ms": 230.1,
                    "svg_size_bytes": 14500,
                    "element_count": 42,
                },
            },
            {
                "page_number": 3,
                "layout_id": "V-01",
                "content_features": {
                    "title": "Revenue Growth",
                    "bullet_count": 2,
                    "card_count": 3,
                    "has_chart": True,
                    "has_kpi": True,
                    "text_density": "medium",
                    "narrative_function": "evidence",
                    "emotion": "optimistic",
                },
                "visual_strategy": {
                    "chart_type": "bar",
                    "color_emphasis": "primary",
                    "visual_weight": "heavy",
                },
                "layout_solver_params": {
                    "layout_type": "chart-plus-cards",
                    "overrides": {"chart_height": 320},
                    "solved_coordinates": {
                        "chart": {"x": 40, "y": 100, "w": 700, "h": 320},
                        "cards": {"x": 760, "y": 100, "w": 480, "h": 320},
                    },
                },
                "edit_operations": [
                    {
                        "type": "text_replace",
                        "selector": "#title",
                        "params": {"text": "Revenue Growth FY24"},
                    },
                    {
                        "type": "chart_swap",
                        "selector": "#main-chart",
                        "params": {"chart_data_ref": "revenue_q1_q4"},
                    },
                ],
                "theme": {
                    "theme_name": "Consulting Navy",
                    "primary_color": "#0A2E5A",
                    "font_title": "Microsoft YaHei",
                    "font_body": "Microsoft YaHei",
                },
                "rendering": {
                    "svg_file": "slides/page-03.svg",
                    "render_time_ms": 450.8,
                    "svg_size_bytes": 28700,
                    "element_count": 87,
                },
            },
            {
                "page_number": 4,
                "layout_id": "S-02",
                "content_features": {
                    "title": "Competitive Landscape",
                    "bullet_count": 5,
                    "card_count": 0,
                    "has_chart": False,
                    "has_kpi": False,
                    "text_density": "medium",
                    "narrative_function": "context",
                    "emotion": "neutral",
                },
                "rendering": {
                    "svg_file": "slides/page-04.svg",
                    "render_time_ms": 195.3,
                    "svg_size_bytes": 12100,
                    "element_count": 38,
                },
            },
            {
                "page_number": 5,
                "layout_id": "SPC-02",
                "content_features": {
                    "title": "Thank You",
                    "bullet_count": 0,
                    "card_count": 0,
                    "has_chart": False,
                    "has_kpi": False,
                    "text_density": "low",
                    "narrative_function": "closing",
                    "emotion": "warm",
                },
                "rendering": {
                    "svg_file": "slides/page-05.svg",
                    "render_time_ms": 95.0,
                    "svg_size_bytes": 5400,
                    "element_count": 10,
                },
            },
        ]

        for page_data in sample_pages:
            pnum = page_data["page_number"]
            path = log_slide_render(pnum, page_data, tmp_dir)
            _check(
                f"log_slide_render page {pnum:02d}",
                os.path.isfile(path),
                f"expected file at {path}",
            )

        # ---- get_slide_log ----
        p3_log = get_slide_log(3, tmp_dir)
        _check("get_slide_log returns data", bool(p3_log))
        _check(
            "get_slide_log layout_id correct",
            p3_log.get("layout_id") == "V-01",
        )
        _check(
            "get_slide_log has edit_operations",
            len(p3_log.get("edit_operations", [])) == 2,
        )

        # ---- get non-existent page ----
        p99 = get_slide_log(99, tmp_dir)
        _check("get_slide_log missing page returns {}", p99 == {})

        # ---- update_slide_log (add quality metrics) ----
        quality_update = {
            "quality": {
                "aesthetic_score": 0.88,
                "density_score": 0.75,
                "validation_issues": 2,
            }
        }
        upath = update_slide_log(3, quality_update, tmp_dir)
        _check("update_slide_log returns path", os.path.isfile(upath))
        p3_updated = get_slide_log(3, tmp_dir)
        _check(
            "quality.aesthetic_score persisted",
            p3_updated.get("quality", {}).get("aesthetic_score") == 0.88,
        )
        _check(
            "original layout_id preserved after update",
            p3_updated.get("layout_id") == "V-01",
        )
        _check(
            "version stamped after update",
            p3_updated.get("version") == __version__,
        )

        # Add quality to other pages too for summary
        update_slide_log(1, {
            "quality": {
                "aesthetic_score": 0.95,
                "density_score": 0.90,
                "validation_issues": 0,
            }
        }, tmp_dir)
        update_slide_log(2, {
            "quality": {
                "aesthetic_score": 0.82,
                "density_score": 0.78,
                "validation_issues": 1,
            }
        }, tmp_dir)
        update_slide_log(4, {
            "quality": {
                "aesthetic_score": 0.79,
                "density_score": 0.72,
                "validation_issues": 3,
            }
        }, tmp_dir)
        update_slide_log(5, {
            "quality": {
                "aesthetic_score": 0.91,
                "density_score": 0.88,
                "validation_issues": 0,
            }
        }, tmp_dir)

        # ---- incremental log (partial data merge) ----
        inc_path = log_slide_render(
            2,
            {"visual_strategy": {"chart_type": "", "color_emphasis": "secondary", "visual_weight": "light"}},
            tmp_dir,
        )
        p2_merged = get_slide_log(2, tmp_dir)
        _check(
            "incremental log preserves layout_id",
            p2_merged.get("layout_id") == "S-01",
        )
        _check(
            "incremental log adds visual_strategy",
            p2_merged.get("visual_strategy", {}).get("color_emphasis") == "secondary",
        )

        # ---- generate_summary ----
        summary = generate_summary(tmp_dir)
        _check("summary total_pages == 5", summary.get("total_pages") == 5)
        _check(
            "summary layout_distribution has SPC-01",
            "SPC-01" in summary.get("layout_distribution", {}),
        )
        _check(
            "summary avg_aesthetic_score > 0",
            summary.get("avg_aesthetic_score", 0) > 0,
        )
        _check(
            "summary total_validation_issues == 6",
            summary.get("total_validation_issues") == 6,
            f"got {summary.get('total_validation_issues')}",
        )
        _check(
            "summary pages_with_charts == 1",
            summary.get("pages_with_charts") == 1,
        )
        _check(
            "summary pages_with_kpi == 1",
            summary.get("pages_with_kpi") == 1,
        )
        _check(
            "summary edit_operations_count == 2",
            summary.get("edit_operations_count") == 2,
        )
        _check(
            "summary theme_used == 'Consulting Navy'",
            summary.get("theme_used") == "Consulting Navy",
        )
        _check(
            "summary has pages list",
            len(summary.get("pages", [])) == 5,
        )
        _check(
            "summary includes style_anchors from first content page",
            summary.get("style_anchors") is not None
            and summary["style_anchors"].get("section_divider_style") == "gradient",
        )
        summary_file = os.path.join(log_dir, _SUMMARY_FILE)
        _check(
            "_summary.json written to disk",
            os.path.isfile(summary_file),
        )

        # ---- find_similar_pages ----
        similar = find_similar_pages(tmp_dir, 2, top_k=3)
        _check(
            "find_similar_pages returns results",
            len(similar) > 0,
        )
        _check(
            "similar pages do not include query page",
            all(s["page"] != 2 for s in similar),
        )
        _check(
            "similar results have required keys",
            all(
                set(s.keys()) == {"page", "similarity", "layout"}
                for s in similar
            ),
        )
        # Page 4 has similar features to page 2 (both context, medium density, no chart/kpi)
        page_4_found = any(s["page"] == 4 for s in similar)
        _check(
            "page 4 is among similar pages to page 2",
            page_4_found,
        )

        # Similar for non-existent page
        sim_99 = find_similar_pages(tmp_dir, 99)
        _check("similar for missing page returns []", sim_99 == [])

        # ---- replay_parameters ----
        replay = replay_parameters(3, tmp_dir)
        _check("replay has layout_id", replay.get("layout_id") == "V-01")
        _check("replay has content_features", bool(replay.get("content_features")))
        _check("replay has layout_solver_params", bool(replay.get("layout_solver_params")))
        _check("replay has edit_operations", len(replay.get("edit_operations", [])) == 2)
        _check("replay has theme", bool(replay.get("theme")))
        _check("replay page 3 omits layout_retrieval (never logged)", "layout_retrieval" not in replay)

        replay_2 = replay_parameters(2, tmp_dir)
        _check(
            "replay page 2 includes layout_retrieval",
            "layout_retrieval" in replay_2,
        )
        _check(
            "replay page 2 includes style_anchors",
            "style_anchors" in replay_2
            and replay_2["style_anchors"].get("primary_palette") is not None,
        )

        replay_1 = replay_parameters(1, tmp_dir)
        _check(
            "replay page 1 omits layout_retrieval (never logged)",
            "layout_retrieval" not in replay_1,
        )
        _check(
            "replay page 1 omits style_anchors (never logged)",
            "style_anchors" not in replay_1,
        )

        replay_99 = replay_parameters(99, tmp_dir)
        _check("replay missing page returns {}", replay_99 == {})

        # ---- file naming convention ----
        expected_files = [
            "page-01.json", "page-02.json", "page-03.json",
            "page-04.json", "page-05.json", "_summary.json",
        ]
        actual_files = os.listdir(log_dir)
        for ef in expected_files:
            _check(f"file {ef} exists in log dir", ef in actual_files)

        # ---- JSON readability (indent=2) ----
        with open(os.path.join(log_dir, "page-03.json"), "r", encoding="utf-8") as fh:
            raw = fh.read()
        _check(
            "JSON file uses indent=2",
            '  "page_number"' in raw,
        )
        _check(
            "JSON file contains non-ASCII-safe content",
            "Revenue Growth" in raw,
        )

    except Exception as exc:
        print(f"  [FAIL] Unexpected exception: {exc}")
        import traceback
        traceback.print_exc()
        failed += 1
    finally:
        # Cleanup
        import shutil
        shutil.rmtree(tmp_dir, ignore_errors=True)

    # ---- report ----
    total = passed + failed
    print()
    print(f"  Results: {passed}/{total} passed, {failed} failed")
    print("=" * 60)
    return failed == 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cli_init(args):
    log_dir = create_render_log(args.output_dir)
    print(f"Initialized render log directory: {log_dir}")


def _cli_log(args):
    page_number = args.page_number
    json_path = args.json_file
    output_dir = args.output_dir

    if not os.path.isfile(json_path):
        print(f"Error: JSON file not found: {json_path}", file=sys.stderr)
        sys.exit(1)

    with open(json_path, "r", encoding="utf-8") as fh:
        log_data = json.load(fh)

    path = log_slide_render(page_number, log_data, output_dir)
    print(f"Logged page {page_number:02d}: {path}")


def _cli_get(args):
    data = get_slide_log(args.page_number, args.output_dir)
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        if not data:
            print(f"No log found for page {args.page_number:02d}")
        else:
            print(f"Page {args.page_number:02d} render log:")
            print(f"  Layout:       {data.get('layout_id', 'n/a')}")
            features = data.get("content_features", {})
            print(f"  Title:        {features.get('title', 'n/a')}")
            print(f"  Bullets:      {features.get('bullet_count', 'n/a')}")
            print(f"  Cards:        {features.get('card_count', 'n/a')}")
            print(f"  Has chart:    {features.get('has_chart', 'n/a')}")
            print(f"  Has KPI:      {features.get('has_kpi', 'n/a')}")
            print(f"  Density:      {features.get('text_density', 'n/a')}")
            print(f"  Function:     {features.get('narrative_function', 'n/a')}")
            print(f"  Emotion:      {features.get('emotion', 'n/a')}")
            quality = data.get("quality", {})
            print(f"  Aesthetic:    {quality.get('aesthetic_score', 'n/a')}")
            print(f"  Density:      {quality.get('density_score', 'n/a')}")
            print(f"  Issues:       {quality.get('validation_issues', 'n/a')}")
            rendering = data.get("rendering", {})
            print(f"  SVG file:     {rendering.get('svg_file', 'n/a')}")
            print(f"  Render time:  {rendering.get('render_time_ms', 'n/a')} ms")
            print(f"  SVG size:     {rendering.get('svg_size_bytes', 'n/a')} bytes")
            print(f"  Elements:     {rendering.get('element_count', 'n/a')}")
            print(f"  Timestamp:    {data.get('timestamp', 'n/a')}")
            print(f"  Version:      {data.get('version', 'n/a')}")


def _cli_update(args):
    page_number = args.page_number
    json_path = args.json_file
    output_dir = args.output_dir

    if not os.path.isfile(json_path):
        print(f"Error: JSON file not found: {json_path}", file=sys.stderr)
        sys.exit(1)

    with open(json_path, "r", encoding="utf-8") as fh:
        updates = json.load(fh)

    path = update_slide_log(page_number, updates, output_dir)
    print(f"Updated page {page_number:02d}: {path}")


def _cli_summary(args):
    summary = generate_summary(args.output_dir)
    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        print(f"Deck Summary ({summary['total_pages']} pages)")
        print("-" * 40)
        print(f"  Theme:               {summary['theme_used']}")
        print(f"  Avg aesthetic:       {summary['avg_aesthetic_score']}")
        print(f"  Avg density:         {summary['avg_density_score']}")
        print(f"  Validation issues:   {summary['total_validation_issues']}")
        print(f"  Total render time:   {summary['total_render_time_ms']} ms")
        print(f"  Total SVG size:      {summary['total_svg_size_bytes']} bytes")
        print(f"  Pages with charts:   {summary['pages_with_charts']}")
        print(f"  Pages with KPIs:     {summary['pages_with_kpi']}")
        print(f"  Edit operations:     {summary['edit_operations_count']}")
        print()
        print("  Layout distribution:")
        for lid, cnt in sorted(summary["layout_distribution"].items()):
            print(f"    {lid}: {cnt}")
        print()
        print("  Per-page:")
        for p in summary["pages"]:
            aes_str = f"{p['aesthetic']:.4f}" if p["aesthetic"] is not None else "n/a"
            print(f"    Page {p['page']:02d}  [{p['layout']}]  aesthetic={aes_str}  issues={p['issues']}")


def _cli_similar(args):
    results = find_similar_pages(args.output_dir, args.page_number, top_k=args.top_k)
    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        if not results:
            print(f"No similar pages found for page {args.page_number:02d}")
        else:
            print(f"Pages similar to page {args.page_number:02d}:")
            for r in results:
                print(f"  Page {r['page']:02d}  similarity={r['similarity']:.4f}  layout={r['layout']}")


def _cli_replay(args):
    replay = replay_parameters(args.page_number, args.output_dir)
    if args.json:
        print(json.dumps(replay, indent=2, ensure_ascii=False))
    else:
        if not replay:
            print(f"No log found for page {args.page_number:02d}")
        else:
            print(f"Replay parameters for page {args.page_number:02d}:")
            print(f"  Layout:          {replay.get('layout_id', 'n/a')}")
            features = replay.get("content_features", {})
            print(f"  Title:           {features.get('title', 'n/a')}")
            print(f"  Chart:           {features.get('has_chart', False)}")
            print(f"  KPI:             {features.get('has_kpi', False)}")
            print(f"  Bullets:         {features.get('bullet_count', 0)}")
            print(f"  Cards:           {features.get('card_count', 0)}")
            vs = replay.get("visual_strategy", {})
            print(f"  Chart type:      {vs.get('chart_type', 'n/a')}")
            print(f"  Visual weight:   {vs.get('visual_weight', 'n/a')}")
            ls = replay.get("layout_solver_params", {})
            print(f"  Layout type:     {ls.get('layout_type', 'n/a')}")
            eo = replay.get("edit_operations", [])
            print(f"  Edit operations: {len(eo)}")
            theme = replay.get("theme", {})
            print(f"  Theme:           {theme.get('theme_name', 'n/a')}")


def _cli_test(args):
    success = self_test()
    sys.exit(0 if success else 1)


def main():
    parser = argparse.ArgumentParser(
        prog="slide_render_log",
        description="Slide Rendering Log and Trace System for DeckStudio-Den",
    )
    sub = parser.add_subparsers(dest="command", help="Available commands")

    # init
    p_init = sub.add_parser("init", help="Initialize render log directory")
    p_init.add_argument("output_dir", help="Output directory (deck root)")

    # log
    p_log = sub.add_parser("log", help="Log a slide's render parameters")
    p_log.add_argument("page_number", type=int, help="Slide page number")
    p_log.add_argument("json_file", help="Path to JSON file with log data")
    p_log.add_argument("output_dir", help="Output directory (deck root)")

    # get
    p_get = sub.add_parser("get", help="Read a slide's render log")
    p_get.add_argument("page_number", type=int, help="Slide page number")
    p_get.add_argument("output_dir", help="Output directory (deck root)")
    p_get.add_argument("--json", action="store_true", help="Output raw JSON")

    # update
    p_update = sub.add_parser("update", help="Update an existing slide log")
    p_update.add_argument("page_number", type=int, help="Slide page number")
    p_update.add_argument("json_file", help="Path to JSON file with updates")
    p_update.add_argument("output_dir", help="Output directory (deck root)")

    # summary
    p_summary = sub.add_parser("summary", help="Generate deck-level summary")
    p_summary.add_argument("output_dir", help="Output directory (deck root)")
    p_summary.add_argument("--json", action="store_true", help="Output raw JSON")

    # similar
    p_similar = sub.add_parser("similar", help="Find similar pages")
    p_similar.add_argument("page_number", type=int, help="Reference page number")
    p_similar.add_argument("output_dir", help="Output directory (deck root)")
    p_similar.add_argument("--top-k", type=int, default=3, help="Number of results")
    p_similar.add_argument("--json", action="store_true", help="Output raw JSON")

    # replay
    p_replay = sub.add_parser("replay", help="Extract replay parameters")
    p_replay.add_argument("page_number", type=int, help="Slide page number")
    p_replay.add_argument("output_dir", help="Output directory (deck root)")
    p_replay.add_argument("--json", action="store_true", help="Output raw JSON")

    # test
    sub.add_parser("test", help="Run self-test")

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    dispatch = {
        "init": _cli_init,
        "log": _cli_log,
        "get": _cli_get,
        "update": _cli_update,
        "summary": _cli_summary,
        "similar": _cli_similar,
        "replay": _cli_replay,
        "test": _cli_test,
    }

    handler = dispatch.get(args.command)
    if handler:
        handler(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
