"""Disposable package harness: verifies our archive and manifest resolution, not an agent host."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import tomllib
import unittest
from zipfile import ZipFile
from scripts.build_bundle import ROOT, INVENTORY, build_bundle


REQUIRED = {
    "plugin.json", "mcp.json", "mcp_config.json", ".mcp.json", ".claude-plugin/plugin.json",
    "skills/kirion-skill-smith/SKILL.md",
    "server.py", "launcher.py", "scripts/setup.py", "pyproject.toml", "requirements-qualification.txt", "LICENSE",
    "README.md", "PROVENANCE.md", "QUALIFICATION.md",
}


def unpack_bundle(directory):
    directory = Path(directory)
    archive = build_bundle(directory / "private.zip")
    root = directory / "relocated plugin root"
    root.mkdir()
    with ZipFile(archive) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or set(names) != REQUIRED or z.testzip() is not None:
            raise ValueError("Invalid package inventory")
        z.extractall(root)  # Exact allowlist checked before extraction.
    return root


def resolve_manifest(root):
    """Resolve only this package's stdio config from the unpacked manifest."""
    root = root.resolve()
    config = json.loads((root / "mcp.json").read_text())
    servers = config["mcpServers"]
    if set(servers) != {"kirion-skill-smith"}:
        raise ValueError("Unexpected server inventory")
    entry = servers["kirion-skill-smith"]
    if entry["type"] != "stdio" or entry["command"] != "python":
        raise ValueError("Unexpected transport or interpreter")
    def expand(value):
        if value == "${PLUGIN_ROOT}":
            return str(root)
        if not value.startswith("${PLUGIN_ROOT}/"):
            raise ValueError("Expected plugin-root-relative path")
        path = (root / value.removeprefix("${PLUGIN_ROOT}/")).resolve()
        if not path.is_relative_to(root):
            raise ValueError("Path escapes plugin root")
        return str(path)
    args = [expand(value) for value in entry["args"]]
    cwd = expand(entry["cwd"])
    if args != [str(root / "launcher.py")] or cwd != str(root):
        raise ValueError("Unexpected packaged entrypoint")
    # Resolve the declared executable in the isolated qualification interpreter's bin directory.
    command = shutil.which(entry["command"], path=str(Path(sys.executable).parent))
    if command is None or not Path(command).samefile(sys.executable):
        raise ValueError("Manifest python not available in qualification environment")
    return command, args, cwd


def resolve_antigravity_manifest(root):
    """Resolve the Antigravity native plugin stdio config from mcp_config.json."""
    root = root.resolve()
    config = json.loads((root / "mcp_config.json").read_text())
    servers = config["mcpServers"]
    if set(servers) != {"kirion-skill-smith"}:
        raise ValueError("Unexpected Antigravity server inventory")
    entry = servers["kirion-skill-smith"]
    if entry["command"] != "python":
        raise ValueError("Unexpected Antigravity interpreter")
    args = []
    for value in entry["args"]:
        if not value.startswith("${PLUGIN_ROOT}/"):
            raise ValueError("Expected plugin-root-relative path in mcp_config.json")
        path = (root / value.removeprefix("${PLUGIN_ROOT}/")).resolve()
        if not path.is_relative_to(root):
            raise ValueError("Path escapes plugin root in mcp_config.json")
        args.append(str(path))
    if args != [str(root / "launcher.py")]:
        raise ValueError("Unexpected Antigravity packaged entrypoint")
    command = shutil.which(entry["command"], path=str(Path(sys.executable).parent))
    if command is None or not Path(command).samefile(sys.executable):
        raise ValueError("Antigravity manifest python not available in qualification environment")
    return command, args


class PackageInventoryTests(unittest.TestCase):
    def test_portable_inventory_and_resolution(self):
        with tempfile.TemporaryDirectory(prefix="ss-package-") as directory:
            root = unpack_bundle(directory)
            self.assertEqual(set(INVENTORY), REQUIRED)
            for name in REQUIRED:
                self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes(), name)
            manifest = json.loads((root / "plugin.json").read_text())
            claude_manifest = json.loads((root / ".claude-plugin" / "plugin.json").read_text())
            claude_mcp = json.loads((root / ".mcp.json").read_text())
            project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
            self.assertEqual(manifest["name"], project["name"])
            self.assertEqual(manifest["version"], project["version"])
            self.assertEqual(claude_manifest["name"], project["name"])
            self.assertEqual(claude_manifest["version"], project["version"])
            self.assertEqual(claude_mcp["mcpServers"]["kirion-skill-smith"]["args"], ["${CLAUDE_PLUGIN_ROOT}/launcher.py"])
            self.assertIn("MIT License", (root / "LICENSE").read_text())
            self.assertIn("com.openai", manifest["extensions"])
            skill = (root / "skills/kirion-skill-smith/SKILL.md").read_text()
            self.assertTrue(skill.startswith("---\nname: kirion-skill-smith\ndescription: "))
            command, args, cwd = resolve_manifest(root)
            self.assertTrue(Path(command).samefile(sys.executable))
            self.assertEqual(Path(args[0]), root / "launcher.py")
            self.assertEqual(Path(cwd), root)
            self.assertTrue(Path(args[0]).is_file())
            ag_command, ag_args = resolve_antigravity_manifest(root)
            self.assertTrue(Path(ag_command).samefile(sys.executable))
            self.assertEqual(Path(ag_args[0]), root / "launcher.py")
