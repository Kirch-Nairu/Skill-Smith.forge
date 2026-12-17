"""Launch the isolated server without writing protocol noise to stdout."""
from pathlib import Path
from importlib.util import find_spec
import subprocess
import sys


def environment_python(root: Path) -> Path:
    windows = root / ".venv" / "Scripts" / "python.exe"
    posix = root / ".venv" / "bin" / "python"
    for candidate in (windows, posix):
        if candidate.is_file():
            return candidate
    if find_spec("mcp") is not None and find_spec("pydantic") is not None:
        return Path(sys.executable)
    raise FileNotFoundError(
        "Skill Smith is not set up. Run: python scripts/setup.py "
        "(or python3 scripts/setup.py) from the plugin directory."
    )


def main() -> int:
    root = Path(__file__).resolve().parent
    try:
        python = environment_python(root)
    except FileNotFoundError as error:
        print(error, file=sys.stderr)
        return 2
    return subprocess.call([str(python), str(root / "server.py")], cwd=root)


if __name__ == "__main__":
    raise SystemExit(main())
