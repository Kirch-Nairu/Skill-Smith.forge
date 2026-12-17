"""Build a portable source bundle; no installation or publication."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import argparse
import hashlib

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = (
    "plugin.json", "mcp.json", "mcp_config.json", ".mcp.json", ".claude-plugin/plugin.json",
    "skills/kirion-skill-smith/SKILL.md",
    "server.py", "launcher.py", "scripts/setup.py", "pyproject.toml", "requirements-qualification.txt", "LICENSE",
    "README.md", "PROVENANCE.md", "QUALIFICATION.md",
)


def build_bundle(destination):
    destination = Path(destination)
    # Exclusive creation avoids overwriting other evidence.
    with ZipFile(destination, "x", compression=ZIP_DEFLATED) as archive:
        for relative in sorted(INVENTORY):
            source = ROOT / relative
            if not source.is_file() or source.is_symlink() or not source.resolve().is_relative_to(ROOT):
                raise ValueError(f"Invalid bundle source: {relative}")
            info = ZipInfo(relative, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, source.read_bytes())
    print(f"PRIVATE SOURCE BUNDLE {destination} sha256={hashlib.sha256(destination.read_bytes()).hexdigest()}")
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    build_bundle(parser.parse_args().destination)
