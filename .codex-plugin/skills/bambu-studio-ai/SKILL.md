---
name: bambu-studio-ai
description: >-
  First discover the local Bambu Studio CLI with scripts/doctor.py --json. Slice offline, show
  the interactive HTML plate preview, then open in Studio on request. Finds models online (MakerWorld,
  Printables), or models them in code from a description, a photo or a 360-degree video, with no
  generation API. Compares the result with what was asked for, checks that it can be printed, picks
  orientation and supports, calculates whether the part survives having its supports removed (3D risk
  map), and writes a file that opens in Bambu Studio already sliced. Also multi-color (AMS), previews,
  printer status and print progress. Use this whenever the user wants to 3D print something, design or
  model an object for printing, work with STL/3MF/OBJ/GLB files for a printer, check on a Bambu Lab
  printer (A1, A1 Mini, A2L, P1S, P2S, X1C, X1E, X2D, H2C, H2S, H2D, H2D Pro), or asks about AMS
  filament, supports, slicing or print progress, even if they don't say "Bambu".
---

# Bambu Studio AI

Codex loads plugin skills only from a subfolder, so this file just points to the real one.

**Read `../../../SKILL.md` now** (relative to this file: the root of the plugin) and follow it. Its
`scripts/` and `references/` paths are relative to that root folder.

Start with the root’s `scripts/doctor.py --json` from the project directory. Show the local HTML
preview before offering to open Studio. Only the user can start printing.
