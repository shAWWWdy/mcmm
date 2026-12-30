import json
import os
import platform
from datetime import datetime
from typing import cast
import zipfile
import tomllib

from .version_processors import *


def find_default_minecraft_dir() -> str | None:
    system = platform.system()
    minecraft_dir = None

    if system == "Windows":
        appdata = os.environ.get("APPDATA")
        if appdata:
            minecraft_dir = os.path.join(appdata, ".minecraft")
    elif system == "Darwin":
        minecraft_dir = os.path.expanduser("~/Library/Application Support/minecraft")
    elif system == "Linux":
        minecraft_dir = os.path.expanduser("~/.minecraft")

    return minecraft_dir


def __get_latest_version() -> str:
    """
    Finds version manifest file in default minecraft directory and reads the latest version tag.
    """
    minecraft_dir = find_default_minecraft_dir()
    if minecraft_dir is None:
        return ""
    latest = ""
    try:
        with open(os.path.join(minecraft_dir, "versions", "version_manifest_v2.json"), 'r') as file:
            vers = json.load(file)
            latest = vers['latest']['release']
    except Exception:
        pass
    return latest


def __process_raw_client_version(raw_version: str) -> str | None:
    actual_version = None
    if raw_version == 'latest-release':
        actual_version = __get_latest_version()
    elif 'fabric' in raw_version.lower():
        actual_version = process_fabric_client(raw_version)
    elif 'forge' in raw_version.lower():
        actual_version = process_forge_client(raw_version)
    elif 'neoforge' in raw_version.lower():
        actual_version = process_neoforge_client(raw_version)
    elif 'quilt' in raw_version.lower():
        actual_version = process_quilt_client(raw_version)
    elif raw_version is not None:
        actual_version = process_vanilla_client(raw_version)

    return actual_version


def __process_raw_modloader_version(raw_version: str) -> str | None:
    actual_version = None
    if raw_version == 'latest-release':
        actual_version = "Vanilla Minecraft " + __get_latest_version()
    elif 'fabric' in raw_version.lower():
        actual_version = process_fabric_loader(raw_version)
    elif 'forge' in raw_version.lower():
        actual_version = process_forge_loader(raw_version)
    elif 'neoforge' in raw_version.lower():
        actual_version = process_neoforge_loader(raw_version)
    elif 'quilt' in raw_version.lower():
        actual_version = process_quilt_loader(raw_version)
    elif raw_version is not None:
        actual_version = process_vanilla_loader(raw_version)

    return actual_version


def find_mods_dir(target_path: str | None = None) -> str | None:
    """
    Returns mods/ directory. If run in minecraft profile folder, returns its folder.
    If not, searches for .minecraft/mods/ or provides None

    :param  target_path: (Optional) Path for funciton to be executed in.
    """
    mods_dir = None
    cwd = target_path if target_path is not None else os.getcwd()
    minecraft_dir = find_default_minecraft_dir()

    try:
        with open(os.path.join(minecraft_dir, "launcher_profiles.json"), 'r') as file:
            profiles = json.load(file)['profiles']
            for key in profiles.keys():
                profile = profiles[key]
                if 'gameDir' in profile.keys() and profile['gameDir'] in cwd:
                    return os.path.join(profile['gameDir'], "mods")
    except Exception:
        pass

    if minecraft_dir:
        mods_dir = os.path.join(minecraft_dir, "mods")

    return mods_dir


def detect_client(target_path: str | None = None) -> str | None:
    """
    Return current Minecraft instance version.
    If multiple instances are present in the same directory, the last used profile will be chosen.
    If not defined, then None.

    :param  target_path: (Optional) Path to be executed in.
    """
    current_dir: str | None = target_path if target_path is not None else find_mods_dir(target_path)
    if current_dir is None:
        return None
    minecraft_dir = find_default_minecraft_dir()
    if minecraft_dir is None:
        return None
    try:
        with open(os.path.join(minecraft_dir, "launcher_profiles.json"), 'r') as file:
            profiles = json.load(file)['profiles']
            last_used_version: str | None = None
            if minecraft_dir in current_dir:
                candidates = list(filter(lambda x: 'gameDir' not in x, profiles.values()))
            else:
                candidates = list(filter(lambda x: 'gameDir' in x
                                                   and x['gameDir'] in current_dir, profiles.values()))
            candidates = sorted(candidates, key=lambda x: x['lastUsed'])
            last_used_version = candidates[-1]['lastVersionId'] if len(candidates) > 0 else None
    except Exception:
        pass

    if last_used_version is not None:
        return __process_raw_client_version(last_used_version)
    return last_used_version


def detect_modloader(target_path: str | None = None) -> str | None:
    """
    Return current modloader and its version.
    If not defined, then None.

    :param  target_path: (Optional) Path to be executed in.
    """
    current_dir: str | None = target_path if target_path is not None else find_mods_dir(target_path)
    if current_dir is None:
        return None
    minecraft_dir = find_default_minecraft_dir()
    if minecraft_dir is None:
        return None
    try:
        with open(os.path.join(minecraft_dir, "launcher_profiles.json"), 'r') as file:
            profiles = json.load(file)['profiles']
            last_used_version: str | None = None
            if minecraft_dir in current_dir:
                candidates = list(filter(lambda x: 'gameDir' not in x, profiles.values()))
            else:
                candidates = list(filter(lambda x: 'gameDir' in x
                                                   and x['gameDir'] in current_dir, profiles.values()))
            candidates = sorted(candidates, key=lambda x: x['lastUsed'])
            last_used_version = candidates[-1]['lastVersionId'] if len(candidates) > 0 else None
    except Exception:
        pass

    if last_used_version is not None:
        return __process_raw_modloader_version(last_used_version)
    return last_used_version


def __manifest_version(z: zipfile.ZipFile) -> str | None:
    try:
        text = z.read("META-INF/MANIFEST.MF").decode("utf-8", errors="replace")
    except KeyError:
        return None
    for line in text.splitlines():
        if line.startswith("Implementation-Version:"):
            return line.split(":", 1)[1].strip()
    return None


def read_mod_meta(path:str):
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            if "fabric.mod.json" in names:
                data = json.loads(z.read("fabric.mod.json").decode("utf-8", errors="replace"), strict=False)
                return {
                    "id": data.get("id", "Undefined"),
                    "name": data.get("name") or data.get("id", "Undefined"),
                    "version": data.get("version", "Undefined"),
                    "loader": "fabric",
                    "mc": data.get("depends", {}).get("minecraft", "Undefined"),
                    "side": data.get("environment", "*").replace("*", "both")
                }
            if "quilt.mod.json" in names:
                data = json.loads(z.read("quilt.mod.json").decode("utf-8", errors="replace"),
                                  strict=False).get("quilt_loader", {})
                deps = {x.get("id"): x.get("versions")
                        for x in data.get("depends", []) if isinstance(x, dict)}
                md = data.get("metadata", {})
                return {"id": data.get("id", "Undefined"),
                        "name": md.get("name") or data.get("id", "Undefined"),
                        "version": data.get("version", "Undefined"),
                        "loader": "quilt",
                        "mc": deps.get("minecraft", "Undefined"),
                        "side": md.get("environment", "*").replace("*", "both").lower()}
            for name, loader in (("META-INF/neoforge.mods.toml", "neoforge"),
                                  ("META-INF/mods.toml", "forge")):
                if name not in names:
                    continue
                data = tomllib.loads(z.read(name).decode("utf-8", errors="replace"))
                mod = (data.get("mods") or  [{}])[0]
                mid = mod.get("modId", "Undefined")
                version = mod.get("version", "Undefined")
                if version.startswith("${"):
                    version = __manifest_version(z) or "Undefined"
                mc, side = None, "both"
                for dep in data.get("dependencies", {}).get(mid, []):
                    if isinstance(dep, dict) and dep.get("modId") == "minecraft":
                        mc = dep.get("versionRange", "Undefined")
                        if "extension" in mc:
                            mc = "Undefined"
                        side = dep.get("side", "both")
                return {"id": mid,
                        "name": mod.get("displayName", "Undefined") or mid,
                        "version": version,
                        "loader": loader,
                        "mc": mc or "Undefined",
                        "side": side.lower()}
            if "mcmod.info" in names:
                raw = json.loads(z.read("mcmod.info").decode("utf-8", errors="replace"), strict=False)
                items = raw.get("modList", []) if isinstance(raw, dict) else raw
                m = items[0] if items else {}
                return {"id": m.get("modid", "Undefined"),
                        "name": m.get("name", "Undefined") or m.get("modid", "Undefined"),
                        "version": m.get("version", "Undefined"),
                        "loader": "forge",
                        "mc": m.get("mcversion", "Undefined").replace("extension 'minecraft' property 'mcVersion'", "Undefined"),
                        "side": m.get("side", "both")}
    except (zipfile.BadZipFile, OSError, ValueError, tomllib.TOMLDecodeError) as e:
        pass
    return {"id": "Undefined",
            "name": "Undefined",
            "version": "Undefined",
            "loader": "Undefined",
            "mc": "Undefined",
            "side": "Undefined"}

def listfunc(target_dir:str):
    mods = [entry.path for entry in os.scandir(target_dir) if entry.is_file() and entry.name.endswith(".jar")]
    rows = []
    for mod in mods:
        try:
            data = read_mod_meta(mod)
        except Exception as e:
            data = {"id": "Undefined",
                    "name": "Undefined",
                    "version": "Undefined",
                    "loader": "Undefined",
                    "mc": "Undefined",
                    "side": "Undefined"}
        rows.append([data.get("id"), data.get("name"), data.get("version"),
                     data.get("loader"), data.get("mc"), data.get("side")])
    if rows:
        rows.insert(0, ["ID", "Name", "Version", "Loader", "Client version", "Side"])
    return rows
