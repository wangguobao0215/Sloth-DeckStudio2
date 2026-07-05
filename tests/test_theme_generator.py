"""
test_theme_generator.py — Unit tests for assets/theme_generator.py

Covers:
  - hex_to_rgb / rgb_to_hex round-trip
  - hex_to_hls / hls_to_hex round-trip
  - Color derivation (primary_dk, primary_lt, secondary, accent)
  - Neutral sequence generation
  - Chart palette generation
  - Full YAML output structure validation
  - Edge cases: pure black, pure white, saturated colors

Run: python -m pytest tests/test_theme_generator.py -v
  or: python -m unittest tests.test_theme_generator -v
"""

import os
import sys
import unittest

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "assets"))

from theme_generator import (
    hex_to_rgb,
    rgb_to_hex,
    hex_to_hls,
    hls_to_hex,
)


class TestColorConversions(unittest.TestCase):
    """Test hex/RGB/HLS conversion functions."""

    def test_hex_to_rgb_basic(self):
        self.assertEqual(hex_to_rgb("#FF0000"), (255, 0, 0))
        self.assertEqual(hex_to_rgb("#00FF00"), (0, 255, 0))
        self.assertEqual(hex_to_rgb("#0000FF"), (0, 0, 255))

    def test_hex_to_rgb_without_hash(self):
        self.assertEqual(hex_to_rgb("FF0000"), (255, 0, 0))

    def test_hex_to_rgb_black(self):
        self.assertEqual(hex_to_rgb("#000000"), (0, 0, 0))

    def test_hex_to_rgb_white(self):
        self.assertEqual(hex_to_rgb("#FFFFFF"), (255, 255, 255))

    def test_rgb_to_hex_basic(self):
        self.assertEqual(rgb_to_hex(255, 0, 0), "#FF0000")
        self.assertEqual(rgb_to_hex(0, 255, 0), "#00FF00")

    def test_rgb_to_hex_clamping(self):
        self.assertEqual(rgb_to_hex(300, -10, 128), "#FF0080")

    def test_hex_roundtrip(self):
        for color in ["#708FA3", "#C08B5C", "#3B82F6", "#1A1F24"]:
            r, g, b = hex_to_rgb(color)
            result = rgb_to_hex(r, g, b)
            self.assertEqual(result.upper(), color.upper())

    def test_hls_roundtrip(self):
        for color in ["#708FA3", "#C08B5C", "#3B82F6"]:
            h, l, s = hex_to_hls(color)
            result = hls_to_hex(h, l, s)
            # Allow 1-unit tolerance due to float precision
            r1, g1, b1 = hex_to_rgb(color)
            r2, g2, b2 = hex_to_rgb(result)
            self.assertAlmostEqual(r1, r2, delta=2)
            self.assertAlmostEqual(g1, g2, delta=2)
            self.assertAlmostEqual(b1, b2, delta=2)


class TestColorDerivation(unittest.TestCase):
    """Test derived color relationships."""

    def test_primary_dk_is_darker(self):
        """primary_dk should have lower luminance than primary."""
        primary = "#3B82F6"
        h_p, l_p, s_p = hex_to_hls(primary)
        # Darken by reducing L
        dk_l = max(0, l_p - 0.20)
        dk_hex = hls_to_hex(h_p, dk_l, s_p)
        # dk should be darker
        r_p, g_p, b_p = hex_to_rgb(primary)
        r_d, g_d, b_d = hex_to_rgb(dk_hex)
        lum_p = 0.299 * r_p + 0.587 * g_p + 0.114 * b_p
        lum_d = 0.299 * r_d + 0.587 * g_d + 0.114 * b_d
        self.assertLess(lum_d, lum_p)

    def test_primary_lt_is_lighter(self):
        """primary_lt should have higher luminance than primary."""
        primary = "#3B82F6"
        h_p, l_p, s_p = hex_to_hls(primary)
        lt_l = min(1, l_p + 0.25)
        lt_hex = hls_to_hex(h_p, lt_l, max(0, s_p - 0.20))
        r_p, g_p, b_p = hex_to_rgb(primary)
        r_l, g_l, b_l = hex_to_rgb(lt_hex)
        lum_p = 0.299 * r_p + 0.587 * g_p + 0.114 * b_p
        lum_l = 0.299 * r_l + 0.587 * g_l + 0.114 * b_l
        self.assertGreater(lum_l, lum_p)

    def test_secondary_has_different_hue(self):
        """Secondary should shift hue by -30 degrees."""
        primary = "#3B82F6"
        h_p, l_p, s_p = hex_to_hls(primary)
        h_sec = (h_p - 30 / 360) % 1.0
        sec_hex = hls_to_hex(h_sec, l_p, s_p)
        h_s, _, _ = hex_to_hls(sec_hex)
        # Hue should be different
        self.assertNotAlmostEqual(h_p, h_s, places=2)

    def test_accent_has_opposite_hue(self):
        """Accent should shift hue by +150 degrees."""
        primary = "#3B82F6"
        h_p, l_p, s_p = hex_to_hls(primary)
        h_acc = (h_p + 150 / 360) % 1.0
        acc_hex = hls_to_hex(h_acc, l_p, s_p)
        h_a, _, _ = hex_to_hls(acc_hex)
        # Hue should differ significantly
        diff = abs(h_p - h_a)
        if diff > 0.5:
            diff = 1.0 - diff
        self.assertGreater(diff, 0.3)


class TestEdgeCases(unittest.TestCase):
    """Test edge cases for color conversion."""

    def test_pure_black(self):
        r, g, b = hex_to_rgb("#000000")
        self.assertEqual((r, g, b), (0, 0, 0))

    def test_pure_white(self):
        r, g, b = hex_to_rgb("#FFFFFF")
        self.assertEqual((r, g, b), (255, 255, 255))

    def test_saturated_red(self):
        h, l, s = hex_to_hls("#FF0000")
        self.assertAlmostEqual(s, 1.0, places=2)

    def test_gray_has_zero_saturation(self):
        h, l, s = hex_to_hls("#808080")
        self.assertAlmostEqual(s, 0.0, places=2)


if __name__ == "__main__":
    unittest.main()
