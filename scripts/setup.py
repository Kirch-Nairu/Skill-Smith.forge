"""Create an isolated Python environment for the local MCP server."""
from pathlib import Path
import subprocess
import sys
import venv


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    if sys.version_info < (3, 11):
        print("Python 3.11 or newer is required", file=sys.stderr)
        return 2
    venv.create(root / ".venv", with_pip=True)
    if sys.platform == "win32":
        python = root / ".venv" / "Scripts" / "python.exe"
    else:
        python = root / ".venv" / "bin" / "python"
    return subprocess.call([str(python), "-m", "pip", "install", str(root)], cwd=root)


if __name__ == "__main__":
    raise SystemExit(main())
