"""
test_validate_svg.py — Unit tests for assets/validate_svg.py

Covers:
  - Color compliance detection (valid and invalid colors)
  - Font compliance detection
  - Coordinate bounds checking
  - Prohibited element detection
  - Data reference extraction
  - Cross-reference checking

Run: python -m pytest tests/test_validate_svg.py -v
  or: python -m unittest tests.test_validate_svg -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "assets"))

from validate_svg import (
    check_color_compliance,
    check_font_compliance,
    check_coordinate_bounds,
    extract_data_references,
    cross_reference_check,
    VALID_COLORS_LOWER,
)
import xml.etree.ElementTree as ET


class TestColorCompliance(unittest.TestCase):
    """Test color validation against design system palette."""

    def _make_svg(self, elements_xml):
        return ET.fromstring(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720">'
            f"{elements_xml}</svg>"
        )

    def test_valid_color_passes(self):
        root = self._make_svg('<text fill="#708FA3">Hello</text>')
        violations = check_color_compliance(root)
        self.assertEqual(len(violations), 0)

    def test_css_var_passes(self):
        root = self._make_svg('<text fill="var(--c-primary)">Hello</text>')
        violations = check_color_compliance(root)
        self.assertEqual(len(violations), 0)

    def test_invalid_color_detected(self):
        root = self._make_svg('<text fill="#FF0000">Hello</text>')
        violations = check_color_compliance(root)
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0]["severity"], "error")
        self.assertEqual(violations[0]["value"], "#FF0000")

    def test_multiple_violations(self):
        root = self._make_svg(
            '<text fill="#FF0000">A</text>'
            '<rect fill="#00FF00" width="10" height="10"/>'
        )
        violations = check_color_compliance(root)
        self.assertEqual(len(violations), 2)

    def test_none_fill_ignored(self):
        root = self._make_svg('<text fill="none">Hello</text>')
        violations = check_color_compliance(root)
        self.assertEqual(len(violations), 0)

    def test_short_hex_expanded(self):
        root = self._make_svg('<text fill="#F00">Hello</text>')
        violations = check_color_compliance(root)
        # #F00 → #FF0000, not in palette
        self.assertEqual(len(violations), 1)


class TestFontCompliance(unittest.TestCase):
    """Test font family validation."""

    def _make_svg(self, elements_xml):
        return ET.fromstring(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720">'
            f"{elements_xml}</svg>"
        )

    def test_valid_font_passes(self):
        root = self._make_svg(
            '<text font-family="var(--font-title)">Hello</text>'
        )
        violations = check_font_compliance(root)
        self.assertEqual(len(violations), 0)

    def test_standard_font_passes(self):
        root = self._make_svg(
            '<text font-family="Microsoft YaHei, PingFang SC, sans-serif">Hello</text>'
        )
        violations = check_font_compliance(root)
        self.assertEqual(len(violations), 0)

    def test_unknown_font_detected(self):
        root = self._make_svg(
            '<text font-family="Comic Sans MS">Hello</text>'
        )
        violations = check_font_compliance(root)
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0]["severity"], "warning")


class TestCoordinateBounds(unittest.TestCase):
    """Test coordinate bounds checking."""

    def _make_svg(self, elements_xml):
        return ET.fromstring(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720">'
            f"{elements_xml}</svg>"
        )

    def test_within_bounds(self):
        root = self._make_svg(
            '<rect x="100" y="100" width="200" height="150"/>'
        )
        violations = check_coordinate_bounds(root)
        self.assertEqual(len(violations), 0)

    def test_x_overflow_detected(self):
        root = self._make_svg(
            '<rect x="1200" y="100" width="200" height="150"/>'
        )
        violations = check_coordinate_bounds(root)
        self.assertTrue(any(v["attribute"] == "x+width" for v in violations))

    def test_y_overflow_detected(self):
        root = self._make_svg(
            '<rect x="100" y="650" width="200" height="150"/>'
        )
        violations = check_coordinate_bounds(root)
        self.assertTrue(any(v["attribute"] == "y+height" for v in violations))


class TestDataReferences(unittest.TestCase):
    """Test D## reference extraction and cross-referencing."""

    def test_extract_refs(self):
        text = "According to D01, the market grew 15%. D02 shows D03 trends."
        refs = extract_data_references(text)
        self.assertEqual(sorted(refs), ["01", "02", "03"])

    def test_no_refs(self):
        text = "No data references here."
        refs = extract_data_references(text)
        self.assertEqual(refs, [])

    def test_duplicate_refs_deduplicated(self):
        text = "D01 appears twice: D01 and D01."
        refs = extract_data_references(text)
        self.assertEqual(refs, ["01"])

    def test_cross_reference_no_memo(self):
        result = cross_reference_check(["01", "02"], None)
        self.assertEqual(result["status"], "skipped")


class TestValidColorsPalette(unittest.TestCase):
    """Test that the palette itself is well-formed."""

    def test_all_colors_are_valid_hex(self):
        for color in VALID_COLORS_LOWER:
            self.assertTrue(color.startswith("#"), f"{color} is not valid hex")
            self.assertEqual(len(color), 7, f"{color} should be 7 chars (#RRGGBB)")

    def test_palette_has_minimum_colors(self):
        # Design system defines at least 15 colors
        self.assertGreaterEqual(len(VALID_COLORS_LOWER), 15)


if __name__ == "__main__":
    unittest.main()
