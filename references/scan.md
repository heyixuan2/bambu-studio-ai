# Copying a real object from video or photos

Experimental, and only on a Mac. `scan.py` uses macOS's own photogrammetry: nothing is uploaded
and there is no API key. On Windows and Linux, let the user export an STL or OBJ from a scanning
app on their phone, then continue with `analyze.py`.

```
python3 scripts/scan.py walkaround.mov --height 82 -o figure.stl
python3 scripts/scan.py photos/ --height 82 -o figure.stl
```

`--height` is the real height in mm of the object as it stands in the pictures. Ask the user to
measure it; pictures alone don't show size. The first run compiles a small helper and needs
Apple's command line tools (`xcode-select --install`).

## How to film

Tell the user this before they start:

1. Put the object on a table with a pattern on it, such as a newspaper. The pattern is what the
   software holds on to.
2. Use soft, even light. No flash, no hard shadows, nothing moving in the background.
3. Leave the object where it is and walk around it. Don't turn the object.
4. Make two slow rounds, one level with the object and one looking down at about 45 degrees, in
   60 to 90 seconds. Keep the whole object in the picture and in focus.
5. For photos: 40 to 80, each overlapping the last by about two thirds.

## What comes out wrong

| Object | What happens | What helps |
|---|---|---|
| Shiny, transparent or mirrored | Holes and dents | Matt it with dry shampoo or chalk spray, if the owner agrees |
| One plain colour | Lumps, sides missing | Stick small bits of patterned tape on it |
| Thin wires, leaves, hair | Missing or melted together | Model those in code instead |
| Underside | Never seen; closed flat | Model it, or scan it upside down as well |

On rendered test pictures of a 60 mm figure the surface was typically 0.3 mm off with a pattern on
it and 0.6 mm without. Real video is worse. Don't use a scan for parts that must fit; measure those
and model them ([cad.md](cad.md)).

## Afterwards

1. Render it (`preview.py`) and show it next to a photo. Only the user can say whether it is right.
2. If the table is still in the model, try again with `--isolate`.
3. Continue with `prepare.py` like any other model. A scan often needs a thicker neck, tail or ear
   before it survives having its supports removed.

Scanning something doesn't give the right to copy it. If the object is someone else's design,
say so before the user shares or sells prints.
