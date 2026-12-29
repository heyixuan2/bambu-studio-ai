# Prints upside down: the ring for the E27 socket lies on the plate, the strands climb from it.
# One piece, no supports: strands lean about 45 degrees at most, and at the open end they meet in
# pairs (108 degrees of twist = 6 crossings) because a flat rim there would hang in the air.
import math

import manifold3d as m3d
import numpy as np

HEIGHT, STRANDS, TWIST, THICK, HOLE = 165.0, 20, 108.0, 3.2, 42.0


def radius(t):  # t runs from the socket (0) to the open end (1)
    return 38 + 34 * math.sin(math.pi * min(t * 0.62 + 0.03, 1)) ** 1.25 - 8 * max(0, t - 0.72) / 0.28


def strand(start, way, steps=90, sides=12):
    points = np.array(
        [
            [
                radius(k / steps) * math.cos(start + way * math.radians(TWIST) * k / steps),
                radius(k / steps) * math.sin(start + way * math.radians(TWIST) * k / steps),
                HEIGHT * k / steps,
            ]
            for k in range(steps + 1)
        ]
    )
    rings = []
    for x, y, z in points:
        out = np.array([x, y, 0]) / math.hypot(x, y)
        side = np.array([-out[1], out[0], 0])
        rings.append(
            [
                [x, y, z] + THICK / 2 * (math.cos(a) * out + 1.15 * math.sin(a) * side)
                for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)
            ]
        )
    v = np.array(rings).reshape(-1, 3)
    faces = []
    for k in range(steps):
        for j in range(sides):
            a, b = k * sides + j, k * sides + (j + 1) % sides
            faces += [[a, b, b + sides], [a, b + sides, a + sides]]
    end = steps * sides
    faces += [[0, j + 1, j] for j in range(1, sides - 1)] + [[end, end + j, end + j + 1] for j in range(1, sides - 1)]
    return m3d.Manifold(m3d.Mesh(v.astype(np.float32), np.array(faces, dtype=np.uint32)))


def ring(outer, inner, height, z=0):
    return (
        m3d.Manifold.cylinder(height, outer, outer, 180)
        - m3d.Manifold.cylinder(height + 2, inner, inner, 180).translate([0, 0, -1])
    ).translate([0, 0, z])


strands = [strand(2 * math.pi * i / STRANDS, way) for i in range(STRANDS) for way in (1, -1)]
result = m3d.Manifold.batch_boolean(strands, m3d.OpType.Add)
result += ring(radius(0) + 2, HOLE / 2, 3)
result ^= m3d.Manifold.cylinder(HEIGHT, 120, 120, 8)
