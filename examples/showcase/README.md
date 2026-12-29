# Showcase

The code behind the pictures on the front page. Each file is what an agent writes for one request:

| File | Size | Filament | Time |
|---|---|---|---|
| `planetary_gear.py` | 86 × 86 × 16 mm, seven gears in one print | 42 g | 2 h 46 min |
| `spiral_lampshade.py` | 146 mm wide, 165 mm tall, 42 mm hole for an E27 socket ring | 73 g | 8 h 17 min |
| `mountain_lake.py` | 94 × 108 × 56 mm, four filaments | 50 g | 1 h 30 min |
| `pinecone_planter.py` | 99 mm wide, 91 mm tall | 96 g | 4 h 1 min |
| `twist_jar.py` | 68 mm wide, jar and screw lid | 77 g | 2 h 5 min |

They need `manifold3d` 4 or newer, which a fresh install has; `python3 -m pip install -U manifold3d` updates an
older one.

```bash
python3 scripts/cad.py examples/showcase/planetary_gear.py -o gear.stl
python3 scripts/prepare.py gear.stl --printer H2D
```

Sliced for an H2D in Bambu PLA Basic with standard settings; none needs supports. They have been
sliced and checked, not printed yet. The gear is meant to consist of pieces that don't touch, so
ignore that warning. The lake comes in four colors, so save it as `-o lake.3mf`. Use an LED bulb in the lampshade: PLA gets soft at about 55 °C.
