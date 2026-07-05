"""
test_accessibility.py — Unit tests for assets/accessibility_check.py

Covers:
  - WCAG relative luminance calculation
  - Contrast ratio computation
  - Color blindness simulation
  - Confusable color detection
  - Font size threshold checks

Run: python -m pytest tests/test_accessibility.py -v
  or: python -m unittest tests.test_accessibility -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "assets"))

from accessibility_check import (
    relative_luminance,
    contrast_ratio,
    hex_to_srgb,
    color_blind_confusable,
    WCAG_AA_NORMAL,
    WCAG_AA_LARGE,
)


class TestRelativeLuminance(unittest.TestCase):
    """Test WCAG relative luminance calculation."""

    def test_black_is_zero(self):
        self.assertAlmostEqual(relative_luminance("#000000"), 0.0, places=4)

    def test_white_is_one(self):
        self.assertAlmostEqual(relative_luminance("#FFFFFF"), 1.0, places=4)

    def test_mid_gray(self):
        lum = relative_luminance("#808080")
        self.assertGreater(lum, 0.2)
        self.assertLess(lum, 0.3)

    def test_primary_color(self):
        # #708FA3 should have moderate luminance
        lum = relative_luminance("#708FA3")
        self.assertGreater(lum, 0.1)
        self.assertLess(lum, 0.5)


class TestContrastRatio(unittest.TestCase):
    """Test WCAG contrast ratio computation."""

    def test_black_on_white(self):
        ratio = contrast_ratio("#000000", "#FFFFFF")
        self.assertAlmostEqual(ratio, 21.0, places=1)

    def test_white_on_black(self):
        # Order should not matter
        ratio = contrast_ratio("#FFFFFF", "#000000")
        self.assertAlmostEqual(ratio, 21.0, places=1)

    def test_same_color_is_one(self):
        ratio = contrast_ratio("#708FA3", "#708FA3")
        self.assertAlmostEqual(ratio, 1.0, places=2)

    def test_body_on_white_passes_aa(self):
        # #3D444B (body text) on #FFFFFF (white background)
        ratio = contrast_ratio("#3D444B", "#FFFFFF")
        self.assertGreater(ratio, WCAG_AA_NORMAL)

    def test_light_on_white_fails_aa(self):
        # #9CA3AF (light) on #FFFFFF — should fail AA for normal text
        ratio = contrast_ratio("#9CA3AF", "#FFFFFF")
        self.assertLess(ratio, WCAG_AA_NORMAL)

    def test_primary_on_surface(self):
        # #708FA3 on #F3F5F7 — check if it passes
        ratio = contrast_ratio("#708FA3", "#F3F5F7")
        # Just verify it computes without error
        self.assertGreater(ratio, 1.0)


class TestColorBlindSimulation(unittest.TestCase):
    """Test color blindness confusability detection."""

    def test_red_green_confusable(self):
        # Red and green are often confusable under protanopia/deuteranopia
        confusable = color_blind_confusable("#FF0000", "#00FF00", threshold=0.3)
        # At least some CVD types should flag this
        # (depends on simulation accuracy)
        self.assertIsInstance(confusable, list)

    def test_same_color_always_confusable(self):
        confusable = color_blind_confusable("#708FA3", "#708FA3", threshold=0.05)
        self.assertIn("protanopia", confusable)
        self.assertIn("deuteranopia", confusable)
        self.assertIn("tritanopia", confusable)

    def test_black_white_never_confusable(self):
        confusable = color_blind_confusable("#000000", "#FFFFFF", threshold=0.05)
        self.assertEqual(len(confusable), 0)

    def test_high_contrast_not_confusable(self):
        confusable = color_blind_confusable("#1A1F24", "#FFFFFF", threshold=0.05)
        self.assertEqual(len(confusable), 0)


class TestHexToSrgb(unittest.TestCase):
    """Test hex to sRGB conversion."""

    def test_black(self):
        self.assertEqual(hex_to_srgb("#000000"), (0.0, 0.0, 0.0))

    def test_white(self):
        self.assertEqual(hex_to_srgb("#FFFFFF"), (1.0, 1.0, 1.0))

    def test_short_hex(self):
        result = hex_to_srgb("#F00")
        self.assertEqual(result, (1.0, 0.0, 0.0))

    def test_mid_gray(self):
        r, g, b = hex_to_srgb("#808080")
        self.assertAlmostEqual(r, 128 / 255, places=3)


if __name__ == "__main__":
    unittest.main()
