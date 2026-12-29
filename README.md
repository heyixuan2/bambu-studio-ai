<p><picture>
<source media="(max-width: 600px) and (prefers-reduced-motion: reduce)" srcset="docs/assets/hero-mobile-still.webp">
<source media="(prefers-reduced-motion: reduce)" srcset="docs/assets/hero-still.webp">
<source media="(max-width: 600px)" srcset="docs/assets/hero-mobile.webp">
<img src="docs/assets/hero.webp" width="100%" alt="Bambu Lab AI. 3D-printed letters stand on a build plate while green, white and black purge waste drops from above: one piece, another, then a whole pile.">
</picture></p>

<div align="center">

<sub>Repository name: <b>Bambu Studio AI</b> (<code>bambu-studio-ai</code>) · <a href="README.zh-CN.md">中文说明</a></sub>

<br>

[![Featured by Bambu Lab](https://img.shields.io/badge/Featured_by_Bambu_Lab-Skill_Showcase_2026-00AE42?style=for-the-badge&labelColor=060E1B)](https://xhslink.cn/o/6JZRUdwvZdC)
[![Agent Skills](https://img.shields.io/badge/Agent_Skills-SKILL.md-00AE42?style=for-the-badge&logo=markdown&logoColor=white&labelColor=060E1B)](https://agentskills.io)
[![Release](https://img.shields.io/github/v/release/heyixuan2/bambu-studio-ai?include_prereleases&style=for-the-badge&label=release&labelColor=060E1B&color=00AE42)](https://github.com/heyixuan2/bambu-studio-ai/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/heyixuan2/bambu-studio-ai/ci.yml?style=for-the-badge&label=CI&labelColor=060E1B&color=00AE42)](https://github.com/heyixuan2/bambu-studio-ai/actions/workflows/ci.yml)
[![Stars](https://img.shields.io/github/stars/heyixuan2/bambu-studio-ai?style=for-the-badge&logo=github&labelColor=060E1B&color=00AE42)](https://github.com/heyixuan2/bambu-studio-ai/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-00AE42?style=for-the-badge&labelColor=060E1B)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-00AE42?style=for-the-badge&logo=python&logoColor=white&labelColor=060E1B)](#good-to-know)

<br>

[![Claude Code](https://img.shields.io/badge/Claude_Code-060E1B?style=for-the-badge&logo=claude&logoColor=white)](#install)
[![OpenAI Codex](https://img.shields.io/badge/OpenAI_Codex-060E1B?style=for-the-badge&logo=data:image/svg%2bxml;base64,PHN2ZyByb2xlPSJpbWciIHZpZXdCb3g9IjAgMCAyNCAyNCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cGF0aCBmaWxsPSIjZmZmIiBkPSJNMjIuMjgyIDkuODIxYTUuOTg1IDUuOTg1IDAgMCAwLS41MTYtNC45MSA2LjA0NiA2LjA0NiAwIDAgMC02LjUxLTIuOUE2LjA2NSA2LjA2NSAwIDAgMCAxMS43MDggMGE2LjA2IDYuMDYgMCAwIDAtNS43OSA0LjIgNS45ODggNS45ODggMCAwIDAtNC4wMDUgMi45MDIgNi4wNTMgNi4wNTMgMCAwIDAgLjc0OCA3LjA5NyA1Ljk4IDUuOTggMCAwIDAgLjUxIDQuOTExIDYuMDUxIDYuMDUxIDAgMCAwIDYuNTE1IDIuOUE1Ljk4NSA1Ljk4NSAwIDAgMCAxMy4yNiAyNGE2LjA1NiA2LjA1NiAwIDAgMCA1Ljc3Mi00LjIwNiA1Ljk5IDUuOTkgMCAwIDAgMy45OTctMi45IDYuMDU2IDYuMDU2IDAgMCAwLS43NDctNy4wNzN6TTEzLjI2IDIyLjQzYTQuNDc2IDQuNDc2IDAgMCAxLTIuODc2LTEuMDRsLjE0MS0uMDgxIDQuNzc5LTIuNzU4YS43OTUuNzk1IDAgMCAwIC4zOTItLjY4MXYtNi43MzdsMi4wMiAxLjE2OGEuMDcxLjA3MSAwIDAgMSAuMDM4LjA1MnY1LjU4M2E0LjUwNCA0LjUwNCAwIDAgMS00LjQ5NCA0LjQ5NHpNMy42IDE4LjMwNGE0LjQ3IDQuNDcgMCAwIDEtLjUzNS0zLjAxNGwuMTQyLjA4NSA0Ljc4MyAyLjc1OWEuNzcxLjc3MSAwIDAgMCAuNzggMGw1Ljg0My0zLjM2OXYyLjMzMmEuMDguMDggMCAwIDEtLjAzMy4wNjJMOS43NCAxOS45NWE0LjUgNC41IDAgMCAxLTYuMTQtMS42NDZ6TTIuMzQgNy44OTZhNC40ODUgNC40ODUgMCAwIDEgMi4zNjYtMS45NzNWMTEuNmEuNzY2Ljc2NiAwIDAgMCAuMzg4LjY3Nmw1LjgxNSAzLjM1NS0yLjAyIDEuMTY4YS4wNzYuMDc2IDAgMCAxLS4wNzEgMGwtNC44My0yLjc4NkE0LjUwNCA0LjUwNCAwIDAgMSAyLjM0IDcuODcyem0xNi41OTcgMy44NTVsLTUuODMzLTMuMzg3TDE1LjExOSA3LjJhLjA3Ni4wNzYgMCAwIDEgLjA3MSAwbDQuODMgMi43OTFhNC40OTQgNC40OTQgMCAwIDEtLjY3NiA4LjEwNXYtNS42NzhhLjc5Ljc5IDAgMCAwLS40MDctLjY2N3ptMi4wMS0zLjAyM2wtLjE0MS0uMDg1LTQuNzc0LTIuNzgyYS43NzYuNzc2IDAgMCAwLS43NzYgMEw5LjQwOSA5LjIzVjYuODk3YS4wNjYuMDY2IDAgMCAxIC4wMjgtLjA2MWw0LjgzLTIuNzg3YTQuNSA0LjUgMCAwIDEgNi42OCA0LjY2em0tMTIuNjQgNC4xMzVsLTIuMDItMS4xNjRhLjA4LjA4IDAgMCAxLS4wMzgtLjA1N1Y2LjA3NWE0LjUgNC41IDAgMCAxIDcuMzc1LTMuNDUzbC0uMTQyLjA4TDguNzA0IDUuNDZhLjc5NS43OTUgMCAwIDAtLjM5My42ODF6bTEuMDk3LTIuMzY1bDIuNjAyLTEuNSAyLjYwNyAxLjV2Mi45OTlsLTIuNTk3IDEuNS0yLjYwNy0xLjV6Ii8+PC9zdmc+)](#install)
[![Cursor](https://img.shields.io/badge/Cursor-060E1B?style=for-the-badge&logo=cursor&logoColor=white)](#install)
[![Gemini CLI](https://img.shields.io/badge/Gemini_CLI-060E1B?style=for-the-badge&logo=googlegemini&logoColor=white)](#install)
[![Antigravity](https://img.shields.io/badge/Antigravity-060E1B?style=for-the-badge)](#install)
[![GitHub Copilot](https://img.shields.io/badge/GitHub_Copilot-060E1B?style=for-the-badge&logo=githubcopilot&logoColor=white)](#install)
[![+ 60 more](https://img.shields.io/badge/%2B_60_more-00AE42?style=for-the-badge&labelColor=060E1B)](docs/INSTALL.md)

</div>

## Featured by Bambu Lab

<a href="https://xhslink.cn/o/6JZRUdwvZdC"><img src="docs/assets/bambu-skill-award-2026.jpg" align="left" width="168" alt="Poster by Bambu Lab for the Player Skill Showcase 2026"></a>

> From an idea to a finished print, what's the fewest number of steps? This Bambu player's answer: one.

Picked for the first batch of Bambu Lab's Player Skill Showcase 2026. The yellow figure is a real print.

[Read the announcement](https://xhslink.cn/o/6JZRUdwvZdC)

<br clear="left">

## Install

Paste this to your AI agent:

```text
Install this skill for me:
https://github.com/heyixuan2/bambu-studio-ai
Follow docs/INSTALL.md in that repository,
then ask me which Bambu Lab printer I have.
```

Prefer to do it yourself? [Read the install guide](docs/INSTALL.md).

## Made by Asking

<p><picture>
<source media="(max-width: 600px)" srcset="docs/assets/showcase-mobile.webp">
<img src="docs/assets/showcase.webp" width="100%" alt="A planetary gear that prints in one piece and turns; a 16 cm lampshade woven from spirals; a mountain lake in four filaments; a pinecone planter; a twisted jar with a screw lid; my daily AI tokens as a city">
</picture></p>

<sub>Pictures are renders. Times and grams come from Bambu Studio for an H2D in PLA. Sliced and checked, not printed yet. Plant and bulb not included. <a href="examples/showcase/README.md">See the code</a>.</sub>

## What a Session Looks Like

This is how the lampshade above came about:

```text
You     A lampshade woven from spirals, 15 cm tall,
        for an E27 LED bulb.

Agent   First version: closed, walls are fine.
        But the flat rim hangs in the air. It needs
        36 g of supports, and 2 of them could break
        the strands when you pull them off.

        I'll let the strands meet in pairs instead,
        without a rim.

        Second version, 16.5 cm: no supports.
        73 g instead of 97 g, 8 h 17 min.
        It's open in Bambu Studio. Check the
        filament and plate, then press Print.
```

Most tools stop at a nice-looking model. This one slices it with your printer's real settings, looks at the supports, and changes the design when they would be a problem.

## How It Works

1. **Get a model.** It finds one on MakerWorld or Printables, or your agent designs it to the millimeter. A video around an object works too, on a Mac. No API key.
2. **Compare it with what you asked for.** Size, holes and wall thickness are measured, not guessed.
3. **Make it printable.** It tries angles and support types in Bambu Studio, and [catches parts that could snap](references/risk.md) when the supports come off.
4. **Set everything up.** Layer height, walls, infill, supports, plate and up to 8 AMS colors are in the file when you open it.
5. **You press Print.** The agent can watch a print and tell you when something goes wrong, but it can never start one.

## Things You Can Ask

| Make something | Check a model | Watch a print |
|---|---|---|
| *"A 60 × 40 × 30 mm box with a sliding lid"* | *"Will this break when I take the supports off?"* | *"What's loaded in my AMS?"* |
| *"A wall bracket for a 32 mm pipe"* | *"Make it 12 cm tall. Does it still fit my A1 Mini?"* | *"How long is left?"* |
| *"A door sign with my name, in two colors"* | *"How long will it take, and how much filament?"* | *"Tell me if anything goes wrong"* |
| *"Find me a good cable organizer"* | *"Can I print this in PETG?"* | *"Is my print done?"* |

## Token City

Turn your AI usage into something you can hold. You print a board for the month, then a small tower for each day, as tall as the day was busy. The numbers come from the session logs on your own computer; your messages are never read.

[Build your own city](examples/token-city/README.md)

## Good to Know

- **You need:** Python 3.10+ and [Bambu Studio](https://bambulab.com/en/download/studio), on macOS, Windows or Linux.
- **Private:** your printer is read over your own network. No account, no telemetry. [Details](references/security.md)
- **Best at:** functional parts and geometric designs. Lifelike figures and portraits are still hard for an agent to model.
- **Still early:** the support check is a calculation and hasn't been confirmed by real prints yet.

<details>
<summary><b>Supported printers (13)</b></summary>
<br>

| Series | Models |
|---|---|
| A | A1 Mini, A1, A2L |
| P | P1P, P1S, P2S |
| X | X1C, X1E, X2D |
| H | H2S, H2C, H2D, H2D Pro |

Plate sizes, temperatures and AMS limits are in the [full list](references/model-specs.md).

</details>

## Help Out

You don't have to write code. What this project needs most is real prints.

- **Print something and tell us how it went**, above all how the supports came off. [Report a print](https://github.com/heyixuan2/bambu-studio-ai/issues/new?template=print-result.yml)
- **Add your printer.** The H3C and P3C aren't supported yet.
- **Pick a small task** marked [good first issue](https://github.com/heyixuan2/bambu-studio-ai/labels/good%20first%20issue), or read [how to contribute](CONTRIBUTING.md).

Thanks to [everyone who has contributed](https://github.com/heyixuan2/bambu-studio-ai/graphs/contributors).

[All tools](docs/TOOLS.md) · [Upgrading](docs/UPGRADING.md) · [Older v3](https://github.com/heyixuan2/bambu-studio-ai/tree/v3) · [Roadmap](docs/ROADMAP.md)

<sub>MIT, with some <a href="THIRD_PARTY_NOTICES.md">third-party files</a>. An independent project by TieGaier, not developed or supported by Bambu Lab. "Bambu Lab" and "Bambu Studio" are trademarks of their owner. Poster © Bambu Lab.</sub>
