"""Generate the abstract topographic background (src/topo.svg).

Smooth random terrain -> contour lines -> simplified SVG paths.
Run: python3 tools/make_topo.py  (needs numpy, scipy, scikit-image)
"""
import os
import numpy as np
from scipy.ndimage import gaussian_filter
from skimage.measure import find_contours, approximate_polygon

W, H = 1600, 1000          # SVG size
GRID = 4                   # px per terrain cell
LEVELS = 26                # number of contour lines
SEED = 7

rng = np.random.default_rng(SEED)
gw, gh = W // GRID + 1, H // GRID + 1

# layered noise: broad hills + medium detail
z = gaussian_filter(rng.standard_normal((gh, gw)), 38) * 6
z += gaussian_filter(rng.standard_normal((gh, gw)), 16) * 1.2
z = (z - z.min()) / (z.max() - z.min())

paths = []
for i, lvl in enumerate(np.linspace(0.04, 0.96, LEVELS)):
    major = i % 5 == 0
    for c in find_contours(z, lvl):
        if len(c) < 12:
            continue
        c = approximate_polygon(c, tolerance=0.35) * GRID
        d = "M" + " L".join(f"{x:.0f} {y:.0f}" for y, x in c)
        paths.append((major, d))

minor = "".join(f'<path d="{d}"/>' for m, d in paths if not m)
major = "".join(f'<path d="{d}"/>' for m, d in paths if m)
svg = (
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">'
    f'<g fill="none" stroke="#5FD6D6" stroke-linejoin="round" stroke-linecap="round">'
    f'<g stroke-width="1" stroke-opacity="0.35">{minor}</g>'
    f'<g stroke-width="1.4" stroke-opacity="0.6">{major}</g>'
    f"</g></svg>"
)
out = os.path.join(os.path.dirname(__file__), "..", "src", "topo.svg")
with open(out, "w") as f:
    f.write(svg)
print(f"wrote {out}: {len(svg)//1024} KB, {len(paths)} paths")
