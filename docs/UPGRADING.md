# Upgrading

[中文](UPGRADING.zh-CN.md)

## Upgrading from v3

- **Generation services are gone.** `generate.py` and its Meshy, Tripo and Rodin providers were removed;
  the agent models in code instead. Download open tasks before you update. Stored API keys are
  ignored, and `configure.py show` lists them so that you can delete them.
- **`parametric.py` is gone.** The agent writes build123d or manifold3d code and runs it with `cad.py`.
- **`prepare.py` is the new main command.** `analyze.py`, `slice.py`, `colorize` and `preview.py` work as before.
- To stay on v3, install from the [`v3` branch](https://github.com/heyixuan2/bambu-studio-ai/tree/v3): `npx skills add heyixuan2/bambu-studio-ai#v3`.

## Upgrading from v2

Run `python3 -m pip install -r requirements.txt` again, because the dependencies changed. Removed
options tell you what replaced them:

- **Printer control and cloud login are gone.** Print, pause and cancel in Bambu Studio or Bambu
  Handy. `bambu.py` keeps `status`, `ams`, `info` and `open`, and `monitor.py` only alerts.
- **Slicing** uses Bambu Studio instead of OrcaSlicer, and `--filament` is now `--material`.
- **Search** covers MakerWorld and Printables, and `--limit` is the total, not per site.
- **`colorize`** writes a painted Bambu Studio project and no longer needs Blender.

## Upgrading from v1.x (OpenClaw)

- Since v2 this is a standard Agent Skill. The OpenClaw-only install metadata is gone, so install Python
  dependencies with `pip install -r requirements.txt`. OpenClaw still loads the skill.
- Settings moved from the skill folder to `~/.bambu-studio-ai/`. Old files are still read, and
  `python3 scripts/configure.py migrate` moves them.
- Outputs moved from `<skill>/output/` to `./bambu-output/`.
- Python 3.10+ is required.
