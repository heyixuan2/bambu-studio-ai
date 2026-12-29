# Contributing

[中文](CONTRIBUTING.zh-CN.md)

You don't have to write code. What this project needs most is real prints.

## Print something and tell us

The skill calculates whether taking the supports off breaks the part. Nobody has checked that against
enough real prints yet, so every result counts, above all the ones that went wrong.

1. Print something the skill prepared.
2. Take the supports off and look at the part.
3. [Report the print](https://github.com/heyixuan2/bambu-studio-ai/issues/new?template=print-result.yml): printer,
   filament, how the supports came off, and a photo if you have one.

Please leave out your printer's serial number, IP address and access code.

## Report a bug or suggest something

[Open an issue](https://github.com/heyixuan2/bambu-studio-ai/issues/new/choose). For a bug, add the command, what it
printed, and the output of `python3 scripts/doctor.py`.

## Change the code

```bash
git clone https://github.com/heyixuan2/bambu-studio-ai.git
cd bambu-studio-ai
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
```

Run these three before you open a pull request. CI runs the same ones on Linux, macOS and Windows:

```bash
.venv/bin/python -m ruff check .
.venv/bin/python -m pyright
.venv/bin/python -m pytest -q
```

- **One thing per pull request.** For anything bigger than a small fix, open an issue first, so that you don't
  build something that doesn't fit.
- **A bug fix brings a test** that fails without it.
- **Changed how something slices?** Also run `pytest -m slicer`, which uses the Bambu Studio on your computer.
- **Don't copy code** from Bambu Studio or other projects under the AGPL or GPL. This one is MIT.
- Code written with an AI is fine. You should have run it and be able to explain it.

[CONVENTIONS.md](docs/CONVENTIONS.md) has the details, and the [roadmap](docs/ROADMAP.md) says what comes next and
what is not planned: other printer brands, starting prints remotely, and paid generation services.

## Add a printer

Printers live in [assets/printers.json](assets/printers.json); the numbers come from Bambu Studio's own files, not from
a product page. After a change, run `python3 tests/datagen/model_specs.py --write` to update the tables, and
`pytest -m slicer` with a Bambu Studio that knows the printer.

## Links to other products

The README and docs don't take promotional links or partner listings.
