# Multi-Color (AMS) Workflow

`colorize` turns a textured model (GLB, glTF or OBJ) into a **Bambu Studio project 3MF whose
triangles are already painted** with up to 8 filaments. Open it and the filament list already
holds one filament per colour; you only map them to AMS slots. Pure Python, no Blender.

**If you model the part in code, you don't need `colorize`.** Name the colors in the script
(`colors = {"sign": "#1B2A41", "letters": "white"}`) and `cad.py` writes one object with a filament
per part, which `prepare.py` checks and slices: see
[cad.md](cad.md#letters-and-several-colors-in-one-part). `colorize` is for models whose colour is
painted on: Blender materials and textured downloads.

## Two ways to get colour into Bambu Studio

| | `colorize` → project 3MF | Textured GLB straight into Bambu Studio 2.7+ |
|---|---|---|
| Who picks the colours | The script (or you, with `--colors`), before Bambu Studio opens | Bambu Studio, when it converts the texture to paint on import |
| What you can show the user first | Palette, share per colour, nearest Bambu filament, preview PNG | Nothing until it is open in Bambu Studio |
| Colour boundaries | Per triangle: as fine as the mesh | Bambu Studio's own conversion |
| Works for | GLB, glTF, OBJ with a base-colour texture, material colours or vertex colours | GLB with a texture |

Use `colorize` by default: the agent can report the colours, limit them to the user's AMS and
hand over a file that is ready to slice. Use the GLB directly when the user wants to pick colours
interactively in Bambu Studio, or when `colorize` stops with "colours lost" (texture detail finer
than the mesh) and the user wants to keep that detail.

## Steps

1. **Size only.** Ask how tall it should be. Don't ask the user to pick colours: they come from
   the texture. Colour limits the user volunteers ("only 3 colours", "I have white, black and
   red loaded") become `--max-colors 3` or `--colors "#FFFFFF,#161616,#C12E1F"`.
2. **Get a coloured GLB.** `cad.py` writes one next to the mesh when a **Blender** script gives its
   objects materials (build123d and manifold3d parts come out in one colour); a textured download
   works too:
   ```
   python3 scripts/cad.py mushroom.py -o mushroom.stl      # also writes mushroom.glb
   ```
   Run `prepare.py` on the STL first, so that the shape is known to print. The project from step 3
   can go through `prepare.py` as well; it then keeps the orientation it was modelled in.
3. **Colorize**:
   ```
   python3 scripts/colorize mushroom.glb --height 70 --json
   ```
   Writes `mushroom_multicolor.3mf` and `mushroom_multicolor_preview.png` next to the input. With
   `--json`, stdout is one object: `output_file`, `preview_file`, `size_mm`, `metric`
   (`CIEDE2000`), `warnings`, and `colors`: for each filament its `hex`, `area_pct` and
   `suggested_filament` (`line`, `name`, `hex`, `delta_e`). Take paths from there.
4. **Check** with `python3 scripts/analyze.py mushroom_multicolor.3mf` for the report only. Its
   repaired or re-oriented copies don't keep the paint, so fix problems on the GLB and colorize
   again.
5. **Send one consolidated report** (template below) with the preview and wait for the answer.
   If they want changes, re-run colorize with adjusted options and report again.
6. **Slice it for the user's printer** with `python3 scripts/prepare.py mushroom_multicolor.3mf
   --printer P1S`, which also reports grams per filament and, on a printer with two nozzles, which
   side each filament goes to. Or **open** it as it is:
   `python3 scripts/bambu.py open mushroom_multicolor.3mf` (see
   [importing](#importing-into-bambu-studio)).

## Report template

> ## 🎨 [Model name]: multi-color preview
>
> [preview PNG]
>
> | # | Colour | Share | Nearest Bambu filament | ΔE |
> |---|--------|-------|------------------------|----|
> | 1 | #F4D03F | 58% | PLA Basic Yellow | 3.2 |
> | 2 | #7A4A1E | 22% | PLA Basic Brown | 5.1 |
> | … | | | | |
>
> **N filaments.** How would you like to proceed?
> - Fewer colours: I'll re-run with fewer (e.g. 3)
> - Use the filaments you have loaded: tell me their colours
> - Looks good: I'll open it in Bambu Studio

ΔE is CIEDE2000 between the detected colour and the catalogue colour: under about 3 looks the
same, above about 10 the print will visibly differ, so say so.

## Options

| Option | Default | Effect |
|---|---|---|
| `--max-colors N` | 4 | Most filaments to use, 1–8 (AMS and AMS lite hold 4 each) |
| `--colors "#hex,…"` | | Use exactly these filaments, in this order, instead of detecting colours |
| `--min-area F` | 0.002 | Smallest share of the surface that gets its own filament (0.002 = 0.2 %) |
| `--height MM` | keep | Scale uniformly to this height (Z) |
| `--smooth N` | 1 | Speckle-removal passes over the mesh; 0 turns it off |
| `--format obj` | `3mf` | Vertex-colour OBJ instead of a project (Bambu Studio then asks you to map colours) |
| `-o FILE` | `<input>_multicolor.3mf` | Output path; a `.obj` suffix implies `--format obj` |
| `--json` | | One JSON object on stdout |

Common requests:
- "Too many colours" → `--max-colors 3`
- "The eyes disappeared" → `--min-area 0.0005`
- "Use what's in my AMS" → read the tray colours with `python3 scripts/bambu.py ams --json`, then
  `--colors` with those hex values
- "Spots of the wrong colour" → `--smooth 2`

Exit codes: `0` done · `1` failed (no texture or colours in the model, a colour would be lost,
unreadable file, write error) · `2` bad arguments or file not found. When a colour would be lost,
the message names it and gives the `--colors` list without it.

## How it works

Each triangle's colour is read from its own material's base-colour texture (times
`baseColorFactor` and vertex colours), at several points spread over the triangle; transparent
texels and texture space no triangle uses are ignored. A palette is picked in CIELAB: similar
shades (CIEDE2000 under 10) merge, colours under `--min-area` join their nearest neighbour, and a
small but distinct feature such as eyes keeps its own filament. Each triangle gets the filament
covering most of it, and isolated specks take their neighbours' colour. The model is converted to
Z-up millimetres and centred on the plate.

## Importing into Bambu Studio

1. Open the `.3mf` as a project (double-click it, File → Open Project, or
   `python3 scripts/bambu.py open mushroom_multicolor.3mf`). It is a Bambu Studio project, so the
   plate shows the model already coloured and the filament list shows one filament per colour.
2. The project uses the Bambu Lab A1 0.4 mm profiles with Bambu PLA Basic. For another printer,
   pick it in the printer list: the filaments and the paint stay. On an A1 mini, press Arrange (A)
   afterwards, because the model sits at the centre of the larger A1 plate.
3. Map the filaments to AMS slots: set each filament's type and colour to what is loaded, or map
   them in the send dialog when printing. The paint follows the filament number, so filament 1
   stays filament 1 whatever spool it maps to.
4. Slice and check the preview: every colour should appear, with a prime tower. The tower sits
   at the back left and the model at the centre, so a model over about 140 mm across can overlap
   it ("G-code conflicts" / "path conflicts with WipeTower"): press Arrange (A) or drag the tower.

A `--format obj` file goes through Bambu Studio's colour-mapping dialog on import instead: choose a
filament for each colour there.

## Independent presets and H2D grouping

For a skill-generated 3MF, list the preset for **every project index** after the model name.
Duplicate colours are allowed. Without this list, the usual single `--material` or default
applies to all colours. Both prepare and slice accept the same ordered list.

```bash
python3 scripts/slice.py city.3mf --printer H2D --filaments "PLA Matte" "PLA Tough+" "Generic PLA" --nozzle-map 1,2,2 --tower-xy 191 273 --print-ready --json
python3 scripts/prepare.py city.3mf --printer H2D --filaments "PLA Matte" "PLA Tough+" "Generic PLA" --nozzle-map 1,2,2 --tower-xy 191 273 --ams-snapshot trays.json --json
```

Here the palette order is yellow, white, grey. H2D extruders 1 and 2 mean left and right.
They are independent of G-code tool numbers and physical tray labels. Only use these tower
coordinates when that corner is clear. Manual grouping uses a first Studio pass for the target
machine's native settings. A fresh slice must agree with the request in the plate maps, actual
filament groups, G-code configuration and exported files. Studio's G-code is never rewritten.
A missing or conflicting explicit route fails the slice. JSON adds `filament_profiles` in order
and `nozzles` keyed by 1-based project index.

Prepare is offline by default. Pass `--ams` to request read-only MQTT after successful preparation,
or use a redacted snapshot containing only the print report, for example:

```json
{"ams":{"ams":[
  {"id":"128","side":"left","tray":[{"id":"0","tray_type":"PLA","tray_info_idx":"GFA01","tray_color":"F7D959FF"}]},
  {"id":"0","side":"right","tray":[
    {"id":"1","tray_type":"PLA","tray_info_idx":"GFL99","tray_color":"898989FF","remain":8},
    {"id":"3","tray_type":"PLA","tray_info_idx":"GFA10","tray_color":"FFFFFFFF"}
  ]}
]}}
```

Use `side` only for known plumbing and `remaining_g` only for known net weight. Standard
slot IDs are zero based. In this example HT-A, A4 and A2 are the respective candidates.
A different PLA product such as Wood is not a substitute. Review `ams` messages for missing
data, conflicting routes, duplicate matches and low stock. Percentages alone cannot prove
there are enough grams. If the printer is unconfigured or its report omits routing, confirm
manually. File readiness never confirms the printer is loaded or a print has started.

Add `--open project` or `--open print` to prepare only when requested. A launch failure returns
1 and reports the saved files and error. No command here submits a job.
