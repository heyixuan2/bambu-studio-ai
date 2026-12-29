# Install

## For AI agents

The user asked you to install this skill. Do these steps, and ask before you install packages or programs.

1. **Put the skill where you look for skills.** Clone it; the folder must be named `bambu-studio-ai`:

   ```bash
   git clone https://github.com/heyixuan2/bambu-studio-ai.git <your skills folder>/bambu-studio-ai
   ```

   The folders are in [the table below](#skill-folders). If the skill is already there, run `git pull` in it instead.
2. **Install the Python packages** into Python 3.10 or newer, in a virtual environment inside the skill folder
   unless the user prefers another place:

   ```bash
   cd <skill folder>
   python3 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt
   ```

   On Windows the Python is `.venv\Scripts\python`. Use this Python for every script of the skill.
3. **Check it:** `.venv/bin/python scripts/doctor.py`. Bambu Studio is needed for slicing. If it is missing, give the
   user the link: <https://bambulab.com/en/download/studio>
4. **Ask which printer they have** and save it: `.venv/bin/python scripts/configure.py set model "A1"`
5. **Read `SKILL.md`** and follow it from now on. Some agents only find new skills in a new session; if yours does,
   tell the user to start one.

Tell the user in a few words what is ready, what is missing, and one thing they could ask for.

## Install it yourself

```bash
npx skills add heyixuan2/bambu-studio-ai
```

Or as a plugin:

| Agent | Command |
|---|---|
| Claude Code | `/plugin install bambu-studio-ai --marketplace heyixuan2/bambu-studio-ai` |
| Codex | `codex plugin marketplace add heyixuan2/bambu-studio-ai`, then `codex plugin add bambu-studio-ai@bambu-studio-ai` |
| Antigravity | `git clone` the repo, then `agy plugin install ./bambu-studio-ai` |

Then do steps 2 to 4 above.

## Skill folders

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

Most agents share `.agents/skills/`, so one copy there covers several of them in a project.

## Claude.ai and Claude Desktop

Zip the folder and upload it under Settings → Capabilities → Skills. Search, modelling and mesh checks
work there. Slicing, supports and printer status need your own computer, so use a local agent for those.

## Update

`npx skills update bambu-studio-ai`, or `git pull` in the skill folder, then install the Python packages
again. Your settings live in `~/.bambu-studio-ai/`, so updates don't touch them. Coming from an older
version? See [Upgrading](UPGRADING.md).
