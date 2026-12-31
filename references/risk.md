# Will it print, and will it survive the supports

`prepare.py` answers this for every model. This page explains what it does, what its numbers mean,
and what to do when it says no.

## Contents

1. [What prepare.py checks](#what-preparepy-checks)
2. [Reading the 3D page](#reading-the-3d-page)
3. [When it says no](#when-it-says-no)
4. [How sure the numbers are](#how-sure-the-numbers-are)
5. [Measuring how hard supports stick](#measuring-how-hard-supports-stick)
6. [Recording real prints](#recording-real-prints)

## What prepare.py checks

In this order; the first "no" stops it, and no print file is written:

| Check | Says no when |
|---|---|
| Print card (`--card`) | A size, hole, wall or number of pieces differs from what was asked for |
| Closed solid | The mesh has holes or faces that point the wrong way |
| Thickness | More than 5 % of the surface is thinner than two print lines |
| Fit | It doesn't fit the printer in any orientation |
| Slicing | Bambu Studio refuses to slice it |
| Supports | In every way of printing it that was tried, taking the supports off breaks the part |

It slices up to three orientations (`--orientations 1` to `6`) with tree and with normal supports.
The best one is the first of these whose supports come off safely, tried from the least support
material to the most; the orientation it was modelled in wins a tie. Settings the user gave
(`--set enable_support=0`) are kept. A 3MF project keeps its orientation.

A low score is never averaged away: one "no" is enough. `analyze.py` still gives a 0 to 10 score,
which is for comparing two versions of a part.

## Reading the 3D page

`<name>_risk.html` is one file that opens in any browser, offline. Drag to turn it.

- **Taking supports off:** the real supports from Bambu Studio's G-code, line by line. Red ones break the
  part when pulled, orange ones are close, blue ones come off.
- **Slider:** how hard supports stick. Move it to see which supports become a problem.
- **Where it breaks:** the redder, the less push with a fingertip breaks it there.

`risk.py cat_sliced.3mf` makes the page for any sliced file with one part on one plate.

## When it says no

Change the model, not the check. In order of how well it works:

1. **Thicken the place it names.** Strength grows with the square of the thickness: 1.2 to 2.4 mm is
   four times as strong.
2. **Make supports unnecessary there.** Lean it less than 45 degrees, or add a slope under it that
   stays on.
3. **Split the part** so that the thin piece lies flat on the plate, and join it with pegs.
4. **Turn it** and model it in that position, if one side can carry the marks supports leave.

"Peeled slowly from one end they might come off" means that patience can save it. Offer that only if
the user can't change the model.

Changing the support type alone rarely helps: tree supports use less material but hold the same thin
places.

## How sure the numbers are

- **Good for comparing** two versions or two orientations of a part. **Not a load rating.** Never tell
  the user that a hook or a bracket will hold a given weight because of them.
- The part is treated as solid plastic, held at its base. Thin infill makes it weaker than shown.
- Strengths come from Bambu Lab's data sheets, across the layers, where a print is weakest. For a
  filament without a sheet here, the weakest known one of its type stands in, and the output says so.
- Against beam formulas the calculation is within about 12 % on upright 2 mm walls and
  20 % on 1.2 mm ones. For tilted 1.2 mm walls it reads up to 28 % too low in the coarser grid that large
  parts need.
- **How hard supports stick isn't published anywhere we found.** Until it is measured, 0.1 to 1 MPa is
  assumed. A part that breaks even at 0.1 is a "no"; one that breaks somewhere in between is a
  warning.
- Only pulling straight off is calculated, not twisting or cutting.

## Measuring how hard supports stick

A 35-minute, 14 g print replaces that assumption for one filament on the user's printer. Offer it
once, when a warning depends on it:

```
python3 scripts/calibrate.py make --printer A1
python3 scripts/calibrate.py record --broke 1,2
python3 scripts/calibrate.py show
```

The piece has four blades, marked with one to four dots. The user pulls the support off each one, in
one go, and says which blades broke. `risk.py` and `prepare.py` then use the measured range.

## Recording real prints

After a print, ask three things: did it finish and look right, how did the supports come off, and did
anything break, and where. Then save the answers:

```
python3 scripts/results.py add cat_sliced.gcode.3mf --printed yes --supports easy
python3 scripts/results.py show
```

They stay on this computer, in `~/.bambu-studio-ai/prints.json`. `show` gives the share of prints that
worked the first time and lists predictions that were wrong.

## Multi-piece plates

Prepare checks connected solids after combining touching filament volumes. It accepts a
multi-piece plate only from a trial without supports. If supports are needed, prepare the
pieces separately. The self-contained `preview_file` shows the actual plate meshes and XY centres.
The model view uses project colours. The risk view flags whole pieces, with adhesion
markers at the base of slender or small objects. It cannot locate local stresses.
JSON `risk.parts` gives XY bounds, sampled
walls, small footprints and tall, slender pieces. `checked` and `expected` describe geometry
coverage. `strength_verified: false` means that individual loads and joints are unverified.
Inspect the warnings even on exit 0.

A piece more than three times as high as its narrower side can come loose, and one loose piece can
ruin the whole plate. If the model has one, prepare slices with `brim_type=outer_only` and a 5 mm
brim, unless you set `brim_type` yourself. Bambu Studio's `auto_brim` isn't enough: on a real plate
of 92 towers in one object it added no brim to any of them. `risk.without_brim` lists
slender pieces whose brim is missing from the first layer of the G-code. Fix those before printing.

For reusable upright packing see `bambu_studio_ai.prepare.batch.pack` and the
[quarter example](../examples/token-city/README.md). Supply unique Piece names, fixed XYZ
sizes in mm, a rectangular bed inside the common tool reach, a positive separation and an
optional reserved tower rectangle. The packer returns centred plates and never resizes pieces.
Run prepare for each plate with `--layout plan.json`. Its JSON has `gap` in mm, `tower` (boolean)
and `parts`, one entry per physical item with `name,width,depth,height,x,y`. XY is the lower
left in printer coordinates. Pair this with a card containing the expected body count and
size. Prepare checks the actual exported solids and Studio's tower bounds against this plan.
