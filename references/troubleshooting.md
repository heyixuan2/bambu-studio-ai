# Troubleshooting

Start with `python3 scripts/doctor.py`. It checks packages, Blender, Bambu Studio (the app, its
command line and its printer profiles) and where the config is being read from.

## Setup and connection

| Problem | Fix |
|---|---|
| `Printer not configured: missing …` | `configure.py show`, then set whatever is missing (see [setup](setup.md#2-printer-status-optional)) |
| `no report from … within 20 s` | Printer on? Same network as this computer? Correct IP (it can change after a router restart; check Settings → Network)? Correct serial number? |
| `printer refused the connection: Not authorized` | Wrong LAN access code. Read it again on the printer (Settings → Network); it changes if the user refreshed it |
| Commands run in a sandbox can't reach the printer | The agent's sandbox may block local network access. Ask the user to allow it, or to run the command themselves |
| `bambu.py print` / `pause` / `snapshot` … "was removed" | Printer control was removed in v3.0 (it needs LAN Only + Developer Mode). Open the file in Bambu Studio and print from there; pause from the printer or Bambu Handy |
| Config ignored after updating the skill | v1.x kept config inside the skill folder. Run `configure.py migrate` |
| `ModuleNotFoundError` | The script ran with a Python that doesn't have `requirements.txt` installed. Use that interpreter, or install into it |

## Models

| Problem | Fix |
|---|---|
| `cad.py`: "isn't a closed solid" | Two shapes only touch, or a face is missing. Let shapes overlap by at least 0.1 mm before joining them; in Blender add a voxel remesh |
| `cad.py`: a package is missing | `build123d` is optional: ask the user before `pip install build123d`, or write the part with `manifold3d` |
| `prepare.py` says no | It names the reason and the place. What to change: [risk.md](risk.md#when-it-says-no) |
| `prepare.py` takes more than five minutes | Large parts with many supports. `--orientations 1` tries only the modelled one |
| `scan.py`: no usable model | Usually too few or blurred pictures, or a shiny or plain object: [scan.md](scan.md#what-comes-out-wrong) |
| Model far too small or large | Pass `--height` to `analyze.py`. It only converts units on clear evidence (a 3MF's declared unit, `--unit`, or a model under 0.5 units read as metres) and otherwise reports what it assumed |
| A downloaded model lies on its side | `analyze.py --orient` |
| Holes, non-manifold edges, flipped normals in a download | `analyze.py` fixes small defects by default and `--repair` does more. Install `pymeshlab` for heavier repair |
| "68 bodies" reported | Usually harmless topology. Check the preview, and use `analyze.py --keep-main` only if pieces are visibly loose; it refuses when no body clearly dominates |
| `generate.py` or `parametric.py` not found | Removed in v4.0. Write the part in code: [cad.md](cad.md) |
| Preview is slow the first time | The first Blender GPU render on a machine compiles its kernels once (about 2 minutes). Use `--cpu`, or `--renderer software` for a quick check |

## Bambu Studio

| Problem | Fix |
|---|---|
| `Bambu Studio not found` | Install it from bambulab.com/en/download/studio. On Linux, AppImage or Flatpak (`com.bambulab.BambuStudio`) are detected; otherwise open the file manually |
| Colorize stops with "colours lost" | Use the `--colors` list in the message, raise `--max-colors`, or import the GLB into Bambu Studio 2.7+ directly (see [multicolor](multicolor.md)) |

## Slicing (`slice.py`)

`slice.py` runs Bambu Studio's own command line with Bambu Studio's own printer profiles, so the
sliced 3MF keeps the printer's start sequence (bed levelling, vibration compensation, AMS loading)
unchanged. Verified with Bambu Studio 02.07.01.62 on macOS; the Windows and Linux paths are
untested.

| Problem | Fix |
|---|---|
| `No printer given and none configured` | Pass `--printer P1S` (or any model `slice.py --help` lists), or `configure.py set model P1S` |
| `Bambu Studio not found` | Install Bambu Studio 02.05.02 or newer and start it once. On Linux, or for an unusual install, set `BAMBU_STUDIO_CLI` to the executable and `BAMBU_STUDIO_PROFILES` to the folder that holds `BBL.json` |
| Crashes or prints nothing | Bambu Studio 02.05.00–02.05.01 crashed in command-line mode; update. On Windows the command line may print nothing (bambulab/BambuStudio#9802, open): slice in the app instead |
| `can't read STEP files` | The command line reads STL, 3MF, OBJ, AMF, PLY, glTF/GLB and FBX. Export one of those, or open the STEP with `bambu.py open` and slice in the app |
| `No … process profile` / `No … filament profile` / `no … nozzle profile` | The message lists what exists for that printer. `slice.py --list-profiles --printer P1S` shows nozzles, quality presets, layer heights and materials |
| `Filaments are not compatible with the plate type` | That filament can't print on the printer's default plate (Textured PEI). Pick the plate and slice in the app |
| Estimate looks long for a small part | It includes Bambu's start sequence (heating, bed levelling, purge: several minutes), like the "total estimated time" Bambu Studio shows |

## Known limitations

| Feature | Status |
|---|---|
| Multi-color (colorize) | Writes a painted Bambu Studio project on the A1 0.4 mm profiles; pick another printer in Bambu Studio and the paint stays. Checked on Bambu Studio 02.07.01.62: it opens in the app with every filament listed and slices with colour changes (`slice.py` or the app). Colour boundaries that run up the side of a model change filament on every layer, so check the time and purge estimate |
| Strength and support removal | Compares designs; not a load rating. Not checked against real prints yet ([risk.md](risk.md#how-sure-the-numbers-are)) |
| Choosing orientation and supports | One part, one filament, one plate at a time. Dedicated support filament and painted supports are not tried |
| Modelling from a photo | Experimental; not measured on real photos |
| Scanning | Experimental, Mac only; tried on rendered pictures, not on real video |
| CLI slicing | Bambu Studio's command line with its own profiles. Needs Bambu Studio installed; verified on macOS, the Windows and Linux paths are untested |
| Printer control | Not included: status is read-only. Start prints from Bambu Studio; pause and cancel on the printer or in Bambu Handy |
| Camera | Not included: the camera stream needs LAN-only settings this skill doesn't ask for. Use Bambu Handy |
| Desktop notifications | macOS and Linux (`notify-send`). Windows prints to the console only |
