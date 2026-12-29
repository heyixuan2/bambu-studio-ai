# Prints flat. One object, four filaments, colored by height: only three color changes.
# Water is level, 5 mm thick. Every step is smaller than the one below: nothing hangs over.
import manifold3d as m3d
import numpy as np

SIZE, STEP, WATER, PEAK, STAIR = 110.0, 0.5, 5.0, 44.0, 1.6
rng = np.random.default_rng(31)
n = int(SIZE / STEP) + 1
axis = np.linspace(-SIZE / 2, SIZE / 2, n)
x, y = np.meshgrid(axis, axis, indexing="ij")


def noise(cells):
    """Smooth random hills, `cells` across the board."""
    grid = rng.uniform(-1, 1, (cells + 3, cells + 3))
    u, v = (x / SIZE + 0.5) * cells, (y / SIZE + 0.5) * cells
    i, j = np.minimum(u.astype(int), cells), np.minimum(v.astype(int), cells)
    f, g = u - i, v - j
    f, g = f**3 * (f * (6 * f - 15) + 10), g**3 * (g * (6 * g - 15) + 10)
    return (grid[i, j] * (1 - f) + grid[i + 1, j] * f) * (1 - g) + (
        grid[i, j + 1] * (1 - f) + grid[i + 1, j + 1] * f
    ) * g


ridges, weight = np.zeros_like(x), 1.0
for k, cells in enumerate((3, 6, 12)):
    layer = (1 - np.abs(noise(cells))) ** 2
    ridges += layer * 0.5**k * weight
    weight = np.clip(layer * 1.3, 0, 1)
ridges = (ridges - ridges.min()) / (ridges.max() - ridges.min())
main = np.exp(-((((x - 10) / 30) ** 2 + ((y - 14) / 27) ** 2) ** 0.8))
second = 0.66 * np.exp(-((((x + 27) / 19) ** 2 + ((y - 20) / 20) ** 2) ** 0.8))
third = 0.40 * np.exp(-((((x - 34) / 16) ** 2 + ((y + 16) / 15) ** 2) ** 0.8))
land = (main**2 + second**2 + third**2) ** 0.5 * (0.55 + 0.75 * ridges) + 0.10 * ridges
lake = np.exp(-(((x + 10) / 26) ** 2 + ((y + 25) / 16) ** 2))
height = np.maximum(WATER - 1.5 + (land - 0.34 * lake) * PEAK, WATER * 0.5)

top = np.stack([x, y, height], -1).reshape(-1, 3)
low = np.stack([x, y, np.zeros_like(x)], -1).reshape(-1, 3)
index = np.arange(n * n).reshape(n, n)
a, b, c, d = index[:-1, :-1].ravel(), index[1:, :-1].ravel(), index[1:, 1:].ravel(), index[:-1, 1:].ravel()
up = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
edge = np.concatenate([index[:-1, 0], index[-1, :-1], index[:0:-1, -1], index[0, :0:-1]])
after, under = np.roll(edge, -1), n * n
walls = np.concatenate([np.stack([edge + under, after + under, after], 1), np.stack([edge + under, after, edge], 1)])
faces = np.concatenate([up, up[:, ::-1] + under, walls]).astype(np.uint32)
land = m3d.Manifold(m3d.Mesh(np.concatenate([top, low]).astype(np.float32), faces))
hexagon = m3d.CrossSection.circle(SIZE / 2 - 1, 6).rotate(30)

# Cut the smooth hills into level steps, like the contour lines on a map.
steps = m3d.Manifold.extrude(hexagon, WATER)
z, below = WATER, hexagon
while (line := land.slice(z + STAIR * 0.5)).area() > 6:
    outline = (
        line.offset(0.9, m3d.JoinType.Round, 2, 48)
        .offset(-1.4, m3d.JoinType.Round, 2, 48)
        .offset(0.5, m3d.JoinType.Round, 2, 48)
    )
    below = (outline ^ below.offset(-0.25, m3d.JoinType.Round, 2, 48)).simplify(0.02)
    below = m3d.CrossSection.batch_boolean([c for c in below.decompose() if c.area() > 6], m3d.OpType.Add)
    steps += m3d.Manifold.extrude(below, STAIR + 0.8).translate([0, 0, z - 0.8])
    z += STAIR

levels = {
    "water": (0, WATER),
    "forest": (WATER, WATER + 7 * STAIR),
    "rock": (WATER + 7 * STAIR, WATER + 14 * STAIR),
    "snow": (WATER + 14 * STAIR, 100),
}
result = {
    name: steps ^ m3d.Manifold.cube([200, 200, z1 - z0], True).translate([0, 0, (z0 + z1) / 2])
    for name, (z0, z1) in levels.items()
}
colors = {"water": "#0A6CB4", "forest": "#00AE42", "rock": "#8E9089", "snow": "#FFFFFF"}
print("top", round(z, 1), "mm")
