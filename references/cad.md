# Modelling a part in code

You write a short Python script; `cad.py` runs it and saves a closed mesh that stands on the
plate, in millimetres. No generation service, no API key.

```
python3 scripts/cad.py hook.py -o hook.stl
```

## Contents

1. [Before you write code](#before-you-write-code)
2. [Which tool](#which-tool)
3. [Exact parts: build123d](#exact-parts-build123d)
4. [Exact parts without extra packages: manifold3d](#exact-parts-without-extra-packages-manifold3d)
5. [Letters, and several colors in one part](#letters-and-several-colors-in-one-part)
6. [Figures and organic shapes: Blender](#figures-and-organic-shapes-blender)
7. [From a photo](#from-a-photo)
8. [Sizes that print](#sizes-that-print)
9. [When a check sends the part back](#when-a-check-sends-the-part-back)

## Before you write code

Decide these four things first and write them as comments at the top of the script. They decide
whether the print works; the shape alone doesn't.

- **Which way it lies on the plate.** Layers pull apart more easily than they tear, so lay the
  part so that its load runs along the layers. A hook printed on its side is far stronger than
  the same hook standing up, and it needs almost no support.
- **One piece or several.** Split where a part would need supports under something thin, and
  join the pieces with pegs. Returning a dict of named pieces saves one file per piece.
- **The thinnest wall.** At least two print lines (0.84 mm with a 0.4 mm nozzle); 2 mm or more
  where something pulls on it or a support has to come off.
- **Where it is loaded.** Thicken it there and round the inside corner.

Then model it in the position it will be printed in.

## Which tool

| The part | Use | Why |
|---|---|---|
| Brackets, boxes, clips, anything with dimensions | build123d | Exact, fillets and chamfers, writes a STEP file |
| The same, but build123d isn't installed | manifold3d | Comes with this skill; no fillets |
| Figures, animals, organic shapes | Blender (`import bpy`) | Soft shapes, voxel remesh, colours |

build123d is optional and about 300 MB with its CAD kernel. Ask the user before installing it:
`pip install build123d`.

## Exact parts: build123d

An under-desk hook with two countersunk screws, lying on its side so that it needs no supports:

```python
# Lies on its side: layers follow the arm. One piece. 6 mm walls. Loaded at the inside corner.
from build123d import *

WIDTH, WALL = 28, 6
with BuildPart() as made:
    with BuildSketch(Plane.XZ):
        with BuildLine():
            Polyline((-24, 0), (60, 0), (60, -WALL), (WALL, -WALL), (WALL, -40), (50, -40),
                     (50, -30), (56, -30), (56, -46), (0, -46), (0, -WALL), (-24, -WALL), (-24, 0))
        make_face()
        inside = [v for v in vertices() if (v.X, v.Y) in ((WALL, -WALL), (WALL, -40), (0, -WALL))]
        fillet(inside, 5)
    extrude(amount=WIDTH / 2, both=True)
    with Locations(Plane((0, 0, -WALL), x_dir=(1, 0, 0), z_dir=(0, 0, -1))):
        with Locations((-13, 0), (40, 0)):
            CounterSinkHole(radius=2.25, counter_sink_radius=4.4, depth=WALL)
    with Locations((40, 0, -43)):
        Cylinder(radius=5, height=WALL + 1, mode=Mode.SUBTRACT)  # screwdriver access
result = Rot(90, 0, 0) * made.part
```

- `result` can be a part, a sketch-based `BuildPart` context, or a dict of parts.
- Check that a screwdriver can reach every screw. The second one here sits above the lower arm,
  so the arm has an access hole.
- Fillet inside corners that carry load. On the plate use chamfers: a fillet there starts as a
  steep overhang.

## Exact parts without extra packages: manifold3d

A box with a lid that slides into its opening, as two pieces:

```python
# Both print flat, open side up. 2 mm walls. The lid's rim is 0.2 mm smaller on each side.
import manifold3d as m3d

WIDTH, DEPTH, HEIGHT, WALL, GAP, RIM = 60, 40, 30, 2, 0.2, 4


def block(x, y, z):
    return m3d.Manifold.cube([x, y, z], True).translate([0, 0, z / 2])


box = block(WIDTH, DEPTH, HEIGHT)
box -= block(WIDTH - 2 * WALL, DEPTH - 2 * WALL, HEIGHT).translate([0, 0, WALL])
outer = (WIDTH - 2 * (WALL + GAP), DEPTH - 2 * (WALL + GAP))
rim = block(*outer, RIM) - block(outer[0] - 2 * WALL, outer[1] - 2 * WALL, RIM + 1)
lid = block(WIDTH, DEPTH, WALL) + rim.translate([0, 0, WALL])
result = {"box": box, "lid": lid}
```

- Primitives: `Manifold.cube([x, y, z], center)`, `Manifold.cylinder(height, r_low, r_high,
  segments, center)`, `Manifold.sphere(radius, segments)`, and
  `Manifold.extrude(CrossSection([points]), height)` with points counter-clockwise.
- `a + b` joins, `a - b` cuts, `a ^ b` keeps the overlap. `Manifold.batch_hull([a, b])` wraps
  shapes, which is the easy way to a rounded or tapered body.
- Set `segments` for round holes: 48 for screws, 96 for large bores. The default is coarse and
  prints small.
- Make a cutter longer than the wall and let it stick out on both sides.

## Letters, and several colors in one part

A door sign with a flush white room number and an engraved line below it:

```python
# Prints flat, letters up. One object, two filaments. The number lies flush, 0.6 mm deep.
import manifold3d as m3d
from bambu_studio_ai.cad.lettering import text

WIDTH, DEPTH, HEIGHT, INK = 80, 32, 4, 0.6
sign = m3d.Manifold.cube([WIDTH, DEPTH, HEIGHT], True).translate([0, 0, HEIGHT / 2])
number = text("ROOM 408", size=12, depth=INK).translate([0, 5, HEIGHT - INK])
sign -= number                                                             # room for the inlay
sign -= text("PLEASE KNOCK", size=5, depth=1).translate([0, -9, HEIGHT - INK])  # engraved
result = {"sign": sign, "number": number}
colors = {"sign": "#1B2A41", "number": "white"}
```

```
python3 scripts/cad.py sign.py -o sign.3mf
python3 scripts/prepare.py sign.3mf --card card.json --printer A1
```

- **`colors` makes it one object.** It names one color per piece (`#RRGGBB` or a color name), and
  the pieces stay where the code put them. The result is a Bambu Studio project with one filament
  per color; `prepare.py` checks and slices that same file. Without `colors`, a dict still means
  separate parts, one file each.
- Subtract each inlay from the body, as above. Two pieces that fill the same space are reported.
- `text(words, size, depth, font=None, align="center")`: `size` is the height of a capital. The
  letters stand on z = 0, with x = 0 at their middle, start (`"left"`) or end (`"right"`).
- The built-in font has Latin letters and numbers. For others, give `font` a file or the name of
  an installed font, e.g. `font="STHeiti Medium"` for Chinese on a Mac.
- For letters that read from the front of an upright face, `.rotate([90, 0, 0])`.
- An inlay 0.6 mm deep is three layers: deep enough that the color below doesn't show through, and
  few layers mean few filament changes. An inlay on top costs a change on each of its layers.
- build123d has its own `Text`; `colors` works with its parts too.

## Figures and organic shapes: Blender

Build from soft primitives, join them, then remesh, so that the result is one closed solid:

```python
# Stands on its flat base. One piece. Everything at least 3 mm thick. Nothing hangs freely.
import bpy

balls = bpy.data.metaballs.new("snowman")
balls.resolution = 0.8
body = bpy.data.objects.new("snowman", balls)
bpy.context.collection.objects.link(body)
for height, radius in ((12, 17), (30, 13), (44, 10)):
    ball = balls.elements.new()
    ball.co, ball.radius = (0, 0, height), radius
bpy.ops.mesh.primitive_cylinder_add(radius=14, depth=4, location=(0, 0, 2))
```

- One unit is one millimetre. Every visible object is joined into the part, with its modifiers
  applied; hide helper objects from render.
- Give each object a material with a base colour, and `cad.py` also saves a coloured GLB for
  multi-colour printing ([multicolor.md](multicolor.md)).
- Metaballs need overlap to merge. If the result has loose pieces, move them together.
- A voxel remesh (`REMESH` modifier, `mode = "VOXEL"`, `voxel_size` 0.4) closes a model made of
  intersecting parts. It also rounds edges.
- Cut a flat base: a rounded underside only touches the plate at a point.
- Design against supports: arms against the body, a chin that slopes, ears that lean less than
  45 degrees.

## From a photo

You look at the photo and write the model yourself; no image leaves the computer except to you.
This works for objects made of plain shapes and for stylised figures, not for a likeness. It has
not been measured on real photos yet, so tell the user it is experimental.

1. Ask for one real dimension, and for a second photo from the side if the depth isn't visible.
2. Write down the proportions you read from the photo before modelling: width to height, where
   each part starts and ends as a share of the height.
3. Build the large shapes first, render (`preview.py`), and compare side by side.
4. Run `verify.py model.stl --photo photo.png`: it overlays both outlines and shows where they
   differ. Correct the largest difference first; two or three rounds are usually enough.
5. Show the user the overlay and a render. Only they can say whether it looks right.

For an exact copy of a real object, a video or photos from all around are better:
[scan.md](scan.md).

## Sizes that print

| Holes for | Clearance hole | Heat-set insert hole |
|---|---|---|
| M2 | 2.4 | 3.2 |
| M2.5 | 2.9 | 3.8 |
| M3 | 3.4 | 4.0 |
| M4 | 4.5 | 5.6 |
| M5 | 5.5 | 6.4 |

| Fit between two parts | Gap on each side |
|---|---|
| Press fit, stays together | 0.1 mm |
| Slides in and out | 0.2 mm |
| Moves freely | 0.3 mm |

- Overhangs up to about 45 degrees and bridges up to about 10 mm print without supports.
- A hole that runs sideways sags at the top: give it a teardrop shape or a flat top.
- Engraved text: at least 0.5 mm deep, strokes at least 1 mm wide. With the
  built-in font that means capitals of 6 mm or more; from about 4 mm they are still readable.
- Snap-fit arms bend within the layers, so print them lying down.

These are common starting values, not measurements from this project. For a fit that matters,
print a small test piece first.

## When a check sends the part back

| The check says | Change in the code |
|---|---|
| Not a closed solid | Something has no thickness or only touches: make shapes overlap by 0.1 mm or more |
| Several pieces that don't touch | A transform put a piece in the wrong place, or a cut went through |
| Too much thin surface | Thicken it; don't scale the part, its size was asked for |
| A hole is missing | The cutter didn't reach: check its position and length |
| A support would break the part | Thicken what the support holds, lean it so it needs no support, or split the part there |
| Doesn't fit the plate | Split it with pegs, or ask the user for a smaller size |
