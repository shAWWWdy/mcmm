# mcmm

Minecraft Mod Manager — a command-line tool to install, manage, inspect and search mods. Powered by Modrinth.

## Features

- **List installed mods** — metadata is read straight from the jars: Fabric, Quilt, Forge, NeoForge and legacy `mcmod.info` (1.7.10) are all supported
- **Detect your instance** — Minecraft version and modloader are resolved from launcher profiles
- **Search & install** mods from Modrinth with SHA-512 verification and atomic writes
- **Setup modloaders** — Fabric, Forge, NeoForge, Quilt; client or server
- **Reproducible setups** — freeze a mods folder into a requirements file and restore it anywhere: parallel downloads, hash-checked, idempotent

## Installation

### Standalone binary

Download the binary for your OS from [Releases](https://github.com/shAWWWdy/mcmm/releases).

**Windows** — put `mcmm.exe` anywhere on your `PATH` (or run it from its folder).

**Linux**
```bash
chmod +x mcmm
mv mcmm ~/.local/bin/
```

**macOS** — the binary is unsigned, so clear the quarantine flag once:
```bash
xattr -d com.apple.quarantine ./mcmm
chmod +x mcmm
mv mcmm ~/.local/bin/
```

### From source

Requires Python 3.11+.

```bash
git clone https://github.com/shAWWWdy/mcmm
cd mcmm
pip install -e .
```

Or run without installing (needs `click` and `rich`):

```bash
cd src
python -m mcmm --help
```

## Quick start

```bash
mcmm setup fabric --mc-version 1.21.1   # install a modloader (Java required)
mcmm search sodium --suitable           # search Modrinth, suitable for this instance
mcmm install sodium                     # install a mod
mcmm list                               # see what's installed
```

## Commands

| Command | Description |
|---|---|
| `mcmm dir` | Show the mods folder path |
| `mcmm client` | Show the instance's Minecraft version |
| `mcmm loader` | Show the modloader and its version |
| `mcmm list` | Table of installed mods. `--raw` for filenames only, `-r FILE` to write a requirements manifest, `--online` to resolve Modrinth project ids |
| `mcmm setup <loader>` | Install fabric / forge / neoforge / quilt. `--mc-version`, `--loader-version`, `--silent`, `--server` |
| `mcmm search <query>` | Search Modrinth. `-s` suitable only, `-l` limit, `-f` offset |
| `mcmm install <slug>` | Install a mod. `-c` Minecraft version, `-v` mod version. Or `-r FILE` to restore a manifest |
| `mcmm uninstall <id\|filename>` | Remove a mod by id or jar filename |
| `mcmm cache <action>` | Manage installer cache: `dir`, `list`, `remove <file>`, `purge` |

Every command accepts `--dir / -d` to target another instance:

```bash
mcmm list -d "E:\Games\MyInstance"
mcmm install iris -d "E:\Games\MyInstance"
```

## Reproducible setups

Freeze the current mods folder into a manifest:

```bash
mcmm list -r requirements.txt
mcmm list -r requirements.txt --online   # also resolve Modrinth project ids (one batch request)
```

```
# mcmm requirements v1
# instance	fabric	1.21.1
# id	slug	name	version	loader	mc	side	file	sha512
sodium	AANobbMI	Sodium	mc1.21.1-0.6.0	fabric	1.21.1	client	sodium-fabric-0.6.0.jar	2785909f…
BuildCraft|Core	-	BuildCraft	7.1.44	forge	1.7.10	both	BuildCraft-7.1.44.jar	9f3ab1c2…
```

Restore it into any instance:

```bash
mcmm install -r requirements.txt -d "E:\Games\FreshInstance"
```

Behavior:

- Files already present with a matching SHA-512 are **skipped** — re-running is safe
- Versions are resolved by hash in a single batch request, then downloaded **in parallel** with per-mod progress bars
- Every downloaded file is hash-verified before it lands in `mods/`
- If the manifest targets a different loader/MC version than the current instance, mcmm warns and asks for confirmation
- Mods that can't be fetched (not on Modrinth) are listed with name, version, filename and hash so you can find them manually

The manifest is plain TSV — diff it, commit it, share it.

## How mcmm finds your instance

mcmm reads `launcher_profiles.json` from the default `.minecraft` directory and matches profiles by `gameDir`. If no profile matches, it falls back to `.minecraft/mods`. Third-party launchers that keep profiles elsewhere are not detected — point mcmm at the instance with `--dir`.

## Current limitations (v0.1)

- **Modrinth only.** CurseForge and manual sources are not searched
- **Dependencies are not auto-installed.** Required deps are reported; install them yourself
- Serverside mods installations are currently unsupported
- Instance detection relies on the official launcher's profile file (see above)

## Development

Run tests (from `src/`):

```bash
python -m unittest discover -s tests -v
```

Build a standalone binary (from a clean venv with `click`, `rich`, `pyinstaller`):

```bash
# Windows
pyinstaller --onefile --name mcmm --clean --noconfirm --add-data "pyproject.toml;." src/launcher.py

# Linux / macOS (note the ':' separator)
pyinstaller --onefile --name mcmm --clean --noconfirm --add-data "pyproject.toml:." src/launcher.py
```

Cross-platform releases are built by GitHub Actions on version tags.
