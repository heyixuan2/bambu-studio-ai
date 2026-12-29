<a id="top"></a>
<img src="docs/assets/readme-header.svg" width="100%" alt="Bambu Lab AI">

<div align="center">

<img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=600&size=19&duration=2800&pause=900&color=00AE42&center=true&vCenter=true&repeat=true&width=780&height=42&lines=%E2%80%9CPrint+me+a+cute+cat+figurine%2C+about+6+cm+tall%E2%80%9D;%E2%80%9CDesign+a+wall+bracket+for+a+32+mm+pipe+with+two+M4+holes%E2%80%9D;%E2%80%9CWill+this+break+when+I+take+the+supports+off%3F%E2%80%9D;%E2%80%9CIs+my+print+done%3F+What%27s+loaded+in+the+AMS%3F%E2%80%9D" alt="Example prompts">

<sub>Repository name: <b>Bambu Studio AI</b> (<code>bambu-studio-ai</code>) · <a href="README.zh-CN.md">中文说明</a></sub>

<br><br>

[![Featured by Bambu Lab](https://img.shields.io/badge/Featured_by_Bambu_Lab-Skill_Showcase_2026-00AE42?style=for-the-badge&labelColor=060E1B)](https://xhslink.cn/o/6JZRUdwvZdC)
[![Agent Skills](https://img.shields.io/badge/Agent_Skills-SKILL.md-00AE42?style=for-the-badge&logo=markdown&logoColor=white&labelColor=060E1B)](https://agentskills.io)
[![Release](https://img.shields.io/github/v/release/heyixuan2/bambu-studio-ai?include_prereleases&style=for-the-badge&label=release&labelColor=060E1B&color=00AE42)](https://github.com/heyixuan2/bambu-studio-ai/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/heyixuan2/bambu-studio-ai/ci.yml?style=for-the-badge&label=CI&labelColor=060E1B&color=00AE42)](https://github.com/heyixuan2/bambu-studio-ai/actions/workflows/ci.yml)
[![Stars](https://img.shields.io/github/stars/heyixuan2/bambu-studio-ai?style=for-the-badge&logo=github&labelColor=060E1B&color=00AE42)](https://github.com/heyixuan2/bambu-studio-ai/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-00AE42?style=for-the-badge&labelColor=060E1B)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-00AE42?style=for-the-badge&logo=python&logoColor=white&labelColor=060E1B)](#printers-and-requirements)

<br>

**Works with the Agent You Already Use**

[![Claude Code](https://img.shields.io/badge/Claude_Code-060E1B?style=for-the-badge&logo=claude&logoColor=white)](#get-started)
[![OpenAI Codex](https://img.shields.io/badge/OpenAI_Codex-060E1B?style=for-the-badge&logo=data:image/svg%2bxml;base64,PHN2ZyByb2xlPSJpbWciIHZpZXdCb3g9IjAgMCAyNCAyNCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cGF0aCBmaWxsPSIjZmZmIiBkPSJNMjIuMjgyIDkuODIxYTUuOTg1IDUuOTg1IDAgMCAwLS41MTYtNC45MSA2LjA0NiA2LjA0NiAwIDAgMC02LjUxLTIuOUE2LjA2NSA2LjA2NSAwIDAgMCAxMS43MDggMGE2LjA2IDYuMDYgMCAwIDAtNS43OSA0LjIgNS45ODggNS45ODggMCAwIDAtNC4wMDUgMi45MDIgNi4wNTMgNi4wNTMgMCAwIDAgLjc0OCA3LjA5NyA1Ljk4IDUuOTggMCAwIDAgLjUxIDQuOTExIDYuMDUxIDYuMDUxIDAgMCAwIDYuNTE1IDIuOUE1Ljk4NSA1Ljk4NSAwIDAgMCAxMy4yNiAyNGE2LjA1NiA2LjA1NiAwIDAgMCA1Ljc3Mi00LjIwNiA1Ljk5IDUuOTkgMCAwIDAgMy45OTctMi45IDYuMDU2IDYuMDU2IDAgMCAwLS43NDctNy4wNzN6TTEzLjI2IDIyLjQzYTQuNDc2IDQuNDc2IDAgMCAxLTIuODc2LTEuMDRsLjE0MS0uMDgxIDQuNzc5LTIuNzU4YS43OTUuNzk1IDAgMCAwIC4zOTItLjY4MXYtNi43MzdsMi4wMiAxLjE2OGEuMDcxLjA3MSAwIDAgMSAuMDM4LjA1MnY1LjU4M2E0LjUwNCA0LjUwNCAwIDAgMS00LjQ5NCA0LjQ5NHpNMy42IDE4LjMwNGE0LjQ3IDQuNDcgMCAwIDEtLjUzNS0zLjAxNGwuMTQyLjA4NSA0Ljc4MyAyLjc1OWEuNzcxLjc3MSAwIDAgMCAuNzggMGw1Ljg0My0zLjM2OXYyLjMzMmEuMDguMDggMCAwIDEtLjAzMy4wNjJMOS43NCAxOS45NWE0LjUgNC41IDAgMCAxLTYuMTQtMS42NDZ6TTIuMzQgNy44OTZhNC40ODUgNC40ODUgMCAwIDEgMi4zNjYtMS45NzNWMTEuNmEuNzY2Ljc2NiAwIDAgMCAuMzg4LjY3Nmw1LjgxNSAzLjM1NS0yLjAyIDEuMTY4YS4wNzYuMDc2IDAgMCAxLS4wNzEgMGwtNC44My0yLjc4NkE0LjUwNCA0LjUwNCAwIDAgMSAyLjM0IDcuODcyem0xNi41OTcgMy44NTVsLTUuODMzLTMuMzg3TDE1LjExOSA3LjJhLjA3Ni4wNzYgMCAwIDEgLjA3MSAwbDQuODMgMi43OTFhNC40OTQgNC40OTQgMCAwIDEtLjY3NiA4LjEwNXYtNS42NzhhLjc5Ljc5IDAgMCAwLS40MDctLjY2N3ptMi4wMS0zLjAyM2wtLjE0MS0uMDg1LTQuNzc0LTIuNzgyYS43NzYuNzc2IDAgMCAwLS43NzYgMEw5LjQwOSA5LjIzVjYuODk3YS4wNjYuMDY2IDAgMCAxIC4wMjgtLjA2MWw0LjgzLTIuNzg3YTQuNSA0LjUgMCAwIDEgNi42OCA0LjY2em0tMTIuNjQgNC4xMzVsLTIuMDItMS4xNjRhLjA4LjA4IDAgMCAxLS4wMzgtLjA1N1Y2LjA3NWE0LjUgNC41IDAgMCAxIDcuMzc1LTMuNDUzbC0uMTQyLjA4TDguNzA0IDUuNDZhLjc5NS43OTUgMCAwIDAtLjM5My42ODF6bTEuMDk3LTIuMzY1bDIuNjAyLTEuNSAyLjYwNyAxLjV2Mi45OTlsLTIuNTk3IDEuNS0yLjYwNy0xLjV6Ii8+PC9zdmc+)](#get-started)
[![Cursor](https://img.shields.io/badge/Cursor-060E1B?style=for-the-badge&logo=cursor&logoColor=white)](#get-started)
[![Gemini CLI](https://img.shields.io/badge/Gemini_CLI-060E1B?style=for-the-badge&logo=googlegemini&logoColor=white)](#get-started)
[![Antigravity](https://img.shields.io/badge/Antigravity-060E1B?style=for-the-badge)](#get-started)
[![GitHub Copilot](https://img.shields.io/badge/GitHub_Copilot-060E1B?style=for-the-badge&logo=githubcopilot&logoColor=white)](#get-started)
[![+ 60 more](https://img.shields.io/badge/%2B_60_more-00AE42?style=for-the-badge&labelColor=060E1B)](#install-details)

</div>

<br>

<table align="center">
<tr>
<td width="38%" align="center" valign="middle">
<a href="https://xhslink.cn/o/6JZRUdwvZdC"><img src="docs/assets/bambu-skill-award-2026.jpg" alt="Bambu Lab AI · featured in 我的拓竹 Skill 大赏 (poster by Bambu Lab)" width="300"></a>
</td>
<td width="62%" valign="middle">

### Featured by Bambu Lab

Selected for the **first batch of featured works** in Bambu Lab's official
***我的拓竹 Skill 大赏*** (Bambu Lab Player Skill Showcase, 2026), under the name **Bambu Lab AI**.

> *"From an idea to a finished print, what's the fewest number of steps? This Bambu player's answer: one."*
> <br>— Bambu Lab, announcing the featured works

The yellow figure on the poster is a real print, produced end-to-end by this skill.

[**Read the announcement on Xiaohongshu →**](https://xhslink.cn/o/6JZRUdwvZdC)

<sub>Poster © Bambu Lab, from the official announcement.</sub>

</td>
</tr>
</table>

<br>

## What a Session Looks Like

<table>
<tr>
<td width="58%" valign="top">

```text
You    I want a hook under my desk for headphones,
       two 4.5 mm screw holes. PLA, on my A1.

Agent  I'll write it as exact CAD, lying on its
       side so that the hook doesn't snap between
       layers.
       ✓ 84 × 46 × 28 mm, both 4.5 mm holes there
       ✓ closed, walls at least 2 mm
       ✓ 3 orientations × 2 support types sliced
       ✓ supports come off without breaking it
       52 min, 26 g. It's open in Bambu Studio,
       already sliced. Check the filament and
       plate, then press Print.

You    Printing.

Agent  Tell me how the supports came off. I'll
       keep it for next time.
```

</td>
<td width="42%" align="center" valign="middle">

<img src="docs/assets/demo-hook-turntable.gif" alt="360° turntable render of the headphone hook, generated by preview.py" width="100%">

<sub>The hook from that session, with the numbers the tools really gave: written by the agent (<a href="references/cad.md">the code</a>), run by <code>cad.py</code>, checked and sliced by <code>prepare.py</code>, rendered by <code>preview.py</code>. Not printed yet.</sub>

</td>
</tr>
</table>

<br>

## Why It's Different

<table>
<tr>
<td width="50%" valign="top">

### No Generation API
Your agent **writes the model itself**: exact CAD for parts, Blender code for figures, from your words or a photo. Everyday objects are **searched** on MakerWorld and Printables first. A **video around a real object** becomes a model on a Mac. No Meshy, no Tripo, no API key.

</td>
<td width="50%" valign="top">

### Will It Survive Its Supports?
The tool reads the **real supports Bambu Studio generates** and calculates, place by place, what gives first when you pull them off: the support or your part. If the part would break, you get **no print file but a reason**, and the agent changes the model.

</td>
</tr>
<tr>
<td width="50%" valign="top">

### You're Always in the Loop
The file opens in **Bambu Studio already sliced**, with layer height, walls, infill, supports and plate set. You look at it and press **Print** yourself. The agent can watch a print and tell you how it's going, but it **can't start, pause or change one**.

</td>
<td width="50%" valign="top">

### Your Agent, Your Printer
Works with the agent you already use and reads your printer's status over **your own network**, with the printer in its **normal mode**: Bambu Handy and cloud printing keep working. Print results and settings stay in **local files**. No accounts, no relay servers, no telemetry.

</td>
</tr>
</table>

<br>

## The 3D Risk Map

<p align="center"><img src="docs/assets/risk-map.jpg" width="100%" alt="The 3D risk page for a decorative wheel: 11 of 22 supports, in red, break the part when pulled off"></p>

This decorative wheel slices without complaint, and by this calculation would break when you clean it up:
11 of its 22 supports (red) hold on harder than the thin blades can take, and 10 still do if they barely
stick. `prepare.py` refuses it and says which
places to thicken or print separately. Every part gets this page, and you can turn it, switch to
*Where it breaks*, and move the slider for how hard supports stick.

> **What the numbers are worth.** The stress calculation is a finite-element model checked against beam
> formulas. How hard supports stick has no published value, so it is an assumption until you print the
> 35-minute test piece (`calibrate.py make`). Use the page to compare designs, not to rate a load. None of
> this has been checked against finished prints yet; [recording yours](references/risk.md) is how it gets
> better.

<br>

## Get Started

**1 · Add the Skill.** It detects the agents you have installed and puts the skill where each one
looks. Add `-g` for all projects, or see the [manual install](#install-details).

```bash
npx skills add heyixuan2/bambu-studio-ai
```

Or install it as a plugin, which updates through the agent:

| Agent | Command |
|---|---|
| Claude Code | `/plugin install bambu-studio-ai --marketplace heyixuan2/bambu-studio-ai` |
| Codex | `codex plugin marketplace add heyixuan2/bambu-studio-ai`, then `codex plugin add bambu-studio-ai@bambu-studio-ai` |
| Antigravity | `git clone` the repo, then `agy plugin install ./bambu-studio-ai` |

**2 · Install the Python Dependencies.** Installers copy files but don't install packages.
`doctor.py` then shows what's installed and what's optional.

```bash
cd <skill folder>                       # e.g. ~/.claude/skills/bambu-studio-ai
python3 -m pip install -r requirements.txt
python3 scripts/doctor.py
```

**3 · Ask for Something.** Search, modelling and checks work right away; install Bambu Studio for slicing and supports. For printer
status, say *"set up my Bambu printer"* and the agent walks you through it in about two minutes.

<br>

## v4 or v3?

`main` is v4. The older version stays on the [`v3` branch](https://github.com/heyixuan2/bambu-studio-ai/tree/v3) for anyone who wants the
generation services.

| | v4 (`main`) | v3 (`v3` branch) |
|---|---|---|
| Models come from | Search, code the agent writes, or a scan on a Mac | Search, Meshy, Tripo or Rodin, or `parametric.py` |
| API key for models | Not needed | Your own, for the generation services |
| Best at | Functional parts and simple shapes | Detailed figures, and likeness to a photo |
| Checked against your request | Size, holes and wall thickness | Size only |
| Several colors | One part in several filaments, straight from the code, with letters; or colors from a textured model | Colors from a textured model |
| Supports | Compares orientations and support types, and calculates whether removing them breaks the part | Overhangs are reported, removal isn't checked |
| File you open | Already sliced, with plate, layers, walls, infill and supports set | Sliced with Bambu Studio's standard settings |
| Status | Current. Not yet confirmed by a real print | Kept as it is, no new features |

To install v3 instead: `npx skills add heyixuan2/bambu-studio-ai#v3`. Changes to commands are under
[Upgrading from v3](#install-details).

<br>

## Things You Can Ask

| Make Something | Check or Fix a Model | Print and Watch |
|---|---|---|
| *"Print me a cute cat figurine, about 6 cm tall"* | *"Will this break when I take the supports off?"* | *"What filament is loaded in my AMS?"* |
| *"Design a 60×40×30 mm electronics box with a lid"* | *"Scale this to 12 cm and check it fits my A1 Mini"* | *"Is my print done?"* |
| *"Model the thing in this photo, 8 cm tall"* | *"Make this model 4 colors for my AMS Lite"* | *"Watch this print and tell me if anything goes wrong"* |
| *"Find me a good cable organizer on MakerWorld"* | *"Is this OK to print in ABS on a P1S?"* | *"How long is left? What's the nozzle temperature?"* |
| *"Model a wall bracket for a 32 mm pipe"* | *"How long will this take, and how much filament?"* | *"Tell me when the print starts"* |

<br>

## Example: Token City

A board for the month with a slot for each day, and a small tower for each day's AI tokens, as tall as
the day was busy. *"Make my January board"* gives a checked two-color file, *"make today's tower"* reads
the token numbers from the session logs on your computer (never the messages) and makes the tower.
See [how it works](examples/token-city/README.md).

<br>

## How It Works

<p align="center"><img src="docs/assets/how-it-works.svg" width="100%" alt="How it works: get a model (search, code written by the agent, or a photo or video), make it printable (check, try orientations and supports, 3D risk map), then print (opens in Bambu Studio already sliced, you press Print, the agent monitors read-only)"></p>

The skill is a set of plain Python tools plus a `SKILL.md` playbook that tells the agent when to use
each one and where to stop and ask you. Agents load it only when a 3D-printing task comes up, and
read the detailed references (modelling, scanning, risk, multi-color, setup) only when a step needs
them.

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
| Slicing | `slice.py` | The same print settings without the choosing: layer height, walls, infill, supports, plate ([settings](references/print-settings.md)) |
| Printer | `bambu.py` | Status, progress and AMS filaments (read-only), open in Bambu Studio |
| Monitoring | `monitor.py` | Waits for the print to start, progress reports, pause / error / HMS / stall alerts |
| Setup | `configure.py`, `doctor.py` | Settings and secrets without editing JSON, dependency diagnostics |

<br>

## Printers and Requirements

<div align="center">

![A1 Mini](https://img.shields.io/badge/A1_Mini-00AE42?style=flat-square&labelColor=060E1B)
![A1](https://img.shields.io/badge/A1-00AE42?style=flat-square&labelColor=060E1B)
![P1S](https://img.shields.io/badge/P1S-00AE42?style=flat-square&labelColor=060E1B)
![P2S](https://img.shields.io/badge/P2S-00AE42?style=flat-square&labelColor=060E1B)
![A2L](https://img.shields.io/badge/A2L-00AE42?style=flat-square&labelColor=060E1B)
![P1P](https://img.shields.io/badge/P1P-00AE42?style=flat-square&labelColor=060E1B)
![X1C](https://img.shields.io/badge/X1C-00AE42?style=flat-square&labelColor=060E1B)
![X1E](https://img.shields.io/badge/X1E-00AE42?style=flat-square&labelColor=060E1B)
![X2D](https://img.shields.io/badge/X2D-00AE42?style=flat-square&labelColor=060E1B)
![H2C](https://img.shields.io/badge/H2C-00AE42?style=flat-square&labelColor=060E1B)
![H2S](https://img.shields.io/badge/H2S-00AE42?style=flat-square&labelColor=060E1B)
![H2D](https://img.shields.io/badge/H2D-00AE42?style=flat-square&labelColor=060E1B)
![H2D Pro](https://img.shields.io/badge/H2D_Pro-00AE42?style=flat-square&labelColor=060E1B)

</div>

13 Bambu Lab models, with build volumes, temperature limits and material compatibility taken from Bambu Studio's own data ([specs](references/model-specs.md)). The newer H3C and P3C aren't supported yet. **Runs on** macOS, Linux and Windows with Python 3.10+.
Optional tools unlock more:

| Tool | Unlocks | Install |
|---|---|---|
| [Bambu Studio](https://bambulab.com/en/download/studio) | **Needed for `prepare.py`**: slicing, supports, the risk map, printing | macOS `brew install --cask bambu-studio` · Windows/Linux installer, AppImage or Flatpak |
| [Blender 4+](https://www.blender.org/download/) | Figures and organic shapes; nicer previews and turntable GIFs | macOS `brew install --cask blender` · Linux `snap install blender --classic` · Windows installer |
| Xcode command line tools (Mac) | Scanning from video or photos | `xcode-select --install` |
| [build123d](https://build123d.readthedocs.io) | Exact CAD with fillets, and STEP files | `pip install build123d` |
| `pymeshlab` | Heavier mesh repair | `pip install pymeshlab` |

<br>

## What's Next

First, real prints: sending a print-ready file, the support test piece, and enough recorded results to say
how often it works the first time. Then Bambu's support filaments as the interface layer, painted supports,
and splitting parts. See the [roadmap](docs/ROADMAP.md).

<br>

## Privacy and Safety

- **Local first.** Printer status is read over your own network. Nothing goes through a relay.
- **Your secrets stay put.** Your printer's access code is stored in `~/.bambu-studio-ai/.secrets.json`
  (chmod 600) and sent only to your printer.
- **Nothing prints by surprise.** The skill has no code that can start, pause or change a print. You
  press Print in Bambu Studio; the printer stays in its normal mode, so Bambu Handy keeps working.
- Every network endpoint is listed in [references/security.md](references/security.md).

<br>

## Install Details

<details>
<summary><b>Manual install (git clone) and per-agent paths</b></summary>
<br>

Clone into your agent's skills folder. The folder must be named `bambu-studio-ai`.

```bash
git clone https://github.com/heyixuan2/bambu-studio-ai.git ~/.claude/skills/bambu-studio-ai
```

| Agent | For all projects | For one project |
|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| OpenAI Codex | `~/.codex/skills/` | `.agents/skills/` |
| Cursor | `~/.cursor/skills/` | `.agents/skills/` |
| Gemini CLI | `~/.gemini/skills/` | `.agents/skills/` |
| Antigravity | `~/.gemini/config/skills/` | `.agents/skills/` |
| GitHub Copilot | `~/.copilot/skills/` | `.agents/skills/` |
| OpenCode | `~/.config/opencode/skills/` | `.agents/skills/` |
| Windsurf | `~/.codeium/windsurf/skills/` | `.windsurf/skills/` |
| Cline | `~/.agents/skills/` | `.agents/skills/` |
| Goose | `~/.config/goose/skills/` | `.goose/skills/` |
| OpenClaw | `~/.openclaw/skills/` | `skills/` |

`.agents/skills/` is shared by most agents, so one project-level clone there covers Codex, Cursor,
Gemini CLI, Antigravity, Copilot, OpenCode, Cline and Amp at once. Update with
`npx skills update bambu-studio-ai` or `git pull`. Your settings live outside the skill folder, so
updates never touch them.

</details>

<details>
<summary><b>Claude.ai / Claude Desktop (upload)</b></summary>
<br>

Zip the folder and upload it under Settings → Capabilities → Skills. Search, modelling and
mesh checks work there. Slicing, the risk map and printer status need your own computer, so use a
local agent (Claude Code, Codex, Antigravity, …) for those.

</details>

<details>
<summary><b>Where files go</b></summary>
<br>

| What | Where | Override |
|---|---|---|
| Settings, secrets, print results | `~/.bambu-studio-ai/` | `BAMBU_STUDIO_AI_HOME` |
| Monitor logs | `./bambu-output/` in your working directory | `BAMBU_OUTPUT_DIR` |

</details>

<details>
<summary><b>Using the tools without an agent</b></summary>
<br>

Every tool is a normal CLI with `--help`:

```bash
python3 scripts/search.py "vase" --limit 3
python3 scripts/cad.py hook.py -o hook.stl                     # runs modelling code, checks the shape
python3 scripts/prepare.py hook.stl --printer A1 --material "PLA Basic"
python3 scripts/preview.py hook.stl --views turntable
python3 scripts/bambu.py open hook_sliced.gcode.3mf            # opens already sliced
python3 scripts/results.py add hook_sliced.gcode.3mf --printed yes --supports easy
python3 scripts/monitor.py --wait-start 30 --interval 300
```

</details>

<details>
<summary><b>Upgrading from v3</b></summary>
<br>

- **Generation services are gone.** `generate.py` and its Meshy, Tripo and Rodin providers were removed;
  the agent models in code instead. Download open tasks before you update. Stored API keys are
  ignored, and `configure.py show` lists them so that you can delete them.
- **`parametric.py` is gone.** The agent writes build123d or manifold3d code and runs it with `cad.py`.
- **`prepare.py` is the new main command.** `analyze.py`, `slice.py`, `colorize` and `preview.py` work as before.
- To stay on v3, install from the [`v3` branch](https://github.com/heyixuan2/bambu-studio-ai/tree/v3): `npx skills add heyixuan2/bambu-studio-ai#v3`.

</details>

<details>
<summary><b>Upgrading from v2</b></summary>
<br>

Run `python3 -m pip install -r requirements.txt` again, because the dependencies changed. Removed
options tell you what replaced them:

- **Printer control and cloud login are gone.** Print, pause and cancel in Bambu Studio or Bambu
  Handy. `bambu.py` keeps `status`, `ams`, `info` and `open`, and `monitor.py` only alerts.
- **Slicing** uses Bambu Studio instead of OrcaSlicer, and `--filament` is now `--material`.
- **Search** covers MakerWorld and Printables, and `--limit` is the total, not per site.
- **`colorize`** writes a painted Bambu Studio project and no longer needs Blender.

</details>

<details>
<summary><b>Upgrading from v1.x (OpenClaw)</b></summary>
<br>

- Since v2 this is a standard Agent Skill. The OpenClaw-only install metadata is gone, so install Python
  dependencies with `pip install -r requirements.txt`. OpenClaw still loads the skill.
- Settings moved from the skill folder to `~/.bambu-studio-ai/`. Old files are still read, and
  `python3 scripts/configure.py migrate` moves them.
- Outputs moved from `<skill>/output/` to `./bambu-output/`.
- Python 3.10+ is required.

</details>

<br>

## License

MIT, see [LICENSE](LICENSE). Profiles and settings files copied from Bambu Studio keep its AGPL-3.0
licence: see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

<sub>Bambu Studio AI (Bambu Lab AI) is an independent community project by TieGaier, featured by
Bambu Lab but not developed or officially supported by them. "Bambu Lab" and "Bambu Studio" are
trademarks of their respective owner.</sub>

<div align="center">
<br>

[back to top ↑](#top)

</div>

<img src="docs/assets/readme-footer.svg" width="100%" alt="">
