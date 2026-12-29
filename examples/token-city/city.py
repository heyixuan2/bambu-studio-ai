"""The shapes of a token city: a board for a month, a tower for a day, a test strip.

All sizes in millimetres. Everything prints flat on the plate without supports.
"""

import calendar

import manifold3d as m3d

from bambu_studio_ai.cad.lettering import text

TOWER = 12.0  # side of a tower, exactly
PITCH, COLS, ROWS, EDGE = 16.0, 7, 5, 4.0
HEIGHT, FLOOR = 8.0, 3.0  # of the board, and what is left below a slot
FOOT = HEIGHT - FLOOR - 0.2  # the part of a tower that disappears in its slot
INK = 0.6  # depth of letters
MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
BOARD_SIZE = (COLS * PITCH + 2 * EDGE, ROWS * PITCH + 2 * EDGE, HEIGHT)
GAPS = (0.1, 0.2, 0.3, 0.4, 0.5)
STRIP_SIZE = (len(GAPS) * PITCH + 2 * EDGE, 47.0, 16 + FOOT)
STEPPED = 10.0  # lower towers are plain blocks


def block(x, y, z, cut=0.0):
    """A box standing on z = 0, its four upright edges cut off by `cut`."""
    a, b = x / 2, y / 2
    if not cut:
        return m3d.Manifold.cube([x, y, z], True).translate([0, 0, z / 2])
    corners = [(-a + cut, -b), (a - cut, -b), (a, -b + cut), (a, b - cut),
               (a - cut, b), (-a + cut, b), (-a, b - cut), (-a, -b + cut)]
    return m3d.Manifold.extrude(m3d.CrossSection([corners]), z)


def frustum(low, high, z):
    """A square that grows from `low` to `high` over the height z."""
    flat = 0.001
    return m3d.Manifold.batch_hull([block(low, low, flat),
                                    block(high, high, flat).translate([0, 0, z - flat])])


def slot(gap):
    """What is taken out of a board for one tower: from its floor up, wider at the mouth."""
    side, deep = TOWER + gap, HEIGHT - FLOOR
    mouth = frustum(side, side + 1.2, 0.6).translate([0, 0, HEIGHT - 0.6])
    return block(side, side, deep + 1).translate([0, 0, FLOOR]) + mouth


def tower(height):
    """`height` is what shows above the board. The foot's lower edge is cut so that it slides in."""
    steps = height >= STEPPED
    body = FOOT + height * (0.62 if steps else 1) - 0.5
    whole = frustum(TOWER - 1.2, TOWER, 0.6) + block(TOWER, TOWER, body, 0.6).translate([0, 0, 0.5])
    if steps:
        whole += block(TOWER * 0.74, TOWER * 0.74, height * 0.89 + FOOT, 0.5)
        whole += block(TOWER * 0.44, TOWER * 0.44, height + FOOT, 0.4)
    return whole


def cells(year, month):
    """Where each day goes, Monday first, and the empty places.

    The days of a sixth week go back to the empty places of the first.
    """
    first, count = calendar.monthrange(year, month)
    where = {day: divmod((first + day - 1) % (COLS * ROWS), COLS) for day in range(1, count + 1)}
    taken = set(where.values())
    return where, [divmod(i, COLS) for i in range(COLS * ROWS) if divmod(i, COLS) not in taken]


def centre(row, col):
    return (col - (COLS - 1) / 2) * PITCH, ((ROWS - 1) / 2 - row) * PITCH


def board(year, month, gap, title):
    """The board and its letters, which lie flush in it.

    One colour if you leave the letters out (they are then engraved), two if you don't.
    """
    x, y, _ = BOARD_SIZE
    where, empty = cells(year, month)
    slots, ink = [], []
    for day, place in where.items():
        cx, cy = centre(*place)
        slots.append(slot(gap).translate([cx, cy, 0]))
        ink.append(text(str(day), 7, INK).translate([cx, cy, FLOOR - INK]))
    runs = [[empty[0]]]  # the name of the month goes to the longest row of empty places
    for before, after in zip(empty, empty[1:], strict=False):
        if before[0] == after[0] and before[1] + 1 == after[1]:
            runs[-1].append(after)
        else:
            runs.append([after])
    cx, cy = centre(*max(runs, key=len)[0])
    name = text(MONTHS[month - 1], 11.4, INK, align="left")
    ink.append(name.translate([cx - TOWER / 2, cy, HEIGHT - INK]))
    front = text(title.replace("{year}", str(year)), 4.6, INK, align="left").rotate([90, 0, 0])
    ink.append(front.translate([-x / 2 + 5, -y / 2 + INK, HEIGHT / 2]))
    letters = m3d.Manifold.batch_boolean(ink, m3d.OpType.Add)
    base = block(x, y, HEIGHT, 2) - m3d.Manifold.batch_boolean(slots, m3d.OpType.Add)
    return base - letters, letters


def strip():
    """Five slots, each a little wider than the last, and two short towers to try in them."""
    x, y = STRIP_SIZE[0], PITCH + 2 * EDGE + 6
    base = block(x, y, HEIGHT, 2)
    for i, gap in enumerate(GAPS):
        cx = (i - (len(GAPS) - 1) / 2) * PITCH
        base -= slot(gap).translate([cx, 3, 0])
        base -= text(f"{gap:g}", 5, INK + 1).translate([cx, -y / 2 + 5.2, HEIGHT - INK])
    sample = frustum(TOWER - 1.2, TOWER, 0.6) + block(TOWER, TOWER, FOOT + 15.5, 0.6).translate([0, 0, 0.5])
    return base + sample.translate([-10, 26, 0]) + sample.translate([10, 26, 0])
