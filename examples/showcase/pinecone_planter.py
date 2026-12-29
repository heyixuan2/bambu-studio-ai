# Stands as printed. One piece, no supports: every scale grows out of the wall at a steep angle.
# 3 mm wall behind the scales, 8 mm drain hole. Scales follow the golden angle, like a real pinecone.
import math

import manifold3d as m3d

HEIGHT, WALL, SCALES, GOLDEN = 88.0, 3.0, 150, math.pi * (3 - math.sqrt(5))


def radius(z):  # outside of the plain pot
    return 27 + 15 * math.sin(math.pi * (0.10 + 0.62 * z / HEIGHT))


def bead(x, y, z, r=0.9):
    return m3d.Manifold.sphere(r, 10).translate([x, y, z])


def scale(z, size):
    """A pointed leaf: starts as a point on the wall, widens, and ends in a tip that stands away from it."""
    r = radius(z)
    up = min(z + 2.0 * size, HEIGHT + 4)
    back = radius(min(up, HEIGHT)) - WALL * 0.5
    return m3d.Manifold.batch_hull(
        [
            bead(r - 1, 0, z),
            bead(r + 0.40 * size, 0.62 * size, z + size),
            bead(r + 0.40 * size, -0.62 * size, z + size),
            bead(r + 0.62 * size, 0, z + 0.95 * size),
            bead(r + 0.70 * size, 0, up, 0.7),
            bead(back, 0.5 * size, z + 1.1 * size),
            bead(back, -0.5 * size, z + 1.1 * size),
            bead(back, 0, up - 1),
        ]
    )


def turned(offset, top):
    steps = 44
    side = [(max(radius(top * k / steps) + offset, 1), top * k / steps) for k in range(steps + 1)]
    return m3d.Manifold.revolve(m3d.CrossSection([[(0, 0), *side, (0, top)]]), 180)


leaves = []
for i in range(SCALES):
    share = i / (SCALES - 1)
    leaves.append(
        scale(0.5 + share * (HEIGHT - 13), 7.6 + 2.6 * math.sin(math.pi * share)).rotate(
            [0, 0, math.degrees(i * GOLDEN)]
        )
    )
result = turned(0, HEIGHT) + m3d.Manifold.batch_boolean(leaves, m3d.OpType.Add)
hollow = turned(-WALL, HEIGHT + 8) ^ m3d.Manifold.cylinder(HEIGHT + 8, 60, 60).translate([0, 0, 3])
result -= hollow + m3d.Manifold.cylinder(10, 4, 4, 48, True)
result ^= m3d.Manifold.cylinder(HEIGHT + 20, 90, 90)
