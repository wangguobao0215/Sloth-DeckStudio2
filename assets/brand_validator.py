#!/usr/bin/env python3
"""
Brand Asset Color Validation Protocol
Visual Director SS8 - Brand Color Fidelity Checker

Validates and corrects background colors across brand image assets,
ensuring consistency with the canonical brand_navy (#0A2E5A).
"""

import os
import sys
import struct
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    from PIL import Image
except ImportError:
    raise ImportError(
        "Pillow is required for brand_validator. "
        "Install with: pip install Pillow"
    )

# Supported image extensions
SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg"}

# Theme-to-Navy color mapping
THEME_NAVY_MAP = {
    "consulting-classic": "#0A2E5A",
    "corporate-clean": "#1B3A5C",
    "data-story": "#1A2332",
    "editorial-magazine": "#2C2C2C",
    "tech-keynote": "#0D1117",
}

# Default brand target color: #0A2E5A -> RGB(10, 46, 90)
DEFAULT_BRAND_NAVY = (10, 46, 90)

# Delta-E thresholds
DELTA_E_PASS = 8
DELTA_E_NEEDS_FIX = 25


def _rgb_to_hex(rgb: Tuple[int, int, int]) -> str:
    """Convert an RGB tuple to a hex color string."""
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    """Convert a hex color string (#RRGGBB) to an RGB tuple."""
    hex_color = hex_color.lstrip("#")
    if len(hex_color) != 6:
        raise ValueError(f"Invalid hex color format: {hex_color}")
    return struct.unpack("BBB", bytes.fromhex(hex_color))


def _clamp(value: int, lo: int = 0, hi: int = 255) -> int:
    """Clamp an integer to the [lo, hi] range."""
    return max(lo, min(hi, value))


def sample_pixels(
    image_path: str,
    sample_points: Optional[List[Tuple[int, int]]] = None,
) -> Dict:
    """
    Sample pixel colors from an image at specified points.

    Args:
        image_path: Path to the image file.
        sample_points: List of (x, y) pixel coordinates to sample.
                       Defaults to 4 corners + center of the image.

    Returns:
        A dict with keys:
            - sampled_points: list of (x, y) coordinates actually sampled
            - colors: list of (R, G, B) tuples for each sampled point
            - mean_rgb: (R, G, B) mean across all sampled points
            - hex: hex string of the mean color

    Raises:
        FileNotFoundError: If the image file does not exist.
        ValueError: If the image cannot be opened or read.
    """
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    try:
        img = Image.open(image_path).convert("RGB")
    except Exception as e:
        raise ValueError(f"Cannot open image '{image_path}': {e}")

    width, height = img.size

    if sample_points is None:
        # 4 corners + center
        margin_x = max(1, width // 10)
        margin_y = max(1, height // 10)
        sample_points = [
            (margin_x, margin_y),                     # top-left (inset)
            (width - margin_x - 1, margin_y),          # top-right (inset)
            (margin_x, height - margin_y - 1),         # bottom-left (inset)
            (width - margin_x - 1, height - margin_y - 1),  # bottom-right (inset)
            (width // 2, height // 2),                 # center
        ]

    # Filter out-of-bounds points
    valid_points = [
        (x, y) for x, y in sample_points
        if 0 <= x < width and 0 <= y < height
    ]

    if not valid_points:
        raise ValueError(
            f"No valid sample points within image bounds ({width}x{height})"
        )

    colors = [img.getpixel((x, y))[:3] for x, y in valid_points]

    mean_r = sum(c[0] for c in colors) / len(colors)
    mean_g = sum(c[1] for c in colors) / len(colors)
    mean_b = sum(c[2] for c in colors) / len(colors)
    mean_rgb = (_clamp(round(mean_r)), _clamp(round(mean_g)), _clamp(round(mean_b)))

    return {
        "sampled_points": valid_points,
        "colors": colors,
        "mean_rgb": mean_rgb,
        "hex": _rgb_to_hex(mean_rgb),
    }


def calculate_color_delta(
    rgb1: Tuple[int, int, int],
    rgb2: Tuple[int, int, int],
) -> float:
    """
    Simplified Delta-E color distance calculation.

    Uses the Chebyshev distance (max of absolute channel differences)
    as a fast, perceptually reasonable approximation.

    Args:
        rgb1: First color as (R, G, B).
        rgb2: Second color as (R, G, B).

    Returns:
        The Delta-E value (float).
    """
    delta_r = abs(rgb1[0] - rgb2[0])
    delta_g = abs(rgb1[1] - rgb2[1])
    delta_b = abs(rgb1[2] - rgb2[2])
    return float(max(delta_r, delta_g, delta_b))


def validate_brand_assets(
    brand_dir: str,
    target_color: Tuple[int, int, int] = DEFAULT_BRAND_NAVY,
    theme_name: str = "consulting-classic",
) -> List[Dict]:
    """
    Scan all image files in a brand directory and validate background color fidelity.

    Args:
        brand_dir: Path to the directory containing brand image assets.
        target_color: The expected brand color as (R, G, B).
                      Defaults to brand_navy RGB(10, 46, 90).
        theme_name: Theme name used to derive the Brand-Navy target color.
                    Defaults to "consulting-classic". When provided, the
                    target_color is overridden by THEME_NAVY_MAP if present.

    Returns:
        A list of dicts, one per image, with keys:
            - filename: str
            - sampled_color: (R, G, B) mean sampled color
            - sampled_hex: hex string of sampled color
            - delta_e: float, simplified Delta-E vs target
            - status: "pass" | "needs_fix" | "severe"
            - error: str or None (populated if file could not be processed)
    """
    dir_path = Path(brand_dir)
    if not dir_path.is_dir():
        raise FileNotFoundError(f"Brand directory not found: {brand_dir}")

    # Derive target color from theme if available
    theme_navy_hex = THEME_NAVY_MAP.get(theme_name)
    if theme_navy_hex:
        target_color = _hex_to_rgb(theme_navy_hex)

    results = []

    image_files = sorted(
        f for f in dir_path.iterdir()
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
    )

    for img_path in image_files:
        entry = {
            "filename": img_path.name,
            "sampled_color": None,
            "sampled_hex": None,
            "delta_e": None,
            "status": "error",
            "error": None,
        }
        try:
            sample_result = sample_pixels(str(img_path))
            mean_rgb = sample_result["mean_rgb"]
            delta_e = calculate_color_delta(mean_rgb, target_color)

            if delta_e <= DELTA_E_PASS:
                status = "pass"
            elif delta_e <= DELTA_E_NEEDS_FIX:
                status = "needs_fix"
            else:
                status = "severe"

            entry.update({
                "sampled_color": mean_rgb,
                "sampled_hex": sample_result["hex"],
                "delta_e": round(delta_e, 2),
                "status": status,
            })
        except (FileNotFoundError, ValueError, OSError) as e:
            entry["error"] = str(e)

        results.append(entry)

    return results


def fix_background_color(
    image_path: str,
    output_path: str,
    target_hex: str = "#0A2E5A",
    tolerance: int = 35,
) -> bool:
    """
    Replace background pixels with the target brand color.

    Pixels whose color is within `tolerance` (Chebyshev distance) of the
    sampled background color are replaced with `target_hex`.

    Args:
        image_path: Path to the source image.
        output_path: Path to save the corrected image.
        target_hex: The brand color in hex format (#RRGGBB).
        tolerance: Maximum channel distance to consider a pixel as background.

    Returns:
        True if pixels were replaced and the image was saved.
        False if no pixels matched (no fix needed).

    Raises:
        FileNotFoundError: If the source image does not exist.
        ValueError: If the image cannot be read.
    """
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    try:
        img = Image.open(image_path)
    except Exception as e:
        raise ValueError(f"Cannot open image '{image_path}': {e}")

    # Preserve alpha if present
    has_alpha = img.mode == "RGBA"
    img_rgb = img.convert("RGB")
    width, height = img_rgb.size

    # Sample background from corners (inset)
    sample_result = sample_pixels(image_path)
    bg_color = sample_result["mean_rgb"]
    target_rgb = _hex_to_rgb(target_hex)

    # If background already matches target, skip
    if calculate_color_delta(bg_color, target_rgb) <= DELTA_E_PASS:
        return False

    pixels = img_rgb.load()
    replaced_count = 0

    for y in range(height):
        for x in range(width):
            px = pixels[x, y][:3]
            if calculate_color_delta(px, bg_color) <= tolerance:
                pixels[x, y] = target_rgb
                replaced_count += 1

    if replaced_count == 0:
        return False

    # Reconstruct image with original mode if alpha was present
    if has_alpha:
        alpha_channel = img.split()[3]
        img_rgb.putalpha(alpha_channel)

    # Ensure output directory exists
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Save with optimization
    ext = out_path.suffix.lower()
    save_kwargs = {}
    if ext in (".jpg", ".jpeg"):
        save_kwargs = {"quality": 85, "optimize": True}
    elif ext == ".png":
        save_kwargs = {"optimize": True}

    img_rgb.save(output_path, **save_kwargs)
    return True


def compress_asset(
    image_path: str,
    output_path: str,
    max_size_kb: int = 200,
) -> Dict:
    """
    Compress an image asset to a target maximum file size.

    Uses iterative resizing and quality reduction to approach the target
    size while preserving visual quality as much as possible.

    Args:
        image_path: Path to the source image.
        output_path: Path to save the compressed image.
        max_size_kb: Target maximum file size in kilobytes.

    Returns:
        A dict with:
            - original_size: int (bytes of source)
            - compressed_size: int (bytes of output)
            - dimensions: (width, height) of the output image
            - success: bool (True if compressed_size <= max_size_kb * 1024)

    Raises:
        FileNotFoundError: If the source image does not exist.
        ValueError: If the image cannot be read.
    """
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    original_size = path.stat().st_size

    try:
        img = Image.open(image_path).convert("RGB")
    except Exception as e:
        raise ValueError(f"Cannot open image '{image_path}': {e}")

    # Ensure output directory exists
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    max_bytes = max_size_kb * 1024

    # If already small enough, just copy with optimization
    ext = out_path.suffix.lower()
    if original_size <= max_bytes and ext in (".jpg", ".jpeg"):
        img.save(output_path, quality=95, optimize=True)
        compressed_size = out_path.stat().st_size
        return {
            "original_size": original_size,
            "compressed_size": compressed_size,
            "dimensions": img.size,
            "success": compressed_size <= max_bytes,
        }

    # Iterative compression: reduce quality first, then resize
    current_img = img.copy()
    quality = 90
    scale_factor = 1.0

    for _ in range(10):  # max 10 iterations
        if ext in (".jpg", ".jpeg"):
            current_img.save(output_path, quality=quality, optimize=True)
        elif ext == ".png":
            current_img.save(output_path, optimize=True)
        else:
            current_img.save(output_path, quality=quality, optimize=True)

        compressed_size = out_path.stat().st_size
        if compressed_size <= max_bytes:
            break

        # First reduce quality
        if quality > 40:
            quality -= 10
        else:
            # Then reduce dimensions
            scale_factor *= 0.85
            new_w = max(1, round(img.size[0] * scale_factor))
            new_h = max(1, round(img.size[1] * scale_factor))
            current_img = img.resize((new_w, new_h), Image.LANCZOS)

    compressed_size = out_path.stat().st_size
    final_dimensions = current_img.size

    return {
        "original_size": original_size,
        "compressed_size": compressed_size,
        "dimensions": final_dimensions,
        "success": compressed_size <= max_bytes,
    }


def generate_report(validation_results: List[Dict]) -> str:
    """
    Generate a Markdown-formatted validation report table.

    Args:
        validation_results: List of result dicts from validate_brand_assets().

    Returns:
        A string containing the Markdown report.
    """
    lines = []
    lines.append("## Brand Asset Color Validation Report")
    lines.append("")

    # Summary counts
    total = len(validation_results)
    pass_count = sum(1 for r in validation_results if r["status"] == "pass")
    fix_count = sum(1 for r in validation_results if r["status"] == "needs_fix")
    severe_count = sum(1 for r in validation_results if r["status"] == "severe")
    error_count = sum(1 for r in validation_results if r["status"] == "error")

    lines.append(f"**Total assets scanned:** {total}")
    lines.append("")
    lines.append(f"- Pass: {pass_count}")
    lines.append(f"- Needs fix: {fix_count}")
    lines.append(f"- Severe: {severe_count}")
    if error_count:
        lines.append(f"- Errors: {error_count}")
    lines.append("")

    # Table header
    lines.append("| 素材名 | 原始背景色 | ΔE | 处理状态 |")
    lines.append("|--------|-----------|-----|---------|")

    for r in validation_results:
        filename = r["filename"]
        sampled_hex = r.get("sampled_hex") or "-"
        delta_e = r.get("delta_e")
        delta_e_str = f"{delta_e:.1f}" if delta_e is not None else "-"
        status = r["status"]

        # Map status to display label
        status_display = {
            "pass": "pass",
            "needs_fix": "needs_fix",
            "severe": "severe",
            "error": "error",
        }.get(status, status)

        if r.get("error"):
            status_display = f"error: {r['error']}"

        lines.append(f"| {filename} | {sampled_hex} | {delta_e_str} | {status_display} |")

    lines.append("")
    lines.append("---")
    lines.append(f"*Target brand color: {_rgb_to_hex(DEFAULT_BRAND_NAVY)} (brand_navy)*")
    lines.append(f"*Thresholds: pass <= {DELTA_E_PASS}, needs_fix <= {DELTA_E_NEEDS_FIX}, severe > {DELTA_E_NEEDS_FIX}*")

    return "\n".join(lines)


if __name__ == "__main__":
    brand_dir = sys.argv[1] if len(sys.argv) > 1 else "assets/brand"
    print(f"Scanning brand assets in: {brand_dir}")
    print()

    try:
        results = validate_brand_assets(brand_dir)
        if not results:
            print(f"No supported image files found in '{brand_dir}'.")
            print(f"Supported formats: {', '.join(sorted(SUPPORTED_EXTENSIONS))}")
            sys.exit(0)

        print(generate_report(results))

        # Auto-fix assets that need correction
        fixable = [r for r in results if r["status"] in ("needs_fix", "severe")]
        if fixable:
            print()
            print(f"Attempting auto-fix for {len(fixable)} asset(s)...")
            for r in fixable:
                src = os.path.join(brand_dir, r["filename"])
                dst = os.path.join(brand_dir, "fixed_" + r["filename"])
                try:
                    applied = fix_background_color(src, dst)
                    if applied:
                        print(f"  [FIXED] {r['filename']} -> fixed_{r['filename']}")
                    else:
                        print(f"  [SKIP]  {r['filename']} (no fix needed)")
                except (FileNotFoundError, ValueError, OSError) as e:
                    print(f"  [FAIL]  {r['filename']}: {e}")

    except FileNotFoundError as e:
        print(f"Error: {e}")
        sys.exit(1)
