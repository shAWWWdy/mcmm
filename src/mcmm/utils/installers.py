import json
import os
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

import click

from .detectors import find_default_minecraft_dir

CACHE_DIR = Path.home() / ".mcmm" / "cache" / "installers"
HEADER = "Mozilla/5.0 (compatible; mcmm/0.1)"


def setup_modloader(modloader: str, mc_version: str, modloader_version: str | None = None, silent: bool | None = None, server:bool|None = None, path:str | None = None):
    """
    Downloads modloader installer and opens it.

    :param modloader: Modloader ID (fabric, forge, neoforge, quilt)
    :param mc_version: Minecraft client version
    :param modloader_version: Specify version of modloader if needed
    :param silent: If True, modloader installation will not invoke its GUI
    :param server: If True, will server will be installed instead of client
    :param path: Path to install server into
    """
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if not path:
        path = os.getcwd()
    else:
        path = os.path.abspath(os.path.expanduser(path))
        if server:
            os.makedirs(path, exist_ok=True)

    match modloader.lower():
        case "fabric":
            __setup_fabric(mc_version, modloader_version, silent, server, path)
        case "forge":
            __setup_forge(mc_version, modloader_version, silent, server, path)
        case "neoforge":
            __setup_neoforge(mc_version, modloader_version, silent, server, path)
        case "quilt":
            __setup_quilt(mc_version, modloader_version, silent, server, path)


def download_file(url: str, save_path: Path, sha512: str | None = None, size: int | None = None) -> bool:
    """
    Downloads file optionally checking its sha key

    :param url:
    :param save_path:
    :param sha512: Expected sha512 key
    :param size:
    """
    import hashlib

    tmp = save_path.with_name(save_path.name + ".part")

    try:
        req = urllib.request.Request(url, headers={"User-Agent": HEADER})
        with urllib.request.urlopen(req, timeout=60) as response:
            if size is None:
                size = int(response.headers.get("Content-Length", 0))

            hasher = hashlib.sha512() if sha512 else None

            with open(tmp, "wb") as file:
                if size > 0:
                    # С прогресс-баром
                    with click.progressbar(
                            length=size,
                            label=save_path.name,
                            show_pos=True,
                            show_percent=True
                    ) as bar:
                        while chunk := response.read(8192):
                            file.write(chunk)
                            if hasher:
                                hasher.update(chunk)
                            bar.update(len(chunk))
                else:
                    while chunk := response.read(8192):
                        file.write(chunk)
                        if hasher:
                            hasher.update(chunk)

            if sha512 and hasher:
                actual = hasher.hexdigest()
                if actual != sha512:
                    click.echo(f"Hash mismatch: expected {sha512[:16]}..., got {actual[:16]}...")
                    tmp.unlink(missing_ok=True)
                    return False

            tmp.replace(save_path)
            return True

    except urllib.error.HTTPError as e:
        click.echo(f"Download failed: HTTP {e.code} {e.reason} — {url}")
    except Exception as e:
        click.echo(f"Download failed: {e}")

    tmp.unlink(missing_ok=True)
    return False


def __setup_fabric(mc_version: str, modloader_version: str | None, silent: bool | None, server:bool|None = None, path:str | None = None):
    versions_url = "https://meta.fabricmc.net/v2/versions/installer"
    try:
        with urllib.request.urlopen(urllib.request.Request(versions_url, headers={"User-Agent": HEADER})) as response:
            data = json.loads(response.read().decode())
            url = data[0]['url']
            installer_version = data[0]['version']
    except Exception as e:
        click.echo(f"Could not get installer URL: {e}")
        return

    filename = f"fabric-{installer_version}.jar"
    installer_path = CACHE_DIR / filename

    if installer_path.is_file():
        click.echo(f"Requirement already satisfied: fabric installer in {installer_path}")
    elif not download_file(url, installer_path):
        click.echo("Could not download fabric installer")
        return
    else:
        click.echo(f"Installer downloaded successfully in {installer_path}")

    command = ["java", "-jar", str(installer_path)]
    if silent:
        if server:
            command += ["server", "-mcversion", mc_version, "-dir"]
            if path:
                command += [path]
            else:
                command += [os.getcwd()]
        else:
            command += ["client", "-mcversion", mc_version]
        if modloader_version:
            command += ["-loader", modloader_version]
    subprocess.run(command)


def __setup_forge(mc_version: str, modloader_version: str | None, silent: bool | None, server:bool|None = None, path:str | None = None):
    versions_url = "https://files.minecraftforge.net/net/minecraftforge/forge/maven-metadata.json"
    download_url = "https://maven.minecraftforge.net/net/minecraftforge/forge/{ARTIFACT}/forge-{ARTIFACT}-installer.jar"
    try:
        with urllib.request.urlopen(urllib.request.Request(versions_url, headers={"User-Agent": HEADER})) as response:
            data: dict[str, list[str]] = json.loads(response.read().decode())

            builds = data.get(mc_version)
            if not builds:
                click.echo("Could not find suitable installer version.")
                return

            if modloader_version in (None, ""):
                artifact = builds[-1]
            else:
                want = f"{mc_version}-{modloader_version}"
                artifact = next((a for a in builds if a == want or a.startswith(want + "-")), None)
                if artifact is None:
                    click.echo(f"No Forge build {modloader_version} for Minecraft {mc_version}")
                    return
    except Exception as e:
        click.echo(f"Could not get installer URL: {e}")
        return

    download_url = download_url.replace("{ARTIFACT}", artifact)

    filename = f"forge-{artifact}-installer.jar"
    installer_path = CACHE_DIR / filename
    if installer_path.is_file():
        click.echo(f"Requirement already satisfied: forge installer in {installer_path}")
    elif not download_file(download_url, installer_path):
        click.echo("Could not download forge installer")
        return
    else:
        click.echo(f"Installer downloaded successfully in {installer_path}")

    command = ["java", "-jar", installer_path]
    if silent:
        if server:
            command.extend(["--installServer", path])
        else:
            mc_dir = find_default_minecraft_dir()
            if mc_dir is not None:
                command.extend(["--installClient", mc_dir])
            else:
                click.echo("Could not find default minecraft directory, installation aborted.")
                return
    subprocess.run(command, cwd=(path))


def __setup_neoforge(mc_version: str, modloader_version: str | None, silent: bool | None, server:bool|None = None, path:str | None = None):
    versions_url = "https://maven.neoforged.net/api/maven/versions/releases/net/neoforged/neoforge"
    download_url = "https://maven.neoforged.net/releases/net/neoforged/neoforge/{MODLOADER}/neoforge-{MODLOADER}-installer.jar"
    parts = mc_version.split(".")
    if parts[0] == "1":
        parts = parts[1:]
        while len(parts) < 2:
            parts.append("0")
    else:
        while len(parts) < 3:
            parts.append("0")
    mc_version_prefix = ".".join(parts) + "."

    if modloader_version is None or modloader_version == "":
        try:
            with urllib.request.urlopen(
                    urllib.request.Request(versions_url, headers={"User-Agent": HEADER})) as response:
                data: list[str] = json.loads(response.read().decode())['versions']  # Genuinely braindead version list
                for item in data[::-1]:
                    if item.startswith(mc_version_prefix) and "-" not in item and "+" not in item:
                        modloader_version = item
                        break
                else:
                    click.echo("Could not find suitable installer version.")
                    return
        except Exception as e:
            click.echo(f"Could not get installer URL: {e}")
            return

    filename = f"neoforge-{modloader_version}.jar"
    installer_path = CACHE_DIR / filename
    download_url = download_url.replace("{MODLOADER}", modloader_version)
    if installer_path.is_file():
        click.echo(f"Requirement already satisfied: {installer_path}")
    elif not download_file(download_url, installer_path):
        click.echo("Could not download neoforge installer")
        return
    else:
        click.echo(f"Neoforge installer successfully downloaded in {installer_path}")

    command = ["java", "-jar", installer_path]
    if silent:
        if server:
            command.extend(["--installServer", path])
        else:
            mc_dir = find_default_minecraft_dir()
            if mc_dir is not None:
                command.extend(["--installClient", mc_dir])
            else:
                click.echo("Could not find minecraft default directory, installation aborted")
                return
    subprocess.run(command, cwd=path)


def __setup_quilt(mc_version: str, modloader_version: str | None, silent: bool | None, server:bool|None = None, path:str | None = None):
    versions_url = "https://meta.quiltmc.org/v3/versions/installer"
    download_url = None
    try:
        with urllib.request.urlopen(urllib.request.Request(versions_url, headers={"User-Agent": HEADER})) as response:
            data = json.loads(response.read().decode())
            download_url = data[0]['url']
            installer_version = data[0]['version']
    except Exception as e:
        click.echo(f"Could not get installer URL: {e}")
        return

    filename = f"quilt-{installer_version}.jar"
    installer_path = CACHE_DIR / filename

    if installer_path.is_file():
        click.echo(f"Requirement already satisfied: {installer_path}")
    elif not download_file(download_url, installer_path):
        click.echo("Could not download quilt installer")
        return
    else:
        click.echo(f"Quilt installer downloaded successfully in {installer_path}")

    command = ['java', '-jar', installer_path]
    if silent:
        if server:
            command.extend(["install", "server", mc_version, f"--install-dir={path}"])
        else:
            command.extend(['install', 'client', mc_version])
        if modloader_version:
            command += ["-loader", modloader_version]
    subprocess.run(command)
