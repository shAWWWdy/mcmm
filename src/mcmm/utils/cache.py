import os
import click
from pathlib import Path

CACHE_DIR = Path.home() / ".mcmm" / "cache" / "installers"

def dir():
    return str(CACHE_DIR)

def list() -> list[str]:
    output = []
    for file in os.listdir(CACHE_DIR):
        if file.endswith(".jar"):
            output.append(file)
    return output

def remove(filename):
    target = (CACHE_DIR / filename).resolve()
    if not target.is_relative_to(CACHE_DIR):
        raise ValueError("Path traversal detected")
    target.unlink()

def purge():
    for filename in os.listdir(CACHE_DIR):
        remove(filename)