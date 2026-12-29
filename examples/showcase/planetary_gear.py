# Prints flat in one go, already assembled. One piece per gear, held in by the V-shaped teeth.
# About 0.3 mm between teeth so that it turns freely; bottom edges are eased so the first layer can't fuse.
import math

import manifold3d as m3d

MODULE, HEIGHT, GAP, PLANETS = 2.0, 16.0, 0.4, 5
SUN, PLANET = 15, 10
RING = SUN + 2 * PLANET
TWIST = 24.0  # degrees the sun's teeth turn over half the height


def circle(radius, segments=180):
    return m3d.CrossSection.circle(radius, segments)


def gear(teeth):
    """External gear cut by rolling a 25 degree rack around it, so the teeth really mesh."""
    pitch, slope, reach = MODULE * teeth / 2, math.tan(math.radians(25)), 1.2 * MODULE
    blank, quarter = circle(pitch + MODULE), math.pi * MODULE / 4
    tooth = m3d.CrossSection(
        [
            [
                (-reach, -quarter + reach * slope),
                (MODULE * 1.5, -quarter - MODULE * 1.5 * slope),
                (MODULE * 1.5, quarter + MODULE * 1.5 * slope),
                (-reach, quarter - reach * slope),
            ]
        ]
    )
    cuts, steps = [], 14
    for i in range(teeth):
        for k in range(-steps, steps + 1):
            roll = k / steps * 1.6 * math.pi / teeth
            at = tooth.translate([pitch, pitch * roll])
            cuts.append(at.rotate(math.degrees(-roll + (i + 0.5) * 2 * math.pi / teeth)))
    return blank - m3d.CrossSection.batch_boolean(cuts, m3d.OpType.Add)


def herringbone(shape, twist):
    half = m3d.Manifold.extrude(shape, HEIGHT / 2, 24, twist)
    return half.mirror([0, 0, 1]).translate([0, 0, HEIGHT / 2]) + half.translate([0, 0, HEIGHT / 2])


def turn(angle):  # planet's own rotation when it rolls around inside the ring
    return 180 + 180 / PLANET - angle * (RING / PLANET - 1)


sun, planet = gear(SUN), gear(PLANET)
orbit, rolls = MODULE * (SUN + PLANET) / 2, 720
path = [
    planet.rotate(turn(a)).translate([orbit * math.cos(math.radians(a)), orbit * math.sin(math.radians(a))])
    for a in (i * 360 / rolls for i in range(rolls))
]
inside = (m3d.CrossSection.batch_boolean(path, m3d.OpType.Add) + circle(MODULE * RING / 2 - MODULE)).offset(
    GAP / 2, m3d.JoinType.Round
)
outline = circle(MODULE * RING / 2 + 8) - m3d.CrossSection.batch_boolean(
    [circle(3.2, 48).translate([MODULE * RING / 2 + 9.6, 0]).rotate(i * 15) for i in range(24)], m3d.OpType.Add
)

down = -TWIST * SUN / PLANET
pieces = []
flat = sun.offset(-GAP / 2, m3d.JoinType.Round) - circle(4.6, 6)
pieces.append((flat, TWIST, (0, 0), 0))
for i in range(PLANETS):
    a = i * 360 / PLANETS
    flat = planet.offset(-GAP / 2, m3d.JoinType.Round) - circle(4, 64)
    pieces.append((flat, down, (orbit * math.cos(math.radians(a)), orbit * math.sin(math.radians(a))), turn(a)))
result = m3d.Manifold()
for flat, twist, at, spin in pieces:
    body = herringbone(flat, twist)
    foot = m3d.Manifold.extrude(circle(60), 0.4) - m3d.Manifold.extrude(
        flat.offset(-0.3, m3d.JoinType.Round), 0.4
    ).rotate([0, 0, twist])
    result += (body - foot).rotate([0, 0, spin]).translate([*at, 0])
teeth = herringbone(inside, down * PLANET / RING)
result += (
    m3d.Manifold.extrude(outline, HEIGHT)
    - teeth
    - m3d.Manifold.extrude(inside.offset(0.3, m3d.JoinType.Round), 0.4).rotate([0, 0, down * PLANET / RING])
)
crumbs = [part for part in result.decompose() if part.volume() < 1]
for crumb in crumbs:
    result -= crumb
