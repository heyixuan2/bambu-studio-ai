"""The plugin manifests for Claude Code, Codex and Antigravity describe the same skill."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = (".claude-plugin", ".codex-plugin", ".antigravity-plugin")


def _load(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def _frontmatter(path: Path, key: str) -> str:
    head = path.read_text(encoding="utf-8").split("---")[1]
    match = re.search(rf"^{key}:(.*?)(?=^\S|\Z)", head, re.M | re.S)
    assert match, f"{path} has no {key}"
    return " ".join(match.group(1).split())


@pytest.mark.parametrize("folder", MANIFESTS)
def test_every_manifest_carries_the_released_version(folder):
    manifest = _load(f"{folder}/plugin.json")
    version = re.search(r'version: "([^"]+)"', (ROOT / "SKILL.md").read_text(encoding="utf-8"))
    assert manifest["name"] == "bambu-studio-ai"
    assert version and manifest["version"] == version.group(1)


def test_manifests_describe_the_same_plugin():
    assert len({_load(f"{folder}/plugin.json")["description"] for folder in MANIFESTS}) == 1


@pytest.mark.parametrize("marketplace", [".claude-plugin/marketplace.json",
                                         ".agents/plugins/marketplace.json"])
def test_the_repo_is_its_own_marketplace(marketplace):
    (plugin,) = _load(marketplace)["plugins"]
    source = plugin["source"]
    assert plugin["name"] == "bambu-studio-ai"
    assert (source if isinstance(source, str) else source["path"]) == "./"


def test_codex_gets_a_pointer_to_the_real_skill():
    # Codex reports a plugin with SKILL.md at its root as installed, but doesn't load the skill.
    folder = ROOT / _load(".codex-plugin/plugin.json")["skills"] / "bambu-studio-ai"
    pointer = folder / "SKILL.md"
    target = re.search(r"Read `([^`]+)`", pointer.read_text(encoding="utf-8"))
    assert target and (folder / target.group(1)).resolve() == ROOT / "SKILL.md"
    for key in ("name", "description"):
        assert _frontmatter(pointer, key) == _frontmatter(ROOT / "SKILL.md", key)


def test_first_contact_exposes_local_cli_and_preview_before_open():
    entry = (ROOT / "SKILL.md").read_text(encoding="utf-8")[:2400]
    assert entry.index("doctor.py") < entry.index("preview_file") < entry.index("bambu.py")
    for folder in MANIFESTS:
        description = _load(f"{folder}/plugin.json")["description"]
        assert "doctor.py --json" in description and "HTML" in description
