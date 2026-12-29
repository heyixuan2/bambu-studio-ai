# Tools

[中文](TOOLS.zh-CN.md)

The skill is a set of plain Python tools plus [SKILL.md](../SKILL.md), which tells the agent when to use
each one and where to stop and ask you.

| Capability | Tool | Details |
|---|---|---|
| Model search | `search.py` | MakerWorld and Printables in parallel, with downloads, likes and licence |
| Modelling | `cad.py` | Runs the agent's build123d, manifold3d, trimesh or Blender code, in millimetres, and saves only a closed shape |
| Scanning | `scan.py` | Video or photos of an object → model at its real height (Mac only, experimental) |
| **Preparing** | `prepare.py` | Compares with what was asked for, slices orientations × support types, calculates support removal, keeps the best, writes the print-ready file |
| Comparing | `verify.py` | Size, round holes, bodies and walls against the print card; outline against a photo |
| Risk map | `risk.py` | 3D page: which supports break the part, where a push breaks it |
| Learning | `calibrate.py`, `results.py` | Test piece for how hard supports stick; how your prints went, kept locally |
| Printability | `analyze.py` | Seven checks with a published score, tiered repair, auto-orientation, reported unit assumptions |
| Multi-color | `colorize` | Texture → painted Bambu Studio project, up to 8 AMS colors, nearest Bambu filament by CIEDE2000 |
| Preview | `preview.py` | PNG and 360° turntable GIF via Blender, Bambu Studio or a built-in renderer; size check |
| Slicing | `slice.py` | The same print settings without the choosing: layer height, walls, infill, supports, plate ([settings](../references/print-settings.md)) |
| Printer | `bambu.py` | Status, progress and AMS filaments (read-only), open in Bambu Studio |
| Monitoring | `monitor.py` | Waits for the print to start, progress reports, pause / error / HMS / stall alerts |
| Setup | `configure.py`, `doctor.py` | Settings and secrets without editing JSON, dependency diagnostics |

## Optional programs

| Tool | Unlocks | Install |
|---|---|---|
| [Bambu Studio](https://bambulab.com/en/download/studio) | **Needed for `prepare.py`**: slicing, supports, the risk map, printing | macOS `brew install --cask bambu-studio` · Windows/Linux installer, AppImage or Flatpak |
| [Blender 4+](https://www.blender.org/download/) | Figures and organic shapes; nicer previews and turntable GIFs | macOS `brew install --cask blender` · Linux `snap install blender --classic` · Windows installer |
| Xcode command line tools (Mac) | Scanning from video or photos | `xcode-select --install` |
| [build123d](https://build123d.readthedocs.io) | Exact CAD with fillets, and STEP files | `pip install build123d` |
| `pymeshlab` | Heavier mesh repair | `pip install pymeshlab` |

## Without an agent

Every tool is a normal command with `--help`:

```bash
python3 scripts/search.py "vase" --limit 3
python3 scripts/cad.py hook.py -o hook.stl                     # runs modelling code, checks the shape
python3 scripts/prepare.py hook.stl --printer A1 --material "PLA Basic"
python3 scripts/preview.py hook.stl --views turntable
python3 scripts/bambu.py open hook_sliced.gcode.3mf            # opens already sliced
python3 scripts/results.py add hook_sliced.gcode.3mf --printed yes --supports easy
python3 scripts/monitor.py --wait-start 30 --interval 300
```

## Where files go

| What | Where | Override |
|---|---|---|
| Settings, secrets, print results | `~/.bambu-studio-ai/` | `BAMBU_STUDIO_AI_HOME` |
| Monitor logs | `./bambu-output/` in your working directory | `BAMBU_OUTPUT_DIR` |
