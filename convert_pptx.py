"""Convert all SVG slides to PPTX."""
import sys
sys.path.insert(0, 'assets')
from pathlib import Path
from svg_to_pptx_wrapper import svg_to_native_pptx

svg_dir = Path('output/us-china-ai/svgs')
svg_files = sorted(svg_dir.glob('slide_*.svg'))
output_path = Path('output/us-china-ai/us-china-ai-report.pptx')

print(f'Converting {len(svg_files)} SVGs to PPTX...')
for f in svg_files:
    print(f'  {f.name}')

success = svg_to_native_pptx(svg_files, output_path, verbose=True)
status = "SUCCESS" if success else "FAILED"
print(f'Result: {status}')
print(f'Output: {output_path}')
