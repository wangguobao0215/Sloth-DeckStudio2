"""
test_chart_renderer.py -- Unit tests for assets/chart_renderer.py

Covers:
  - Config validation (missing keys, empty data, invalid type, KPI card)
  - Smoke tests for all 16 chart types with minimal valid data
  - Theme save/restore (per-render theme and global theme preservation)
  - Edge cases (single data point, negative values, very large values)

Run: python -m pytest tests/test_chart_renderer.py -v
  or: python -m unittest tests.test_chart_renderer -v
"""

import os
import sys
import unittest

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "assets"))

import chart_renderer
from chart_renderer import render_chart, apply_theme, reset_theme, COLORS, SERIES_COLORS


# ---------------------------------------------------------------------------
# Helper: build minimal valid config for each chart type
# ---------------------------------------------------------------------------

def _make_config(chart_type, **overrides):
    """Generate a minimal valid config for the given chart type.

    The returned dict satisfies both ``_validate_config`` (which checks
    for ``data.categories`` / ``data.series`` / ``kpis``) *and* the
    individual renderer's own data-access patterns.
    """

    # -- charts with non-standard config shapes -------------------------

    if chart_type == "kpi_card":
        cfg = {
            "type": "kpi_card",
            "width": 600,
            "height": 400,
            "x": 80,
            "y": 130,
            "kpis": [
                {"label": "Revenue", "value": "2.4B", "change": "+12%", "direction": "up"},
            ],
        }
        cfg.update(overrides)
        return cfg

    if chart_type == "gauge":
        # Validation requires 'data' dict with non-empty 'series'
        # (gauge is exempted from 'categories' but NOT from 'series').
        # Renderer reads value/min/max directly from config.
        cfg = {
            "type": "gauge",
            "width": 600,
            "height": 400,
            "x": 80,
            "y": 130,
            "data": {"series": [{"name": "s", "values": [73]}]},
            "value": 73,
            "min": 0,
            "max": 100,
            "label": "Completion",
        }
        cfg.update(overrides)
        return cfg

    if chart_type == "scatter":
        # Validation: requires 'data' dict, but categories and series are
        # exempted.  Renderer reads data["series"][*]["points"].
        cfg = {
            "type": "scatter",
            "width": 600,
            "height": 400,
            "x": 80,
            "y": 130,
            "data": {
                "series": [
                    {"name": "Group A", "points": [[10, 20], [30, 40], [50, 60]]},
                ],
            },
        }
        cfg.update(overrides)
        return cfg

    if chart_type == "radar":
        # Validation requires data["categories"]; renderer reads data["axes"].
        cfg = {
            "type": "radar",
            "width": 600,
            "height": 400,
            "x": 80,
            "y": 130,
            "data": {
                "categories": ["Speed", "Power", "Defense", "Agility", "Luck"],
                "axes": ["Speed", "Power", "Defense", "Agility", "Luck"],
                "series": [{"name": "Player", "values": [80, 60, 90, 70, 85]}],
            },
        }
        cfg.update(overrides)
        return cfg

    if chart_type == "funnel":
        # Validation: standard data with categories+series.
        # Renderer reads config["stages"].
        cfg = {
            "type": "funnel",
            "width": 600,
            "height": 400,
            "x": 80,
            "y": 130,
            "data": {
                "categories": ["Visit", "Sign up", "Purchase"],
                "series": [{"name": "s", "values": [10000, 5000, 2000]}],
            },
            "stages": [
                {"label": "Visit", "value": 10000},
                {"label": "Sign up", "value": 5000},
                {"label": "Purchase", "value": 2000},
            ],
        }
        cfg.update(overrides)
        return cfg

    if chart_type == "waffle":
        # Validation: standard data with categories+series.
        # Renderer reads config["categories"] (list of label/value dicts).
        cfg = {
            "type": "waffle",
            "width": 600,
            "height": 400,
            "x": 80,
            "y": 130,
            "data": {
                "categories": ["Done"],
                "series": [{"name": "s", "values": [65]}],
            },
            "categories": [
                {"label": "Completed", "value": 65},
                {"label": "Remaining", "value": 35},
            ],
        }
        cfg.update(overrides)
        return cfg

    if chart_type == "gantt":
        # Validation: standard data with categories+series.
        # Renderer reads config["tasks"] and config["phases"].
        cfg = {
            "type": "gantt",
            "width": 600,
            "height": 400,
            "x": 80,
            "y": 130,
            "data": {
                "categories": ["Phase 1"],
                "series": [{"name": "s", "values": [1]}],
            },
            "tasks": [
                {"name": "Research", "start": 0, "duration": 3, "status": "completed"},
                {"name": "Design", "start": 3, "duration": 2, "status": "in_progress"},
            ],
            "phases": ["Week 1", "Week 2", "Week 3", "Week 4", "Week 5"],
        }
        cfg.update(overrides)
        return cfg

    # -- standard charts (bar, line, horizontal_bar, waterfall, area,
    #    lollipop, donut, multi_line, stacked_bar) ----------------------

    cfg = {
        "type": chart_type,
        "width": 600,
        "height": 400,
        "x": 80,
        "y": 130,
        "data": {
            "categories": ["Q1", "Q2", "Q3"],
            "series": [
                {"name": "Series1", "values": [100, 200, 300]},
            ],
        },
    }

    # donut needs enough values so proportions are meaningful
    if chart_type == "donut":
        cfg["data"]["categories"] = ["A", "B", "C"]
        cfg["data"]["series"] = [{"name": "Share", "values": [40, 35, 25]}]

    # multi_line benefits from two series
    if chart_type == "multi_line":
        cfg["data"]["series"].append(
            {"name": "Series2", "values": [80, 150, 250]}
        )

    # stacked_bar benefits from two series
    if chart_type == "stacked_bar":
        cfg["data"]["series"].append(
            {"name": "Series2", "values": [50, 80, 120]}
        )

    cfg.update(overrides)
    return cfg


# ===================================================================
# 1. Config validation tests  (exercise _validate_config via render_chart)
# ===================================================================


class TestConfigValidation(unittest.TestCase):
    """Test that _validate_config (called inside render_chart) catches
    structural errors and returns appropriate error / empty SVG fragments."""

    def test_missing_data_key_returns_error_svg(self):
        """A standard chart without 'data' should produce an error SVG."""
        config = {"type": "bar", "width": 600, "height": 400}
        result = render_chart(config)
        self.assertIn("Chart Error", result)
        self.assertIn("missing 'data' key", result)

    def test_missing_categories_key_returns_error_svg(self):
        """Standard chart data without 'categories' should produce an error SVG."""
        config = {
            "type": "bar",
            "data": {"series": [{"name": "S", "values": [1, 2, 3]}]},
        }
        result = render_chart(config)
        self.assertIn("Chart Error", result)
        self.assertIn("missing 'categories' key", result)

    def test_missing_series_key_returns_error_svg(self):
        """Standard chart data without 'series' should produce an error SVG."""
        config = {
            "type": "bar",
            "data": {"categories": ["A", "B"]},
        }
        result = render_chart(config)
        self.assertIn("Chart Error", result)
        self.assertIn("missing 'series' key", result)

    def test_empty_categories_returns_empty_data_svg(self):
        """Empty categories list should produce a graceful empty-data SVG."""
        config = {
            "type": "bar",
            "data": {"categories": [], "series": [{"name": "S", "values": []}]},
        }
        result = render_chart(config)
        self.assertIn("chart-empty", result)
        self.assertIn("No data available", result)
        self.assertNotIn("Chart Error", result)

    def test_empty_series_returns_empty_data_svg(self):
        """Empty series list should produce a graceful empty-data SVG."""
        config = {
            "type": "bar",
            "data": {"categories": ["A", "B"], "series": []},
        }
        result = render_chart(config)
        self.assertIn("chart-empty", result)
        self.assertIn("No data available", result)
        self.assertNotIn("Chart Error", result)

    def test_kpi_card_missing_kpis_key_returns_error_svg(self):
        """kpi_card without 'kpis' key should produce an error SVG."""
        config = {"type": "kpi_card", "width": 600, "height": 400}
        result = render_chart(config)
        self.assertIn("Chart Error", result)
        self.assertIn("missing 'kpis' key", result)

    def test_invalid_chart_type_returns_unsupported_svg(self):
        """An unrecognised chart type should produce an unsupported-type message."""
        config = {
            "type": "treemap_xyz",
            "data": {"categories": ["A"], "series": [{"name": "S", "values": [1]}]},
        }
        result = render_chart(config)
        # The unsupported message contains the Chinese text and the escaped type name
        self.assertIn("treemap_xyz", result)
        # Should NOT be a validation error
        self.assertNotIn("Chart Error", result)

    def test_valid_config_returns_real_svg(self):
        """A valid bar config should return SVG content that is NOT an error."""
        config = _make_config("bar")
        result = render_chart(config)
        self.assertTrue(len(result) > 0)
        self.assertIn("<", result)
        self.assertNotIn("Chart Error", result)
        self.assertNotIn("chart-empty", result)


# ===================================================================
# 2. Smoke tests for all 16 chart types
# ===================================================================


class TestChartSmoke(unittest.TestCase):
    """Smoke test every registered chart type with minimal valid data.

    Each test asserts:
      - the result is a non-empty string containing '<' (SVG markup)
      - the result does NOT contain 'Chart Error' (validation passed)
    """

    ALL_TYPES = [
        "bar", "line", "horizontal_bar", "waterfall", "area", "lollipop",
        "donut", "kpi_card", "multi_line", "stacked_bar", "radar", "funnel",
        "scatter", "gauge", "waffle", "gantt",
    ]

    def _render_and_assert(self, chart_type):
        config = _make_config(chart_type)
        result = render_chart(config)
        self.assertIsInstance(result, str, f"{chart_type}: result must be a string")
        self.assertTrue(len(result) > 0, f"{chart_type}: result must be non-empty")
        self.assertIn("<", result, f"{chart_type}: result must contain SVG markup")
        self.assertNotIn(
            "Chart Error", result,
            f"{chart_type}: result should NOT contain a validation error",
        )

    def test_bar(self):
        self._render_and_assert("bar")

    def test_line(self):
        self._render_and_assert("line")

    def test_horizontal_bar(self):
        self._render_and_assert("horizontal_bar")

    def test_waterfall(self):
        self._render_and_assert("waterfall")

    def test_area(self):
        self._render_and_assert("area")

    def test_lollipop(self):
        self._render_and_assert("lollipop")

    def test_donut(self):
        self._render_and_assert("donut")

    def test_kpi_card(self):
        self._render_and_assert("kpi_card")

    def test_multi_line(self):
        self._render_and_assert("multi_line")

    def test_stacked_bar(self):
        self._render_and_assert("stacked_bar")

    def test_radar(self):
        self._render_and_assert("radar")

    def test_funnel(self):
        self._render_and_assert("funnel")

    def test_scatter(self):
        self._render_and_assert("scatter")

    def test_gauge(self):
        self._render_and_assert("gauge")

    def test_waffle(self):
        self._render_and_assert("waffle")

    def test_gantt(self):
        self._render_and_assert("gantt")


# ===================================================================
# 3. Theme save / restore tests
# ===================================================================


class TestThemeSaveRestore(unittest.TestCase):
    """Verify that render_chart with a ``theme`` argument temporarily
    applies the theme and then restores the previous global state."""

    def setUp(self):
        reset_theme()

    def tearDown(self):
        reset_theme()

    def test_per_render_theme_restores_colors(self):
        """After rendering with a per-call theme, COLORS must be restored."""
        # Record the pre-render state
        original_primary = dict(COLORS)["primary"]
        original_accent = dict(COLORS)["accent"]

        # Build a theme that overrides primary and accent
        render_theme = {
            "chart_colors": {"primary": "#FF0000", "accent": "#00FF00"},
        }

        config = _make_config("bar")
        render_chart(config, theme=render_theme)

        # After render, globals must be restored
        self.assertEqual(COLORS["primary"], original_primary)
        self.assertEqual(COLORS["accent"], original_accent)

    def test_per_render_theme_restores_series_colors(self):
        """After rendering with a per-call theme, SERIES_COLORS must be restored."""
        original_series = list(SERIES_COLORS)

        render_theme = {
            "series_colors": ["#111111", "#222222", "#333333"],
        }

        config = _make_config("bar")
        render_chart(config, theme=render_theme)

        self.assertEqual(list(SERIES_COLORS), original_series)

    def test_per_render_theme_restores_fonts(self):
        """FONT_BODY and FONT_MONO must be restored after per-render theme."""
        original_body = chart_renderer.FONT_BODY
        original_mono = chart_renderer.FONT_MONO

        render_theme = {
            "fonts": {
                "body": "CustomFont, sans-serif",
                "mono": "CustomMono, monospace",
            },
        }

        config = _make_config("bar")
        render_chart(config, theme=render_theme)

        self.assertEqual(chart_renderer.FONT_BODY, original_body)
        self.assertEqual(chart_renderer.FONT_MONO, original_mono)

    def test_global_theme_preserved_after_per_render_theme(self):
        """Applying a global theme, then rendering with a *different* per-call
        theme must restore the global theme -- NOT reset to hardcoded defaults."""
        # Step 1: apply a global theme
        global_theme = {
            "chart_colors": {"primary": "#AABBCC", "accent": "#DDEEFF"},
        }
        apply_theme(global_theme)
        self.assertEqual(COLORS["primary"], "#AABBCC")
        self.assertEqual(COLORS["accent"], "#DDEEFF")

        # Step 2: render with a different per-call theme
        per_render_theme = {
            "chart_colors": {"primary": "#112233", "accent": "#445566"},
        }
        config = _make_config("bar")
        render_chart(config, theme=per_render_theme)

        # Step 3: the global theme should still be in effect
        self.assertEqual(
            COLORS["primary"], "#AABBCC",
            "Global primary must be restored, not reset to default",
        )
        self.assertEqual(
            COLORS["accent"], "#DDEEFF",
            "Global accent must be restored, not reset to default",
        )

    def test_global_theme_not_leaked_by_per_render_theme(self):
        """Per-render theme values must NOT leak into the global state."""
        global_theme = {
            "chart_colors": {"primary": "#AABBCC"},
        }
        apply_theme(global_theme)

        per_render_theme = {
            "chart_colors": {"primary": "#LEAKED"},
        }
        config = _make_config("bar")
        render_chart(config, theme=per_render_theme)

        self.assertNotEqual(COLORS["primary"], "#LEAKED")
        self.assertEqual(COLORS["primary"], "#AABBCC")

    def test_render_without_theme_leaves_globals_untouched(self):
        """Rendering without a theme argument must not alter any globals."""
        snapshot_colors = dict(COLORS)
        snapshot_series = list(SERIES_COLORS)

        config = _make_config("bar")
        render_chart(config)

        self.assertEqual(dict(COLORS), snapshot_colors)
        self.assertEqual(list(SERIES_COLORS), snapshot_series)


# ===================================================================
# 4. Edge cases
# ===================================================================


class TestEdgeCases(unittest.TestCase):
    """Edge-case data that might trip up renderers."""

    def setUp(self):
        reset_theme()

    def tearDown(self):
        reset_theme()

    # -- single data point -------------------------------------------

    def test_bar_single_data_point(self):
        config = _make_config(
            "bar",
            data={"categories": ["Only"], "series": [{"name": "S", "values": [42]}]},
        )
        result = render_chart(config)
        self.assertNotIn("Chart Error", result)
        self.assertIn("<", result)

    def test_line_single_data_point(self):
        config = _make_config(
            "line",
            data={"categories": ["Only"], "series": [{"name": "S", "values": [55]}]},
        )
        result = render_chart(config)
        self.assertNotIn("Chart Error", result)
        self.assertIn("<", result)

    def test_donut_single_segment(self):
        config = _make_config(
            "donut",
            data={
                "categories": ["Whole"],
                "series": [{"name": "S", "values": [100]}],
            },
        )
        result = render_chart(config)
        self.assertNotIn("Chart Error", result)
        self.assertIn("<", result)

    def test_scatter_single_point(self):
        config = _make_config(
            "scatter",
            data={"series": [{"name": "Solo", "points": [[5, 10]]}]},
        )
        # scatter with a single point -- renderer must not crash
        result = render_chart(config)
        self.assertNotIn("Chart Error", result)
        self.assertIn("<", result)

    def test_kpi_card_single_kpi(self):
        config = _make_config(
            "kpi_card",
            kpis=[{"label": "Users", "value": "1,234", "change": "+5%", "direction": "up"}],
        )
        result = render_chart(config)
        self.assertNotIn("Chart Error", result)
        self.assertIn("<", result)

    # -- negative values ---------------------------------------------

    def test_bar_negative_values(self):
        config = _make_config(
            "bar",
            data={
                "categories": ["Loss", "Gain", "Loss"],
                "series": [{"name": "P&L", "values": [-50, 120, -30]}],
            },
        )
        result = render_chart(config)
        self.assertNotIn("Chart Error", result)
        self.assertIn("<", result)

    def test_line_negative_values(self):
        config = _make_config(
            "line",
            data={
                "categories": ["Jan", "Feb", "Mar"],
                "series": [{"name": "Temp", "values": [-10, -5, 3]}],
            },
        )
        result = render_chart(config)
        self.assertNotIn("Chart Error", result)
        self.assertIn("<", result)

    def test_waterfall_negative_values(self):
        """Waterfall charts are designed to handle negative deltas."""
        config = _make_config(
            "waterfall",
            data={
                "categories": ["Start", "Cut", "Gain", "Total"],
                "series": [{"name": "Flow", "values": [200, -80, 50, 170]}],
            },
        )
        result = render_chart(config)
        self.assertNotIn("Chart Error", result)
        self.assertIn("<", result)

    def test_area_negative_values(self):
        config = _make_config(
            "area",
            data={
                "categories": ["A", "B", "C"],
                "series": [{"name": "S", "values": [-20, 10, -5]}],
            },
        )
        result = render_chart(config)
        self.assertNotIn("Chart Error", result)
        self.assertIn("<", result)

    # -- very large values -------------------------------------------

    def test_bar_very_large_values(self):
        config = _make_config(
            "bar",
            data={
                "categories": ["Big", "Bigger", "Biggest"],
                "series": [{"name": "S", "values": [1_000_000, 5_000_000_000, 9_999_999_999]}],
            },
        )
        result = render_chart(config)
        self.assertNotIn("Chart Error", result)
        self.assertIn("<", result)

    def test_line_very_large_values(self):
        config = _make_config(
            "line",
            data={
                "categories": ["X", "Y", "Z"],
                "series": [{"name": "S", "values": [1e9, 2e9, 3e9]}],
            },
        )
        result = render_chart(config)
        self.assertNotIn("Chart Error", result)
        self.assertIn("<", result)

    def test_donut_very_large_values(self):
        config = _make_config(
            "donut",
            data={
                "categories": ["A", "B", "C"],
                "series": [{"name": "S", "values": [1_000_000, 2_000_000, 3_000_000]}],
            },
        )
        result = render_chart(config)
        self.assertNotIn("Chart Error", result)
        self.assertIn("<", result)

    def test_gauge_very_large_values(self):
        config = _make_config(
            "gauge",
            data={"series": [{"name": "s", "values": [999_999_999]}]},
            value=999_999_999,
            min=0,
            max=1_000_000_000,
        )
        result = render_chart(config)
        self.assertNotIn("Chart Error", result)
        self.assertIn("<", result)

    # -- mixed edge: zero values -------------------------------------

    def test_bar_all_zero_values(self):
        config = _make_config(
            "bar",
            data={
                "categories": ["A", "B", "C"],
                "series": [{"name": "S", "values": [0, 0, 0]}],
            },
        )
        result = render_chart(config)
        self.assertNotIn("Chart Error", result)
        self.assertIn("<", result)

    def test_gauge_zero_value(self):
        config = _make_config(
            "gauge",
            data={"series": [{"name": "s", "values": [0]}]},
            value=0,
            min=0,
            max=100,
        )
        result = render_chart(config)
        self.assertNotIn("Chart Error", result)
        self.assertIn("<", result)

    # -- kpi_card with empty kpis list returns empty string ----------

    def test_kpi_card_empty_kpis_list(self):
        """kpi_card with kpis=[] passes validation but renderer returns ''."""
        config = {"type": "kpi_card", "kpis": []}
        result = render_chart(config)
        # Validation passes (kpis key exists), renderer returns empty string
        self.assertNotIn("Chart Error", result)


# ===================================================================


if __name__ == "__main__":
    unittest.main()
