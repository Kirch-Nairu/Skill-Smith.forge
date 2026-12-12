"""Check installed versions against the parent-observed runtime resolution."""
from importlib.metadata import distributions
from pathlib import Path
import re


def normalize(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def verify():
    lock = Path(__file__).resolve().parents[1] / "requirements-qualification.txt"
    expected = dict(line.split("==", 1) for raw in lock.read_text().splitlines()
                    if (line := raw.strip()) and not line.startswith("#"))
    expected = {normalize(name): version for name, version in expected.items()}
    actual = {normalize(d.metadata["Name"]): d.version for d in distributions()}
    mismatch = {name: (version, actual.get(name)) for name, version in expected.items()
                if actual.get(name) != version}
    extras = set(actual) - set(expected) - {"pip", "setuptools", "wheel", "kirion-skill-smith"}
    if mismatch or extras:
        raise SystemExit(f"Dependency resolution mismatch: {mismatch}; extras={sorted(extras)}")
    print(f"Runtime version inventory matched: {len(expected)} pinned distributions")


if __name__ == "__main__":
    verify()
