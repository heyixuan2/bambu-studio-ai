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

## A quarter on H2D

Run from the skill root with a fresh output directory. This example uses generated totals only.
It never reads chat logs, modifies the annual scale or contacts a printer by default.

```bash
python3 examples/token-city/token_city.py --json quarter 2026-Q4 --synthetic
```

Open the returned `preview_file` in a browser first. Each plate shares one canvas across
all its pieces. When the job spans plates the top-level page embeds them together with
plate navigation. Use the left/right buttons for 30° turns or drag to rotate. Zoom with the wheel or select a date to isolate
its geometry. Orange highlights flag geometry for review, including slender towers.
Use the assembly manifest for estimated days and socket locations. Review the warnings
and ask before opening either Studio file. Only the operator starts the print.

To supply totals, replace `--synthetic` with `--daily days.json`. The JSON object must have one
key per calendar date, e.g. `"2026-10-01": {"tokens": 125, "estimated": false}`. Give an explicit
estimate for every missing date. Each month needs an observed day. The earliest observed maximum
gets a yellow upper body. Estimated days are labelled and excluded from that choice. Visible
height follows the square root of the total, scaled to the quarter's largest supplied value at
80 mm, rounded to layers with a 5.4 mm minimum. These heights use their own quarterly scale.

Every tower gets a 5 mm brim, and the export stops if one is missing from the first layer. A plate
sliced without them failed in print. At 6 mm spacing neighbouring brims touch: cut them apart and
trim each foot, otherwise it won't go into its slot.

The packer leaves 6 mm between parts by default. Increase it with `--spacing 8` to try
a less dense layout. Overflow goes to additional plates without rescaling. Each plate runs
through prepare. The grey boards have white inlays. All towers have a 4.8 mm
white foot. The assembly JSON in the token-city output folder gives each date's plate, XY centre
in mm and board position (row and column from 1 at top left, Monday first). The sixth week
wraps to the top row. Each plate also records the layer count, white feet and yellow bodies
checked against outer-wall extrusions. A missing layer or unexpected tool stops the export. Check the per-piece preview and [material routing](../../references/multicolor.md)
before opening a file. `--ams-snapshot` and `--ams` are optional and mutually exclusive.

The slot defaults to 0.30 mm total clearance. Record a real test first. For example, **only if
these are your observations**, a 0.30 mm test slot might have measured 0.23 mm wider than the peg.

```bash
python3 scripts/results.py add strip_sliced.gcode.3mf --printer H2D --printed yes --supports none --fit good --tested-gap 0.30 --measured-gap 0.23
python3 scripts/results.py show
python3 examples/token-city/token_city.py quarter 2026-Q4 --synthetic --use-fit 1
```

Choose the actual 1-based result number. Fit can be `tight`, `good` or `loose`. Omit unknown
fields. Only an explicitly selected successful H2D fit marked good with a tested design gap in
0.1–0.5 mm can replace the default. The measurement is kept as evidence, never applied as a
second correction. Confirm that the materials, nozzle and process still match.
