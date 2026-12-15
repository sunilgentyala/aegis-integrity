"""The manifests for AI apps must parse, agree on the version and start aegis-mcp."""

import json
from pathlib import Path

import pytest

from aegis import __version__

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", [
    "claude-plugin/plugin.json", "claude-plugin/.claude-plugin/plugin.json",
    "gemini-extension.json", "mcpb/manifest.json", "server.json",
])
def test_version_matches_package(name):
    assert _load(name)["version"] == __version__


@pytest.mark.parametrize("name", [
    "claude-plugin/mcp.json", "claude-plugin/.mcp.json", "gemini-extension.json",
])
def test_server_command(name):
    assert _load(name)["mcpServers"]["aegis-integrity"]["command"] == "aegis-mcp"


def test_openai_marketplace_points_at_the_plugin():
    plugin = _load(".agents/plugins/marketplace.json")["plugins"][0]
    assert (ROOT / plugin["source"]["path"] / "plugin.json").is_file()
