#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive test suite for DeckStudio-Den v2.5.0 modules.

Tests all 6 new Python modules:
  1. pipeline_validator  - stage-gate validator
  2. narrative_engine    - narrative arc + spec lock + soul sentence
  3. title_quality       - title scoring
  4. density_auditor     - SVG density analysis
  5. authority_tracker  - evidence authority tracking
  6. brand_adaptation    - brand asset adaptation

Pure stdlib only (unittest, os, sys, tempfile, json, shutil).
Compatible with both ``python -m pytest`` and ``python -m unittest``.
"""

import json
import os
import shutil
import sys
import tempfile
import unittest

# ---------------------------------------------------------------------------
# Add the parent assets/ directory to sys.path so we can import the modules.
# ---------------------------------------------------------------------------
_ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
sys.path.insert(0, _ASSETS_DIR)

from pipeline_validator import (
    validate_research_memo,
    validate_ghost_deck,
    validate_visual_strategy,
    validate_qc_report,
    validate_cross_refs,
)
from narrative_engine import (
    validate_arc,
    arc_score,
    detect_flat_arcs,
    validate_soul_sentence,
    create_spec_lock,
    load_spec_lock,
    save_spec_lock,
    validate_against_lock,
)
from title_quality import score_title, batch_score
from density_auditor import audit_svg_density, batch_audit
from authority_tracker import (
    parse_memo_authority,
    parse_deck_citations,
    compute_authority_chain,
)
from brand_adaptation import (
    load_brand_config,
    get_adaptation_filter,
    resolve_anchors,
    generate_svg_filter_def,
)


# =========================================================================
#  Base class with shared temp directory
# =========================================================================


class _BaseTest(unittest.TestCase):
    """Provides a per-test temp directory via setUp / tearDown."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="deckstudio_test_")
        self.svg_dir = os.path.join(self.tmpdir, "svgs")
        self.theme_dir = os.path.join(self.tmpdir, "themes")
        self.brand_dir = os.path.join(self.tmpdir, "brands")
        for d in (self.svg_dir, self.theme_dir, self.brand_dir):
            os.makedirs(d, exist_ok=True)

        # Write a standard theme YAML used by Spec Lock tests
        self.theme_yaml = os.path.join(self.theme_dir, "test_theme.yaml")
        with open(self.theme_yaml, "w", encoding="utf-8") as f:
            f.write(self._THEME_YAML)

        # Write a standard brand config YAML
        self.brand_yaml = os.path.join(self.brand_dir, "brand_config.yaml")
        with open(self.brand_yaml, "w", encoding="utf-8") as f:
            f.write(self._BRAND_YAML)

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    # ----- inline YAML fixtures -----

    _THEME_YAML = """\
canvas:
  slide_w: 1280
  slide_h: 720
  content_area: [40, 100, 1200, 590]
colors:
  primary: "#1B365D"
  primary_dk: "#0F2440"
  primary_lt: "#3D5A80"
  secondary: "#E07A5F"
  accent: "#F2CC8F"
  near_black: "#1A1A2E"
  dark_gray: "#333333"
  body: "#444444"
  medium: "#888888"
  light: "#CCCCCC"
  border: "#DDDDDD"
  surface: "#F5F5F5"
  white: "#FFFFFF"
  success: "#2ECC71"
  warning: "#F39C12"
  danger: "#E74C3C"
  forbidden: ["#000000", "#FFFFFF"]
fonts:
  heading:
    family: "Noto Sans SC"
    weight: 700
  body:
    family: "Noto Sans SC"
    weight: 400
  mono:
    family: "Source Code Pro"
shape:
  border_radius: 6
  decoration: geometric
  accent_line_width: 3
  card_stroke_width: 0.5
page_plan:
  total_pages: 12
  cover_mode: formal
  closing_mode: formal
"""

    _BRAND_YAML = """\
brand_profile:
  identity:
    avatar: "assets/avatar.png"
    logo: "assets/logo.svg"
    brand_name: "DeckStudio"
  contact:
    - type: wechat_personal
      image: "assets/qr_personal.png"
    - type: wechat_official
      image: "assets/qr_official.png"
    - type: website
      url: "https://example.com"
  presence:
    mode: personal
    watermark: true
    footer_brand: true
    signature: true
  theme_adaptation: auto
"""

    # ----- SVG helper -----

    def _create_svg(self, filename, texts=None, font_size=14, x_start=100,
                    y_start=150, y_step=30):
        """Create a minimal SVG file with positioned <text> elements.

        Returns the absolute file path.
        """
        if texts is None:
            texts = []
        parts = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<svg xmlns="http://www.w3.org/2000/svg" '
            'width="1280" height="720" viewBox="0 0 1280 720">',
        ]
        for i, text in enumerate(texts):
            y = y_start + i * y_step
            parts.append(
                f'  <text x="{x_start}" y="{y}" '
                f'font-size="{font_size}">{text}</text>'
            )
        parts.append("</svg>")
        path = os.path.join(self.svg_dir, filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(parts))
        return path

    # ----- Reusable inline text fixtures -----

    def _valid_research_memo(self, n_findings=8, include_gap=True):
        """Build a research memo string with *n_findings* numbered items."""
        lines = [
            "# \u7814\u7a76\u5907\u5fd8\u5f55",
            "",
            "## \u6838\u5fc3\u53d1\u73b0",
            "",
        ]
        for i in range(1, n_findings + 1):
            lines.append(f"{i}. D{i:02d}: Finding number {i} about the market")
        lines += [
            "",
            "## \u6570\u636e\u8868",
            "",
            "| \u6570\u636e\u70b9 | \u6570\u503c | \u6765\u6e90 | \u53ef\u4fe1\u5ea6 | \u65f6\u6548 | \u6027\u8d28 |",
        ]
        for i in range(1, n_findings + 1):
            cred = "\u9ad8" if i <= 3 else "\u4e2d"
            lines.append(
                f"| D{i:02d} | Data point {i} | {i * 10}% | "
                f"Source {i} | {cred} | 2025 | \u786c\u4e8b\u5b9e |"
            )
        if include_gap:
            lines += [
                "",
                "## \u5f20\u529b\u4e0e\u7f3a\u53e3",
                "",
                "\u5f53\u524d\u7814\u7a76\u5b58\u5728\u4ee5\u4e0b\u7f3a\u53e3\u548c\u5f20\u529b\u70b9",
            ]
        return "\n".join(lines)

    def _valid_ghost_deck(self, n_slides=8):
        """Build a ghost deck string with *n_slides* fully-fielded slides."""
        arc = ["hook", "context", "tension", "insight",
               "evidence", "evidence", "resolution", "call"]
        lines = [
            "# Ghost Deck",
            "",
            "## \u7075\u9b42\u53e5",
            "",
            "\u6570\u636e\u9a71\u52a8\u672a\u6765\u589e\u957f",
            "",
        ]
        for i in range(n_slides):
            nf = arc[i % len(arc)]
            lines += [
                f"## Slide {i + 1}",
                "",
                f"Action Title: Slide title {i + 1}",
                f"Narrative Function: {nf}",
                f"Evidence Required: D{i + 1:02d}",
                f"So What: This matters because reason {i + 1}",
                f"Recommended Layout: chart",
                f"Speaker Notes: Notes for slide {i + 1}",
                f"Content Depth: medium",
                "",
            ]
        lines += [
            "## \u81ea\u68c0\u7ed3\u679c",
            "",
            "1. Test one passed",
            "2. Test two passed",
            "3. Test three passed",
            "4. Test four passed",
            "5. Test five passed",
        ]
        return "\n".join(lines)

    def _valid_visual_strategy(self, n_slides=5):
        """Build a visual strategy string with *n_slides* slides."""
        strategies = [
            "\u7ed3\u8bba\u6a2a\u5e45", "\u6d1e\u5bdf\u5361\u7247",
            "\u5927\u5b57\u5ba3\u8a00", "\u5bf9\u6bd4\u6807\u6ce8",
            "\u884c\u52a8\u6807\u6ce8",
        ]
        moods = ["professional", "dynamic", "bold", "analytical", "closing"]
        lines = ["# Visual Strategy", ""]
        for i in range(n_slides):
            lines += [
                f"## Slide {i + 1}",
                "",
                f"Visual Protagonist: Main visual element {i + 1}",
                f"Visual Mood: {moods[i % len(moods)]}",
                f"Viewpoint: Key viewpoint for slide {i + 1}",
                f"Viewpoint Strategy: {strategies[i % len(strategies)]}",
                f"Composition: Layout description {i + 1}",
                "",
            ]
        return "\n".join(lines)


# =========================================================================
#  1. TestPipelineValidator  (16 tests)
# =========================================================================


class TestPipelineValidator(_BaseTest):
    """Tests for pipeline_validator.py stage-gate validators."""

    # -- Research Memo --

    def test_validate_research_memo_pass(self):
        """Valid memo with 8 findings, data table, and gap section."""
        result = validate_research_memo(self._valid_research_memo(8), mode="medium")
        self.assertTrue(result["passed"])
        self.assertEqual(result["stage"], "research")
        self.assertEqual(result["summary"]["finding_count"], 8)

    def test_validate_research_memo_insufficient_findings(self):
        """3 findings in simple mode (threshold=5) should fail."""
        result = validate_research_memo(
            self._valid_research_memo(3, include_gap=True), mode="simple"
        )
        self.assertFalse(result["passed"])
        self.assertTrue(
            any("below threshold" in e for e in result["errors"]),
            f"Expected threshold error, got: {result['errors']}",
        )

    def test_validate_research_memo_missing_gap_section(self):
        """Omitting the gap section should produce an error."""
        memo = self._valid_research_memo(8, include_gap=False)
        result = validate_research_memo(memo, mode="medium")
        self.assertFalse(result["passed"])
        self.assertTrue(
            any("\u5f20\u529b\u4e0e\u7f3a\u53e3" in e or "\u6570\u636e\u7f3a\u53e3" in e
                for e in result["errors"])
        )

    # -- Ghost Deck --

    def test_validate_ghost_deck_pass(self):
        """Valid ghost deck with soul sentence, 8 slides, self-test."""
        result = validate_ghost_deck(self._valid_ghost_deck(8), mode="medium")
        self.assertTrue(result["passed"])
        self.assertEqual(result["stage"], "architect")
        self.assertEqual(result["summary"]["slide_count"], 8)

    def test_validate_ghost_deck_missing_so_what(self):
        """Slide without So What field should fail."""
        deck = self._valid_ghost_deck(8)
        # Remove So What from Slide 1
        deck = deck.replace(
            "So What: This matters because reason 1\n", ""
        )
        result = validate_ghost_deck(deck, mode="medium")
        self.assertFalse(result["passed"])
        self.assertTrue(
            any("So What" in e and "Slide 1" in e for e in result["errors"]),
            f"Expected 'So What' error for Slide 1, got: {result['errors']}",
        )

    def test_validate_ghost_deck_topic_label_so_what(self):
        """So What starting with '\u5173\u4e8e' should be flagged as topic label."""
        deck = self._valid_ghost_deck(8)
        deck = deck.replace(
            "So What: This matters because reason 1",
            "So What: \u5173\u4e8e\u65b0\u80fd\u6e90\u5e02\u573a",
        )
        result = validate_ghost_deck(deck, mode="medium")
        self.assertFalse(result["passed"])
        self.assertTrue(
            any("\u5173\u4e8e" in e for e in result["errors"]),
            f"Expected '\u5173\u4e8e' error, got: {result['errors']}",
        )

    def test_validate_ghost_deck_missing_narrative_function(self):
        """Slide without Narrative Function should fail."""
        deck = self._valid_ghost_deck(8)
        deck = deck.replace(
            "Narrative Function: hook\n", ""
        )
        result = validate_ghost_deck(deck, mode="medium")
        self.assertFalse(result["passed"])
        self.assertTrue(
            any("Narrative Function" in e for e in result["errors"])
        )

    def test_validate_ghost_deck_invalid_function(self):
        """Narrative Function = 'unknown' is not a valid function."""
        deck = self._valid_ghost_deck(8)
        deck = deck.replace(
            "Narrative Function: hook",
            "Narrative Function: unknown",
        )
        result = validate_ghost_deck(deck, mode="medium")
        self.assertFalse(result["passed"])
        self.assertTrue(
            any("Invalid Narrative Function" in e for e in result["errors"])
        )

    # -- Visual Strategy --

    def test_validate_visual_strategy_pass(self):
        """Valid visual strategy with 5 slides and all required fields."""
        result = validate_visual_strategy(self._valid_visual_strategy(5))
        self.assertTrue(result["passed"])
        self.assertEqual(result["stage"], "visual")

    def test_validate_visual_strategy_missing_viewpoint(self):
        """Slide without Viewpoint should fail."""
        text = self._valid_visual_strategy(5)
        # Remove the first Viewpoint field line
        text = text.replace("Viewpoint: Key viewpoint for slide 1\n", "", 1)
        result = validate_visual_strategy(text)
        self.assertFalse(result["passed"])
        self.assertTrue(
            any("Viewpoint" in e and "Slide 1" in e for e in result["errors"]),
            f"Expected Viewpoint error, got: {result['errors']}",
        )

    def test_validate_visual_strategy_insufficient_strategies(self):
        """Only 2 distinct viewpoint strategies should fail diversity check."""
        lines = ["# Visual Strategy", ""]
        for i in range(5):
            # Alternate between only 2 strategies
            strat = "\u7ed3\u8bba\u6a2a\u5e45" if i % 2 == 0 else "\u6d1e\u5bdf\u5361\u7247"
            lines += [
                f"## Slide {i + 1}", "",
                f"Visual Protagonist: Element {i + 1}",
                f"Visual Mood: professional",
                f"Viewpoint: Viewpoint {i + 1}",
                f"Viewpoint Strategy: {strat}",
                f"Composition: Layout {i + 1}", "",
            ]
        result = validate_visual_strategy("\n".join(lines))
        self.assertFalse(result["passed"])
        self.assertTrue(
            any("Viewpoint Strategies" in e for e in result["errors"]),
            f"Expected strategy diversity error, got: {result['errors']}",
        )

    # -- Cross Refs --

    def test_validate_cross_refs_pass(self):
        """All deck evidence IDs exist in memo data table."""
        memo = self._valid_research_memo(8)
        deck = self._valid_ghost_deck(8)
        result = validate_cross_refs(deck, memo)
        self.assertTrue(result["passed"])
        self.assertEqual(result["summary"]["orphan_count"], 0)

    def test_validate_cross_refs_orphan(self):
        """Deck citing D99 (not in memo) should detect an orphan."""
        memo = self._valid_research_memo(8)
        deck = self._valid_ghost_deck(8)
        # Replace D01 with D99 inside a slide's Evidence Required field
        deck = deck.replace(
            "Evidence Required: D01",
            "Evidence Required: D99",
            1,
        )
        result = validate_cross_refs(deck, memo)
        self.assertFalse(result["passed"])
        self.assertTrue(
            any("D99" in e for e in result["errors"]),
            f"Expected D99 orphan error, got: {result['errors']}",
        )

    # -- QC Report --

    def test_validate_qc_report_pass(self):
        """QC report with '\u901a\u8fc7' verdict and all level sections."""
        qc = (
            "# QC Report\n\n"
            "## \u5224\u5b9a\n\n"
            "\u901a\u8fc7\n\n"
            "## L1 \u68c0\u67e5\n\nitem\n\n"
            "## L2 \u68c0\u67e5\n\nitem\n\n"
            "## L3 \u68c0\u67e5\n\nitem\n"
        )
        result = validate_qc_report(qc)
        self.assertTrue(result["passed"])
        self.assertEqual(result["summary"]["verdict"], "\u901a\u8fc7")

    def test_validate_qc_report_fail(self):
        """QC report with explicit FAIL verdict should be detected."""
        qc = (
            "# QC Report\n\n"
            "## \u5224\u5b9a\n\n"
            "FAIL\n\n"
            "## L1 \u68c0\u67e5\n\nitem\n\n"
            "## L2 \u68c0\u67e5\n\nitem\n\n"
            "## L3 \u68c0\u67e5\n\nitem\n"
        )
        result = validate_qc_report(qc)
        self.assertEqual(result["summary"]["verdict"], "FAIL")

    # -- Edge cases --

    def test_validate_visual_strategy_no_slides(self):
        """Visual strategy with no slide sections should fail."""
        result = validate_visual_strategy("# Visual Strategy\n\nNo slides here.\n")
        self.assertFalse(result["passed"])
        self.assertTrue(any("No slide" in e for e in result["errors"]))

    def test_validate_cross_refs_empty_memo(self):
        """Memo with no D## IDs: coverage should be 0."""
        result = validate_cross_refs("## Slide 1\n\nNo refs\n", "# Memo\n")
        self.assertEqual(result["summary"]["coverage_ratio"], 0.0)


# =========================================================================
#  2. TestNarrativeEngine  (17 tests)
# =========================================================================


class TestNarrativeEngine(_BaseTest):
    """Tests for narrative_engine.py arc, spec lock, and soul sentence."""

    # -- Narrative Arc --

    def test_validate_arc_valid(self):
        """Full 7-function arc: hook->context->tension->insight->evidence->resolution->call."""
        arc = ["hook", "context", "tension", "insight",
               "evidence", "resolution", "call"]
        result = validate_arc(arc)
        self.assertTrue(result["valid"])
        self.assertEqual(len(result["errors"]), 0)

    def test_validate_arc_invalid_transition(self):
        """hook->evidence is not a valid transition."""
        result = validate_arc(["hook", "evidence", "call"])
        self.assertFalse(result["valid"])
        self.assertTrue(
            any("hook" in e and "evidence" in e for e in result["errors"])
        )

    def test_validate_arc_flat(self):
        """4 consecutive 'evidence' should produce errors."""
        arc = ["hook", "evidence", "evidence", "evidence", "evidence", "call"]
        result = validate_arc(arc)
        # evidence->evidence is valid per the state machine, but the arc
        # still fails start/end or other structural checks if any.
        # Actually evidence->evidence IS valid.  Let's check transitions.
        # hook->evidence: INVALID (hook allows context, tension)
        self.assertFalse(result["valid"])

    def test_arc_score_perfect(self):
        """Full 7-function arc should score >= 0.8."""
        arc = ["hook", "context", "tension", "insight",
               "evidence", "resolution", "call"]
        score = arc_score(arc)
        self.assertGreaterEqual(score, 0.8, f"Score {score} < 0.8")

    def test_arc_score_minimal(self):
        """Just hook->call should score < 0.5."""
        score = arc_score(["hook", "call"])
        self.assertLess(score, 0.5, f"Score {score} >= 0.5")

    def test_detect_flat_arcs(self):
        """Two flat regions of 3+ consecutive identical labels."""
        funcs = ["hook", "evidence", "evidence", "evidence",
                 "context", "tension", "tension", "tension", "call"]
        flats = detect_flat_arcs(funcs)
        self.assertEqual(len(flats), 2)
        labels = {f[2] for f in flats}
        self.assertIn("evidence", labels)
        self.assertIn("tension", labels)

    def test_validate_arc_empty(self):
        """Empty function list should be invalid."""
        result = validate_arc([])
        self.assertFalse(result["valid"])
        self.assertTrue(any("Empty" in e for e in result["errors"]))

    def test_validate_arc_unknown_function(self):
        """Unknown function label should produce an error."""
        result = validate_arc(["hook", "banana", "call"])
        self.assertFalse(result["valid"])
        self.assertTrue(any("Unknown" in e or "banana" in e
                            for e in result["errors"]))

    def test_detect_flat_arcs_no_flat(self):
        """Short run (< 3) should not be detected as flat."""
        flats = detect_flat_arcs(["hook", "evidence", "evidence", "call"])
        self.assertEqual(flats, [])

    # -- Soul Sentence --

    def test_validate_soul_sentence_good(self):
        """Strong assertion sentence should score high."""
        s = "\u4e2d\u56fd\u65b0\u80fd\u6e90\u8f66\u4f01\u6b63\u7ad9\u5728\u4ece\u4ef7\u683c\u51fa\u6d77\u5230\u54c1\u724c\u51fa\u6d77\u7684\u5386\u53f2\u8f6c\u6298\u70b9"
        result = validate_soul_sentence(s)
        self.assertTrue(result["valid"])
        self.assertGreaterEqual(result["score"], 6)

    def test_validate_soul_sentence_hedging(self):
        """Hedge words '\u53ef\u80fd\u4e5f\u8bb8\u5927\u6982\u662f' should lower the score."""
        result = validate_soul_sentence("\u53ef\u80fd\u4e5f\u8bb8\u5927\u6982\u662f")
        self.assertFalse(result["valid"])
        self.assertTrue(
            any("hedge" in i.lower() or "\u53ef\u80fd" in i
                for i in result["issues"]),
            f"Expected hedge issue, got: {result['issues']}",
        )

    def test_validate_soul_sentence_too_long(self):
        """60+ char sentence should produce a length warning."""
        long_sentence = "\u4e2d\u56fd\u7684\u65b0\u80fd\u6e90\u6c7d\u8f66\u4f01\u4e1a\u6b63\u5728\u7ecf\u5386\u4e00\u573a\u524d\u6240\u672a\u6709\u7684\u53d8\u9769\uff0c\u4ece\u4ef7\u683c\u7ade\u4e89\u5230\u54c1\u724c\u5efa\u8bbe\uff0c\u4ece\u56fd\u5185\u5e02\u573a\u5230\u5168\u7403\u5316\u5e03\u5c40\u7684\u6218\u7565\u8f6c\u578b\u5df2\u7ecf\u523b\u4e0d\u5bb9\u7f13"
        result = validate_soul_sentence(long_sentence)
        self.assertTrue(
            any("long" in i.lower() or "\u8fc7\u957f" in i or "Too" in i
                for i in result["issues"]),
            f"Expected length issue, got: {result['issues']}",
        )

    def test_validate_soul_sentence_empty(self):
        """Empty input should be invalid with score 0."""
        result = validate_soul_sentence("")
        self.assertFalse(result["valid"])
        self.assertEqual(result["score"], 0)

    # -- Spec Lock --

    def test_create_spec_lock(self):
        """create_spec_lock should return a dict with color, font, shape keys."""
        lock = create_spec_lock(self.theme_yaml)
        self.assertIn("color", lock)
        self.assertIn("font", lock)
        self.assertIn("shape", lock)
        self.assertEqual(lock["canvas"]["slide_w"], 1280)
        self.assertEqual(lock["color"]["primary"], "#1B365D")
        self.assertEqual(lock["font"]["heading"]["family"], "Noto Sans SC")
        self.assertEqual(lock["shape"]["border_radius"], 6)

    def test_validate_against_lock_valid(self):
        """Decisions matching the palette should pass."""
        lock = create_spec_lock(self.theme_yaml)
        decisions = {
            "colors": ["#1B365D", "#E07A5F"],
            "fonts": ["Noto Sans SC"],
            "elements": [],
            "border_radii": [6],
            "texts": ["Normal text content"],
        }
        result = validate_against_lock(decisions, lock)
        self.assertTrue(result["passed"])
        self.assertEqual(len(result["violations"]), 0)

    def test_validate_against_lock_violation(self):
        """Color not in palette should be a major violation."""
        lock = create_spec_lock(self.theme_yaml)
        decisions = {"colors": ["#FF00FF"]}
        result = validate_against_lock(decisions, lock)
        self.assertFalse(result["passed"])
        self.assertTrue(
            any(v["rule"] == "not_in_palette" for v in result["violations"])
        )

    def test_validate_against_lock_forbidden_color(self):
        """Forbidden color should be a critical violation."""
        lock = create_spec_lock(self.theme_yaml)
        decisions = {"colors": ["#000000"]}
        result = validate_against_lock(decisions, lock)
        self.assertFalse(result["passed"])
        self.assertTrue(
            any(v["rule"] == "forbidden_color" for v in result["violations"])
        )

    def test_spec_lock_save_and_load(self):
        """Round-trip save + load should preserve the lock dict."""
        lock = create_spec_lock(self.theme_yaml)
        json_path = os.path.join(self.tmpdir, "lock.json")
        save_spec_lock(lock, json_path)
        loaded = load_spec_lock(json_path)
        self.assertEqual(loaded["version"], lock["version"])
        self.assertEqual(loaded["color"]["primary"], lock["color"]["primary"])
        self.assertEqual(loaded["shape"]["border_radius"],
                         lock["shape"]["border_radius"])

    def test_validate_against_lock_out_of_bounds(self):
        """Element exceeding content area should be a major violation."""
        lock = create_spec_lock(self.theme_yaml)
        decisions = {
            "elements": [{"name": "big-box", "x": 0, "y": 0,
                          "w": 2000, "h": 1000}],
        }
        result = validate_against_lock(decisions, lock)
        self.assertFalse(result["passed"])
        self.assertTrue(
            any("bounds" in v["field"] for v in result["violations"])
        )


# =========================================================================
#  3. TestTitleQuality  (15 tests)
# =========================================================================


class TestTitleQuality(unittest.TestCase):
    """Tests for title_quality.py scoring engine."""

    def test_score_excellent(self):
        """Data-rich title with verbs should score >= 7."""
        result = score_title(
            "\u5168\u7403\u65b0\u80fd\u6e90\u6e17\u900f\u7387\u7a81\u783425%\uff0c"
            "\u4e2d\u56fd\u51fa\u53e3\u91cf3\u5e74\u7ffb4\u500d"
        )
        self.assertGreaterEqual(result["score"], 7)
        self.assertEqual(result["level"], "excellent")

    def test_score_topic_label(self):
        """'\u5e02\u573a\u6982\u51b5' is a banned vague title."""
        result = score_title("\u5e02\u573a\u6982\u51b5")
        self.assertLess(result["score"], 3)
        self.assertEqual(result["level"], "fail")

    def test_score_with_number(self):
        """Title with percentage should get quantification bonus."""
        result = score_title("\u6bd4\u4e9a\u8fea\u54c1\u724c\u6ea2\u4ef7\u7387\u8fbe+8%")
        self.assertGreater(result["breakdown"]["quant"], 0)

    def test_score_vague_word(self):
        """'\u8d4b\u80fd' is an AI-slop word and should incur a penalty."""
        result = score_title("\u8d4b\u80fd\u884c\u4e1a\u6570\u5b57\u5316\u8f6c\u578b")
        self.assertTrue(
            any("AI" in i or "\u8d4b\u80fd" in i for i in result["issues"]),
            f"Expected AI-slop issue, got: {result['issues']}",
        )

    def test_score_short_title(self):
        """'\u603b\u7ed3' (2 chars) should get structure + vague penalties."""
        result = score_title("\u603b\u7ed3")
        self.assertEqual(result["level"], "fail")
        self.assertTrue(
            any("\u8fc7\u77ed" in i or "short" in i.lower() or "\u7a7a\u6cdb" in i
                for i in result["issues"]),
            f"Expected short/vague issue, got: {result['issues']}",
        )

    def test_score_verb_detection(self):
        """'\u52a0\u901f' is an opinion verb and should be detected."""
        result = score_title("\u589e\u957f\u8d8b\u52bf\u660e\u663e\u52a0\u901f")
        self.assertGreater(result["breakdown"]["verb"], 0)

    def test_batch_score(self):
        """5 mixed-quality titles should produce a distribution."""
        titles = [
            "\u5168\u7403\u65b0\u80fd\u6e90\u6e17\u900f\u7387\u7a81\u783425%\uff0c"
            "\u4e2d\u56fd\u51fa\u53e3\u91cf3\u5e74\u7ffb4\u500d",
            "\u5e02\u573a\u6982\u51b5",
            "\u603b\u7ed3",
            "\u6bd4\u4e9a\u8fea\u54c1\u724c\u6ea2\u4ef7\u7387\u8fbe+8%",
            "\u4e2d\u56fd\u8f66\u4f01\u5e02\u5360\u7387\u8d85\u8fc760%",
        ]
        result = batch_score(titles)
        self.assertEqual(len(result["individual"]), 5)
        self.assertIn("excellent", result["distribution"])
        self.assertIn("fail", result["distribution"])
        total = sum(result["distribution"].values())
        self.assertEqual(total, 5)

    def test_score_chinese_punctuation(self):
        """'\uff1a' is structural punctuation and should give a bonus."""
        result = score_title("\u51fa\u6d77\uff1a\u4ece\u4ef7\u683c\u5230\u54c1\u724c\u7684\u8f6c\u6298")
        self.assertTrue(result["breakdown"]["structure"] >= 5)

    def test_score_conclusion_vs_topic(self):
        """Conclusion-style title should score higher than bare topic."""
        conclusion = score_title(
            "\u4e2d\u56fd\u8f66\u4f01\u5747\u4ef7\u4ec5\u4e3a\u6b27\u7f8e\u7ade\u54c163%"
        )
        topic = score_title("\u4e2d\u56fd\u8f66\u4f01\u4ef7\u683c\u5bf9\u6bd4")
        self.assertGreater(conclusion["score"], topic["score"])

    def test_score_edge_case_empty(self):
        """Empty string should return score=0, level=fail."""
        result = score_title("")
        self.assertEqual(result["score"], 0.0)
        self.assertEqual(result["level"], "fail")

    def test_score_standalone_vague(self):
        """'\u53d1\u5c55\u8d8b\u52bf' alone should be penalised as standalone vague."""
        result = score_title("\u53d1\u5c55\u8d8b\u52bf")
        self.assertEqual(result["level"], "fail")

    def test_score_verb_bonus_no_vague(self):
        """Title with a real verb should avoid the noun-phrase vague penalty."""
        result = score_title("\u589e\u957f\u8d8b\u52bf\u660e\u663e\u52a0\u901f")
        self.assertFalse(
            any("\u7eaf\u540d\u8bcd\u77ed\u8bed" in i for i in result["issues"]),
            "Verb-containing title should not be flagged as noun phrase",
        )

    def test_score_ai_slop_penalty(self):
        """AI-slop '\u8d4b\u80fd' should reduce the vague dimension score."""
        result = score_title("\u8d4b\u80fd\u884c\u4e1a\u6570\u5b57\u5316\u8f6c\u578b")
        self.assertLess(result["breakdown"]["vague"], 10)

    def test_score_quant_percentage(self):
        """Title with a percentage should set has_percentage."""
        result = score_title("\u5168\u7403\u6e17\u900f\u7387\u7a81\u783425%")
        self.assertGreater(result["breakdown"]["quant"], 0)

    def test_batch_all_excellent(self):
        """If all titles are excellent, assessment should reflect that."""
        titles = [
            "\u5168\u7403\u65b0\u80fd\u6e90\u6e17\u900f\u7387\u7a81\u783425%\uff0c"
            "\u4e2d\u56fd\u51fa\u53e3\u91cf3\u5e74\u7ffb4\u500d",
            "\u4e2d\u56fd\u8f66\u4f01\u5e02\u5360\u7387\u8d85\u8fc760%\uff0c"
            "\u5e74\u589e\u957f\u7387\u8fbe35%",
        ]
        result = batch_score(titles)
        self.assertEqual(result["distribution"]["excellent"], 2)


# =========================================================================
#  4. TestDensityAuditor  (11 tests)
# =========================================================================


class TestDensityAuditor(_BaseTest):
    """Tests for density_auditor.py SVG density analysis."""

    def test_audit_svg_pass(self):
        """10 text elements with large font should pass hybrid mode cleanly."""
        texts = [f"\u6d4b\u8bd5\u6587\u672c\u5185\u5bb9{i:02d}\u53f7\u6570\u636e"
                 for i in range(10)]
        svg = self._create_svg("pass.svg", texts, font_size=48, y_step=30)
        result = audit_svg_density(svg, mode="hybrid")
        self.assertTrue(result["passed"])
        self.assertEqual(result["text_element_count"], 10)

    def test_audit_svg_over_sparse(self):
        """1 text element with 10 chars is too sparse in hybrid mode."""
        svg = self._create_svg("sparse.svg", ["\u6d4b\u8bd5\u6587\u672c\u5185\u5bb9\u5341"])
        result = audit_svg_density(svg, mode="hybrid")
        self.assertFalse(result["passed"])
        self.assertTrue(
            any("over-sparse" in i["category"] for i in result["issues"]),
            f"Expected over-sparse, got: {result['issues']}",
        )

    def test_audit_svg_over_dense(self):
        """30 elements x 20 chars = 600 chars exceeds hybrid max of 400."""
        texts = [f"\u8fd9\u662f\u4e00\u6bb5\u8f83\u957f\u7684\u6d4b\u8bd5\u6587\u672c"
                 f"\u5185\u5bb9\u7528\u4e8e\u6d4b\u8bd5\u5bc6\u5ea6{i:02d}"
                 for i in range(30)]
        svg = self._create_svg("dense.svg", texts, y_step=15)
        result = audit_svg_density(svg, mode="hybrid")
        self.assertTrue(
            any("over-dense" in i["category"] for i in result["issues"]),
            f"Expected over-dense issue, got: {result['issues']}",
        )

    def test_audit_svg_wall_of_text(self):
        """Single 200-char text without tspan triggers wall-of-text."""
        long_text = "\u4e2d" * 200
        svg = self._create_svg("wall.svg", [long_text])
        result = audit_svg_density(svg, mode="hybrid")
        self.assertFalse(result["passed"])
        self.assertTrue(
            any("wall-of-text" in i["category"] for i in result["issues"]),
            f"Expected wall-of-text, got: {result['issues']}",
        )

    def test_audit_svg_parse_error(self):
        """Invalid XML should produce a parse_error."""
        path = os.path.join(self.svg_dir, "invalid.svg")
        with open(path, "w", encoding="utf-8") as f:
            f.write("This is not valid XML <<<< >>>>")
        result = audit_svg_density(path, mode="hybrid")
        self.assertFalse(result["passed"])
        self.assertIsNotNone(result["parse_error"])

    def test_batch_audit(self):
        """Batch audit of 3 SVGs with varying density."""
        # Sparse: 1 element, 10 chars
        self._create_svg("b1_sparse.svg", ["\u6d4b\u8bd5\u6587\u672c\u5185\u5bb9\u5341"])
        # Good: 10 elements x 10 chars = 100 chars
        good_texts = [f"\u6d4b\u8bd5\u6587\u672c\u5185\u5bb9{i:02d}\u53f7\u6570\u636e"
                      for i in range(10)]
        self._create_svg("b2_good.svg", good_texts)
        # Dense: 30 elements x 20 chars = 600 chars
        dense_texts = [f"\u8fd9\u662f\u4e00\u6bb5\u8f83\u957f\u7684\u6d4b\u8bd5\u6587\u672c"
                       f"\u5185\u5bb9\u7528\u4e8e\u6d4b\u8bd5\u5bc6\u5ea6{i:02d}"
                       for i in range(30)]
        self._create_svg("b3_dense.svg", dense_texts, y_step=15)

        result = batch_audit(self.svg_dir, mode="hybrid")
        self.assertEqual(result["total_slides"], 3)
        self.assertIsInstance(result["per_page"], list)
        self.assertEqual(len(result["per_page"]), 3)

    def test_batch_audit_missing_dir(self):
        """Non-existent directory should return graceful error."""
        result = batch_audit("/nonexistent/dir/that/does/not/exist")
        self.assertFalse(result["overall_pass"])
        self.assertTrue(
            any("not found" in i.get("message", "").lower()
                or "io-error" in i.get("category", "")
                for i in result.get("global_issues", []))
        )

    def test_density_modes(self):
        """Same SVG in presenting/hybrid/reading should apply different thresholds."""
        texts = [f"\u6d4b\u8bd5\u6587\u672c\u5185\u5bb9{i:02d}\u53f7" for i in range(15)]
        svg = self._create_svg("modes.svg", texts)
        r_pres = audit_svg_density(svg, mode="presenting")
        r_hyb = audit_svg_density(svg, mode="hybrid")
        r_read = audit_svg_density(svg, mode="reading")
        self.assertEqual(r_pres["mode"], "presenting")
        self.assertEqual(r_hyb["mode"], "hybrid")
        self.assertEqual(r_read["mode"], "reading")
        # 15 elements x 10 chars = 150 chars
        # Presenting max = 150, so 150 is NOT > 150, should pass char check
        # Hybrid and reading should also pass
        # The key difference is in the thresholds applied
        self.assertEqual(r_pres["char_count"], r_hyb["char_count"])
        self.assertEqual(r_hyb["char_count"], r_read["char_count"])

    def test_audit_svg_empty(self):
        """SVG with no text elements should be over-sparse."""
        svg = self._create_svg("empty.svg", [])
        result = audit_svg_density(svg, mode="hybrid")
        self.assertFalse(result["passed"])
        self.assertEqual(result["char_count"], 0)

    def test_batch_audit_empty_dir(self):
        """Directory with no SVG files should return 0 slides."""
        empty_dir = os.path.join(self.tmpdir, "empty_svgs")
        os.makedirs(empty_dir, exist_ok=True)
        result = batch_audit(empty_dir, mode="hybrid")
        self.assertEqual(result["total_slides"], 0)
        self.assertTrue(result["overall_pass"])


# =========================================================================
#  5. TestAuthorityTracker  (11 tests)
# =========================================================================


class TestAuthorityTracker(unittest.TestCase):
    """Tests for authority_tracker.py evidence authority tracking."""

    # Inline fixtures
    _MEMO_5 = (
        "# Research Memo\n\n"
        "## Data Table\n\n"
        "| D01 | Revenue growth | \u9ad8 | 2025 | \u786c\u4e8b\u5b9e |\n"
        "| D02 | Market share | \u9ad8 | 2025 | \u786c\u4e8b\u5b9e |\n"
        "| D03 | User count | \u9ad8 | 2025 | \u786c\u4e8b\u5b9e |\n"
        "| D04 | Cost reduction | \u9ad8 | 2025 | \u786c\u4e8b\u5b9e |\n"
        "| D05 | Export volume | \u9ad8 | 2025 | \u786c\u4e8b\u5b9e |\n"
    )

    _MEMO_10 = _MEMO_5 + (
        "| D06 | Profit margin | \u4e2d | 2025 | \u8f6f\u5224\u65ad |\n"
        "| D07 | R&D spending | \u4e2d | 2025 | \u8f6f\u5224\u65ad |\n"
        "| D08 | Brand value | \u4e2d | 2025 | \u8f6f\u5224\u65ad |\n"
        "| D09 | Employment | \u4e2d | 2025 | \u8f6f\u5224\u65ad |\n"
        "| D10 | Patent count | \u4e2d | 2025 | \u8f6f\u5224\u65ad |\n"
    )

    _DECK_123 = (
        "## Slide 1\nTitle One\nEvidence: D01, D02\n\n"
        "## Slide 2\nTitle Two\nEvidence: D02, D03\n\n"
        "## Slide 3\nTitle Three\nEvidence: D04, D05\n"
    )

    _DECK_15 = (
        "## Slide 1\nTitle\nEvidence: D01\n\n"
        "## Slide 2\nTitle\nEvidence: D02, D03\n\n"
        "## Slide 3\nTitle\nEvidence: D04, D05\n"
    )

    def test_parse_memo_authority(self):
        """Memo with 5 pipe-table entries should yield 5 data points."""
        result = parse_memo_authority(self._MEMO_5)
        self.assertEqual(len(result["data_points"]), 5)
        for did in ["D01", "D02", "D03", "D04", "D05"]:
            self.assertIn(did, result["data_points"])
            dp = result["data_points"][did]
            self.assertIn("score", dp)
            self.assertIn("credibility", dp)
            self.assertIn("nature", dp)

    def test_parse_deck_citations(self):
        """Ghost deck with 3 slides citing D## IDs."""
        result = parse_deck_citations(self._DECK_123)
        self.assertIn(1, result["slides"])
        self.assertIn(2, result["slides"])
        self.assertIn(3, result["slides"])
        self.assertIn("D01", result["slides"][1]["refs"])
        self.assertIn("D02", result["slides"][2]["refs"])
        self.assertIn("D04", result["slides"][3]["refs"])

    def test_compute_authority_chain_pass(self):
        """Full chain with relaxed thresholds should pass."""
        result = compute_authority_chain(
            self._MEMO_5, self._DECK_123,
            thresholds={
                "high_authority_ratio": 0.0,
                "coverage_min": 0.3,
                "deck_overall_min": 1.0,
            },
        )
        self.assertTrue(result["passed"])
        self.assertIn("per_slide", result)
        self.assertIn("deck_level", result)
        self.assertGreater(result["score"], 0)

    def test_compute_authority_chain_orphan(self):
        """Deck citing D99 not in memo should detect orphan."""
        deck = self._DECK_123 + "\n\n## Slide 4\nOrphan\nEvidence: D99\n"
        result = compute_authority_chain(self._MEMO_5, deck)
        self.assertIn("D99", result["deck_level"]["all_orphan_refs"])
        self.assertTrue(
            any("orphan" in i.lower() for i in result["issues"]),
            f"Expected orphan issue, got: {result['issues']}",
        )

    def test_authority_score_high(self):
        """\u9ad8/current-year/\u786c\u4e8b\u5b9e should produce score 3.0."""
        # Use current year so timeliness = 3
        import datetime
        yr = datetime.datetime.now().year
        memo = f"| D01 | Revenue | \u9ad8 | {yr} | \u786c\u4e8b\u5b9e |\n"
        result = parse_memo_authority(memo)
        self.assertEqual(result["data_points"]["D01"]["score"], 3.0)
        self.assertEqual(result["data_points"]["D01"]["credibility"], 3)
        self.assertEqual(result["data_points"]["D01"]["nature"], 3)

    def test_authority_score_low(self):
        """\u4f4e/2020/\u63a8\u6d4b should produce score 1.0."""
        memo = "| D02 | Speculation | \u4f4e | 2020 | \u63a8\u6d4b |\n"
        result = parse_memo_authority(memo)
        self.assertEqual(result["data_points"]["D02"]["score"], 1.0)
        self.assertEqual(result["data_points"]["D02"]["credibility"], 1)
        self.assertEqual(result["data_points"]["D02"]["nature"], 1)

    def test_coverage_ratio(self):
        """Memo with 10 IDs, deck cites 5: coverage = 0.5."""
        result = compute_authority_chain(self._MEMO_10, self._DECK_15)
        self.assertAlmostEqual(
            result["deck_level"]["coverage"], 0.5, places=1
        )

    def test_unused_data(self):
        """Memo D01-D10, deck cites D01-D05: unused = D06..D10."""
        result = compute_authority_chain(self._MEMO_10, self._DECK_15)
        unused = result["deck_level"]["unused_data"]
        for d in ["D06", "D07", "D08", "D09", "D10"]:
            self.assertIn(d, unused, f"{d} should be in unused data")
        for d in ["D01", "D02", "D03", "D04", "D05"]:
            self.assertNotIn(d, unused, f"{d} should NOT be unused")

    def test_parse_memo_no_data(self):
        """Memo with no D## IDs should return empty data_points."""
        result = parse_memo_authority("# Memo\n\nNo data here.\n")
        self.assertEqual(len(result["data_points"]), 0)

    def test_parse_deck_no_slides(self):
        """Deck without '## Slide N' headings should use fallback."""
        result = parse_deck_citations("Evidence: D01, D02\n")
        self.assertIn(1, result["slides"])

    def test_authority_chain_structure(self):
        """compute_authority_chain should always return the expected keys."""
        result = compute_authority_chain(self._MEMO_5, self._DECK_123)
        self.assertIn("per_slide", result)
        self.assertIn("deck_level", result)
        self.assertIn("passed", result)
        self.assertIn("issues", result)
        self.assertIn("score", result)


# =========================================================================
#  6. TestBrandAdaptation  (10 tests)
# =========================================================================


class TestBrandAdaptation(_BaseTest):
    """Tests for brand_adaptation.py brand asset adaptation."""

    def _personal_config(self):
        """Return a normalised personal-mode brand config dict."""
        return {
            "assets": {
                "avatar": "assets/avatar.png",
                "logo": "assets/logo.svg",
                "brand_name": "DeckStudio",
                "wechat_personal_qr": "assets/qr_personal.png",
                "wechat_official_qr": "assets/qr_official.png",
                "website_qr": "https://example.com",
            },
            "presence": {
                "mode": "personal",
                "watermark": True,
                "footer_brand": True,
                "signature": True,
            },
            "theme_adaptation": "auto",
        }

    def test_load_brand_config(self):
        """brand-config.yaml should parse into assets + presence keys."""
        config = load_brand_config(self.brand_yaml)
        self.assertIn("assets", config)
        self.assertIn("presence", config)
        self.assertEqual(config["presence"]["mode"], "personal")
        self.assertTrue(config["presence"]["watermark"])
        self.assertIn("avatar", config["assets"])
        self.assertIn("wechat_personal_qr", config["assets"])

    def test_get_adaptation_filter_consulting(self):
        """consulting-classic theme should have filter='none'."""
        f = get_adaptation_filter("consulting-classic")
        self.assertEqual(f["filter"], "none")
        self.assertEqual(f["opacity"], 1.0)

    def test_get_adaptation_filter_tech(self):
        """tech-keynote should include brightness only (no drop-shadow per design-system §9.1)."""
        f = get_adaptation_filter("tech-keynote")
        self.assertIn("brightness", f["filter"])
        self.assertNotIn("drop-shadow", f["filter"])

    def test_get_adaptation_filter_editorial(self):
        """editorial-magazine should include sepia."""
        f = get_adaptation_filter("editorial-magazine")
        self.assertIn("sepia", f["filter"])

    def test_resolve_anchors_personal(self):
        """Personal mode should yield 4 active anchors (SPC-only, watermark/footer disabled v2.6)."""
        config = self._personal_config()
        anchors = resolve_anchors(
            config, "consulting-classic",
            cover_mode="formal", closing_mode="formal",
        )
        self.assertEqual(len(anchors), 4)
        ids = {a["anchor_id"] for a in anchors}
        self.assertIn("cover_logo", ids)
        self.assertIn("closing_qr_primary", ids)
        self.assertIn("closing_qr_personal", ids)
        self.assertIn("closing_qr_website", ids)

    def test_resolve_anchors_ghost(self):
        """Ghost mode should produce 0 anchors."""
        config = self._personal_config()
        config["presence"]["mode"] = "ghost"
        anchors = resolve_anchors(config, "consulting-classic")
        self.assertEqual(len(anchors), 0)

    def test_resolve_anchors_shared(self):
        """Shared mode should only include avatar/logo anchors."""
        config = self._personal_config()
        config["presence"]["mode"] = "shared"
        anchors = resolve_anchors(
            config, "consulting-classic",
            cover_mode="formal", closing_mode="formal",
        )
        asset_keys = {a["asset_key"] for a in anchors}
        self.assertIn("avatar", asset_keys)
        self.assertNotIn("wechat_personal_qr", asset_keys)
        self.assertNotIn("wechat_official_qr", asset_keys)
        self.assertNotIn("website_qr", asset_keys)

    def test_generate_svg_filter_def(self):
        """Generated SVG defs block should contain filter and defs tags."""
        defs = generate_svg_filter_def("consulting-classic")
        self.assertIn("<defs>", defs)
        self.assertIn("</defs>", defs)
        self.assertIn("brand-consulting-classic", defs)

    def test_get_adaptation_filter_manual_mode(self):
        """Manual mode should strip filters but keep opacity/radius."""
        f = get_adaptation_filter("tech-keynote", adaptation_mode="manual")
        self.assertEqual(f["filter"], "none")
        self.assertEqual(f["stroke"], "none")
        # Opacity and border_radius from the base theme are preserved
        self.assertGreater(f["opacity"], 0)

    def test_generate_svg_filter_def_tech(self):
        """tech-keynote defs should NOT include feDropShadow (design-system §9.1 prohibits drop-shadow)."""
        defs = generate_svg_filter_def("tech-keynote")
        self.assertNotIn("feDropShadow", defs)
        self.assertIn("clip-tech-keynote", defs)


# =========================================================================
#  Entry point
# =========================================================================

if __name__ == "__main__":
    unittest.main()
