"""Stand-in for the Bambu Studio command line, for tests that must not need the app.

Behaves like BambuStudio 02.07.01.62 for the options slice.py uses: writes result.json
and the exported 3MF (model, plate G-code, project settings) into --outputdir.
FAKE_BS_MODE picks an outcome; FAKE_BS_RECORD names a file that receives the argv, cwd and
loaded settings.
"""

import json
import os
import sys
import time
import zipfile
from pathlib import Path

HEADER = """; HEADER_BLOCK_START
; BambuStudio 02.07.01.62
; model printing time: 5m 0s; total estimated time: 10m 0s
; total filament weight [g] : 2.50
; HEADER_BLOCK_END

; CONFIG_BLOCK_START
; filament_ids = GFA00
; CONFIG_BLOCK_END
"""

# How 02.07.01.62 stores a one-object project, shortened.
MODEL_FILES = {
    "3D/3dmodel.model": """<model unit="millimeter">
 <metadata name="Title"></metadata>
 <resources>
  <object id="2" type="model">
   <components>
    <component p:path="/3D/Objects/object_1.model" objectid="1"/>
   </components>
  </object>
 </resources>
 <build p:UUID="2c7c17d8">
  <item objectid="2" printable="1"/>
 </build>
</model>
""",
    "3D/Objects/object_1.model": "<model/>",
    "3D/_rels/3dmodel.model.rels": "<Relationships/>",
    "Metadata/model_settings.config": """<config>
  <object id="2">
    <metadata key="name" value="cube"/>
    <part id="1" subtype="normal_part">
    </part>
  </object>
  <plate>
    <metadata key="gcode_file" value="Metadata/plate_1.gcode"/>
    <model_instance>
      <metadata key="object_id" value="2"/>
    </model_instance>
  </plate>
  <assemble>
  </assemble>
</config>
""",
}


def option(name):
    return sys.argv[sys.argv.index(name) + 1]


def project_settings(process, mode):
    """The settings Bambu Studio writes: the process, plus the declared changes per preset."""
    declared = process.get("different_settings_to_system", [""])
    if mode == "undeclared":
        declared = [""]
    config = {"wall_loops": "2", **process, "different_settings_to_system": [*declared, "", ""]}
    if mode == "ignores_walls":
        config["wall_loops"] = "2"
    return config


def main():
    mode = os.environ.get("FAKE_BS_MODE", "ok")
    outdir = Path(option("--outputdir"))
    settings = option("--load-settings").split(";")
    record = os.environ.get("FAKE_BS_RECORD")
    if record:
        Path(record).write_text(json.dumps({
            "argv": sys.argv[1:],
            "cwd": os.getcwd(),
            "settings": [json.loads(Path(p).read_text(encoding="utf-8")) for p in settings],
            "filaments": [json.loads(Path(p).read_text(encoding="utf-8"))
                          for p in option("--load-filaments").split(";")],
        }), encoding="utf-8")
    if mode == "hang":
        time.sleep(30)
    if mode == "fail":
        result = {"return_code": -61, "error_string": "Filaments are not compatible with the plate type."}
        (outdir / "result.json").write_text(json.dumps(result), encoding="utf-8")
        return 195  # -61 as an unsigned exit status
    if mode != "no_result":
        plate = {"id": 1, "total_predication": 600.5, "main_predication": 300.0, "warning_message": "",
                 "filaments": [{"id": 1, "filament_id": "GFA00", "total_used_g": 2.5, "main_used_g": 2.5}]}
        result = {"return_code": 0, "error_string": "Success.", "sliced_plates": [plate]}
        (outdir / "result.json").write_text(json.dumps(result), encoding="utf-8")
    if mode != "no_3mf":
        process = json.loads(Path(settings[1]).read_text(encoding="utf-8"))
        with zipfile.ZipFile(outdir / option("--export-3mf"), "w") as archive:
            archive.writestr("Metadata/plate_1.gcode", HEADER + "G28\n")
            archive.writestr("Metadata/project_settings.config", json.dumps(project_settings(process, mode)))
            for name, content in MODEL_FILES.items():
                archive.writestr(name, content)
    return 0


if __name__ == "__main__":
    sys.exit(main())
