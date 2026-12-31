# Print Settings for `slice.py`

`slice.py` starts from Bambu Studio's own preset for the printer, nozzle, material and quality.
`--set name=value` changes a print setting on top of it; repeat it for more than one:

```
python3 scripts/slice.py bracket.3mf --printer A1 --set wall_loops=4 --set sparse_infill_density=25% --set enable_support=1 --print-ready
```

Change only what the part needs. The presets are tuned by Bambu Lab; every extra change is one
more thing to explain to the user.

## Common settings

Names, labels and values are Bambu Studio 2.7's. Values on the right are the A1's 0.20 mm Standard
preset with a 0.4 mm nozzle; other presets differ. Switches take `1` or `0`.

| Setting | In the app | Values | Preset |
|---|---|---|---|
| `layer_height` | Layer height | mm | 0.2 |
| `initial_layer_print_height` | Initial layer height | mm | 0.2 |
| `wall_loops` | Wall loops | count | 2 |
| `top_shell_layers`, `bottom_shell_layers` | Top / Bottom shell layers | count | 5, 3 |
| `sparse_infill_density` | Sparse infill density | % | 15% |
| `sparse_infill_pattern` | Sparse infill pattern | `grid`, `gyroid`, `cubic`, `honeycomb`, `lightning`, … | `grid` |
| `enable_support` | Enable support | `1`, `0` | 0 |
| `support_type` | Type | `tree(auto)`, `normal(auto)`, `tree(manual)`, `normal(manual)` | `tree(auto)` |
| `support_threshold_angle` | Threshold angle | degrees | 30 |
| `support_on_build_plate_only` | On build plate only | `1`, `0` | 0 |
| `support_top_z_distance` | Top Z distance | mm; larger is easier to remove, rougher underneath | 0.2 |
| `support_interface_top_layers` | Top interface layers | count | 2 |
| `brim_type` | Brim type | `auto_brim`, `outer_only`, `inner_only`, `outer_and_inner`, `no_brim` | `auto_brim`; `prepare.py` uses `outer_only` for slender pieces |
| `brim_width` | Brim width (not for `auto_brim`) | mm | 5 |
| `seam_position` | Seam position | `nearest`, `aligned`, `back`, `random` | `aligned` |
| `wall_generator` | Wall generator | `classic`, `arachne` (thin or tapering walls) | `classic` |
| `ironing_type` | Ironing type | `no ironing`, `top`, `topmost`, `solid` | `no ironing` |
| `outer_wall_speed` | Outer wall speed | mm/s | 200 |

Quote values with brackets or spaces: `--set "support_type=normal(auto)"`.

Any other print setting works too, under the name it has in a project's
`Metadata/project_settings.config`. A misspelt name is refused, with the closest real ones.

`--layer-height 0.16` and `--quality fine` pick a whole preset made for that height, speeds
included. Prefer them to `--set layer_height=…`, which changes the height alone.

## Build plate

`--plate` takes `Textured PEI Plate`, `High Temp Plate` (sold as Smooth PEI), `Cool Plate`,
`Supertack Plate` or `Engineering Plate`. The default is the plate the printer ships with. The
plate sets the bed temperature, so it must be the one the user will put on.

## What is checked

After slicing, the file is read back. `slice.py` stops with exit 2 and names the setting when
Bambu Studio used another value than the one asked for, or didn't record it as changed. The app
resets unrecorded changes to the preset when it opens a file, so the print would no longer match.

The print-ready file is the sliced project without its model, so both hold the same G-code.
Slicing the project again in the app can place tree supports a little differently: what was
checked is what the print-ready file prints.

## Limits

- Print settings only. Filament settings (temperatures, flow), machine settings and project
  settings (prime tower position, flushing volumes) are refused, because the app would drop them.
- Settings are not carried over from the input file. Slicing a `_sliced.3mf` again starts from
  the preset, so pass every `--set` again.
- Which printer, which AMS slot and whether the plate is on are decided in the app at print time.
- Print-ready files were compared with Bambu Studio's own export for one object, several objects
  and a painted two-color model. Projects with several plates are untested.
- Slicing the project again in the app can use another `filament_prime_volume` (45 instead of 30
  with 02.07.01.62). That changes the purge amount of multi-color prints only.
