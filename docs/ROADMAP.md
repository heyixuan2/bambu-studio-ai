# Roadmap

**Goal:** a print on a Bambu Lab printer that works the first time.

The skill is for one ecosystem (Bambu Lab printers, Bambu Studio) and one outcome (a file the user
opens and prints). Every feature has to answer yes to one question: does it raise the share of prints
that work the first time? The plan for v3 is in the
[v3.0.0 tag](https://github.com/heyixuan2/bambu-studio-ai/blob/v3.0.0/docs/ROADMAP.md).

## What v4 does

1. **Print card.** Size, holes, walls and use are written down first; every later check compares with it.
2. **Get the model.** Search, or the agent writes CAD or Blender code itself, from words or a photo; or a
   scan from video on a Mac. No generation API.
3. **Prepare.** Compare with the card, check that it can be printed, slice several orientations and support
   types, calculate whether taking the supports off breaks the part, and keep the best.
4. **Hand over.** A file that opens in Bambu Studio already sliced, an editable project, and a 3D page that
   shows where the part is weak.
5. **Learn.** A test piece measures how hard supports stick; results of real prints are kept locally.

## Not verified yet

These are open because they need a printer or a person, not more code:

| What | How it gets settled |
|---|---|
| Sending a print-ready file to a printer | Print one |
| How hard supports stick | Print the test piece with PLA Basic, then other filaments |
| Whether the support verdict is right | 20 to 30 recorded prints (`results.py`) |
| Modelling from a photo | A real photo with a known dimension, compared by outline |
| Scanning from video | A real video of an object that was measured |
| Bambu Studio 2.8 and newer | Developed with 2.7; run `pytest -m slicer` with the current version |

## Next

- **Support for PLA / PETG** as the interface between support and part, chosen when the calculation says a
  thin place would break.
- **Painted supports:** block them on places that break, force them where needed.
- **Splitting a part** with pegs, proposed by the tool instead of only by the guide.
- **Twisting and prying**, not only pulling, when a support is taken off.
- **H3C and P3C** in the printer data.
- **Several parts on one plate**, several filaments in `prepare.py`.

## Not planned

Other printer brands, renders and game assets, starting prints remotely (it needs Developer Mode, which
turns off Bambu Handy and the cloud), and wrappers around paid generation services.
