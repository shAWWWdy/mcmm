import json
import os
import platform
from .version_processors import *
from datetime import datetime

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
    current_dir:str|None = target_path if target_path is not None else find_mods_dir(target_path)
    if current_dir is None:
        return None
    raw_version = None
    minecraft_dir = find_default_minecraft_dir()
    if minecraft_dir is None:
        return None
    try:
        with open(os.path.join(minecraft_dir, "launcher_profiles.json"), 'r') as file:
            profiles = json.load(file)['profiles']
            last_used_profile = None
            last_used_time = 0
            for profile in profiles.values():
                if 'lastUsed' in profile.keys() and profile['lastUsed']:
                    time = int(datetime.fromisoformat(profile['lastUsed']).timestamp() * 1000)
                    if time > last_used_time:
                        last_used_time = time
                        last_used_profile = profile['lastVersionId']
                if 'gameDir' in profile.keys() and profile['gameDir'] in current_dir:
                    raw_version: str = profile['lastVersionId']
                    break
            else:
                if last_used_profile is not None:
                    raw_version = last_used_profile
    except Exception:
        pass

    if raw_version:
        return __process_raw_client_version(raw_version)
    return raw_version


def detect_modloader(target_path: str | None = None) -> str | None:
    """
    Return current modloader and its version.
    If not defined, then None.

    :param  target_path: (Optional) Path to be executed in.
    """
    current_dir: str | None = target_path if target_path is not None else find_mods_dir(target_path)
    if current_dir is None:
        return None
    raw_version = None
    minecraft_dir = find_default_minecraft_dir()
    if minecraft_dir is None:
        return None
    try:
        with open(os.path.join(minecraft_dir, "launcher_profiles.json"), 'r') as file:
            profiles = json.load(file)['profiles']
            last_used_profile = None
            last_used_time = 0
            for profile in profiles.values():
                if 'lastUsed' in profile.keys() and profile['lastUsed']:
                    time = int(datetime.fromisoformat(profile['lastUsed']).timestamp() * 1000)
                    if time > last_used_time:
                        last_used_time = time
                        last_used_profile = profile['lastVersionId']
                if 'gameDir' in profile.keys() and profile['gameDir'] in current_dir:
                    raw_version: str = profile['lastVersionId']
                    break
            else:
                if last_used_profile is not None:
                    raw_version = last_used_profile
    except Exception:
        pass

    if raw_version:
        return __process_raw_modloader_version(raw_version)
    return raw_version
