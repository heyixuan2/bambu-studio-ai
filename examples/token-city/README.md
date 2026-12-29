# Token City

A board for the month with a slot for each day. Each day's AI tokens become a small printed tower
that you plug into its slot, so by the end of the month a city stands on your desk.

- **Board:** 120 × 88 × 8 mm, Monday first, 31 slots at most, the same size every month. Two
  colors: the letters lie flush in the top.
- **Tower:** 12 mm square. The more tokens, the taller; four times the tokens is twice the height.

It runs on this skill's own tools. Install them once, from the folder of the skill:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

You also need [Bambu Studio](https://bambulab.com/en/download/studio). On Windows the Python is
`.venv\Scripts\python`. Below, `token_city.py` stands for
`.venv/bin/python examples/token-city/token_city.py`.

## Before the first month

1. **Find the slot that fits.** `token_city.py strip` makes a strip with five slots, 0.1 to 0.5 mm
   wider than a tower, and two towers. Print it and try them.
2. **Save your settings**, with the number of the slot that held the tower but let go when pulled:

   ```bash
   token_city.py setup --printer H2D --gap 0.3 --year 2027
   ```

   Without `--gap` the slots are 0.3 mm wider. That is a starting value that hasn't been tested in
   print, so print the strip before the board.

   This also sets the year's **scale**: your busiest day of the last 30 is 80 mm tall. It stays the
   same all year, otherwise the towers can't be compared. To choose it yourself, add for example
   `--scale 1e9=23` (a day of a billion tokens is 23 mm). `--colors "#1B2A41,white"` and
   `--title "TOKEN CITY {year}"` change the board.

## Every month, every day

```bash
token_city.py board 2027-01      # the month's board
token_city.py tower today        # or: yesterday, 2027-01-15
```

Each command checks and slices its model and ends with `➡️ Use this file:`. Open that file in Bambu
Studio, check that the filaments match what is loaded, and start the print yourself. A tower for
`today` holds the tokens so far; `yesterday` is complete.

`token_city.py board 2027-01 --one-color` gives a board with engraved letters, for a printer without
an AMS. `token_city.py tokens --days 7` only shows the numbers.

## What is counted

The numbers come from the session logs that Claude Code keeps on this computer
(`~/.claude/projects`), in your time zone.

- **All tokens** means input, output, and the cache: what the AI reads again on every step of a
  conversation. In long agent sessions that is most of it, often over 95 %. Each command shows the
  parts.
- **Only what the AI wrote:** `setup --count output`. These towers follow the work done more
  closely than the length of the conversations.
- **Codex too:** `setup --tools claude,codex` adds the logs in `~/.codex`.
- Each message is counted once, although the logs repeat it. Claude Code's own daily statistics can
  differ a lot for a single day: over a few weeks the sums agree, but it files tokens under other days.
- Use on other computers, in the browser or in the apps isn't in these logs and isn't counted.
- Claude Code deletes old logs after a while. Days you have counted are kept in
  `~/.bambu-studio-ai/token-city/days.json`, so run a command at least every few weeks.

**Privacy:** only times, message ids and token numbers are taken from the logs. No message text is
kept or shown, and nothing is sent anywhere.

## Changing it

`city.py` holds the shapes, `usage.py` the counting. Letters are set in Barlow Condensed Bold, which
comes with this skill under the
[SIL Open Font License](../../assets/fonts/BarlowCondensed-OFL.txt).
