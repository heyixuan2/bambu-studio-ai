# Jar and lid print side by side, both open side up, no supports. 2.4 mm walls or more.
# A real screw thread, 4 mm per turn, 0.3 mm play on each side so that it turns by hand.
import math

import manifold3d as m3d
import numpy as np

RADIUS, HEIGHT, LOBES, TWIST, PITCH, PLAY = 34.0, 72.0, 9, 80.0, 4.0, 0.3
NECK, NECK_HEIGHT, DEEP = 27.0, 13.0, 1.5


def flower(radius, wave=2.6, count=360):
    angle = np.linspace(0, 2 * math.pi, count, endpoint=False)
    r = radius + wave * np.abs(np.cos(LOBES * angle / 2)) ** 0.7 - wave
    return m3d.CrossSection([np.stack([r * np.cos(angle), r * np.sin(angle)], 1)])


def rod(radius, height, z=0, top=None):
    return m3d.Manifold.cylinder(height, radius, radius if top is None else top, 180).translate([0, 0, z])


def thread(radius, height, grow=0.0):
    """Screw ridge around a rod: a tapered ridge swept along a helix."""
    turns, per = (height - PITCH * 0.9) / PITCH, 96
    steps, rows = int(turns * per), []
    half = PITCH * 0.36 + grow
    for k in range(steps + 1):
        a, z = 2 * math.pi * k / per, PITCH * 0.45 + PITCH * k / per
        fade = min(1, k / 20, (steps - k) / 20)
        deep = max(DEEP * fade + grow, 0.02)
        for r, dz in (
            (radius - 0.6, -half),
            (radius + deep, -half + min(DEEP, half * 0.8)),
            (radius + deep, half - min(DEEP, half * 0.8)),
            (radius - 0.6, half),
        ):
            rows.append([r * math.cos(a), r * math.sin(a), z + dz])
    faces = []
    for k in range(steps):
        for j in range(4):
            p, q = k * 4 + j, k * 4 + (j + 1) % 4
            faces += [[p, p + 4, q + 4], [p, q + 4, q]]
    e = steps * 4
    faces += [[0, 1, 2], [0, 2, 3], [e, e + 2, e + 1], [e, e + 3, e + 2]]
    solid = m3d.Manifold(m3d.Mesh(np.array(rows, np.float32), np.array(faces, np.uint32)))
    return (
        solid
        if solid.volume() > 0
        else m3d.Manifold(m3d.Mesh(np.array(rows, np.float32), np.array(faces, np.uint32)[:, ::-1]))
    )


body = m3d.Manifold.extrude(flower(RADIUS), HEIGHT, 72, TWIST)
neck = rod(NECK, NECK_HEIGHT + 1, HEIGHT - 1) + thread(NECK, NECK_HEIGHT).translate([0, 0, HEIGHT])
jar = body + neck - rod(NECK - 2.6, HEIGHT + NECK_HEIGHT, 3)

cap = NECK_HEIGHT + 3.4
lid = m3d.Manifold.extrude(flower(RADIUS), cap, 18, -TWIST * cap / HEIGHT)
bore = rod(NECK + PLAY, cap, 3) + thread(NECK, NECK_HEIGHT + 4, PLAY).translate([0, 0, 2.4])
lid -= bore ^ rod(60, cap, 3)
result = {"jar": jar, "lid": lid}
