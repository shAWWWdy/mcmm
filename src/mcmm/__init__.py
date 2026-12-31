import sys
import tomllib
from pathlib import Path

if getattr(sys, "frozen", False):
    _pyproject = Path(sys._MEIPASS) / "pyproject.toml"
else:
    _pyproject = Path(__file__).resolve().parents[2] / "pyproject.toml"

try:
    with open(_pyproject, "rb") as f:
        __version__ = tomllib.load(f)["project"]["version"]
except (OSError, KeyError):
    __version__ = "dev"