import json
import shutil
import subprocess
import urllib.request
from pathlib import Path
from .utils import __find_default_minecraft_dir
from .version_processors import __compare_versions

import click

CACHE_DIR = Path.home() / ".mcmm" / "cache" / "installers"
HEADER = "Mozilla/5.0 (compatible; mcmm/0.1)"


def setup_modloader(modloader: str, mc_version: str, modloader_version: str | None = None, silent: bool | None = None):
    """
    Downloads modloader installer and opens it.

    :param modloader: Modloader ID (fabric, forge, neoforge, quilt)
    :param mc_version: Minecraft client version
    :param modloader_version: Specify version of modloader if needed
    :param silent: If True, modloader installation will not invoke its GUI
    """
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    match modloader.lower():
        case "fabric":
            __setup_fabric(mc_version, modloader_version, silent)
        case "forge":
            __setup_forge(mc_version, modloader_version, silent)
        case "neoforge":
            __setup_neoforge(mc_version, modloader_version, silent)
        case "quilt":
            __setup_quilt(mc_version, modloader_version, silent)


def __download_file(url: str, save_path: Path) -> bool:
    tmp = save_path.with_name(save_path.name + ".part")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": HEADER})
        with urllib.request.urlopen(req, timeout=60) as response, open(tmp, "wb") as file:
            shutil.copyfileobj(response, file)
        tmp.replace(save_path)
        return True
    except urllib.error.HTTPError as e:
        click.echo(f"Download failed: HTTP {e.code} {e.reason} — {url}")
    except Exception as e:
        click.echo(f"Download failed: {e}")
    tmp.unlink(missing_ok=True)
    return False


def __setup_fabric(mc_version: str, modloader_version: str | None, silent:bool|None):
    url = "https://meta.fabricmc.net/v2/versions/installer"
    try:
        with urllib.request.urlopen(url) as response:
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
    elif not __download_file(url, installer_path):
        click.echo("Could not download fabric installer")
        return
    else:
        click.echo(f"Installer downloaded successfully in {installer_path}")

    command = ["java", "-jar", str(installer_path)]
    if silent:
        command += ["client", "-mcversion", mc_version]
        if modloader_version:
            command += ["-loader", modloader_version]
    subprocess.run(command)

def __setup_forge(mc_version: str, modloader_version:str|None, silent:bool|None):
    versions_url = "https://files.minecraftforge.net/net/minecraftforge/forge/maven-metadata.json"
    download_url = "https://maven.minecraftforge.net/net/minecraftforge/forge/{ARTIFACT}/forge-{ARTIFACT}-installer.jar"
    if modloader_version is None or modloader_version == "":
        try:
            with urllib.request.urlopen(urllib.request.Request(versions_url, headers={"User-Agent": HEADER})) as response:
                data:dict[str, list[str]] = json.loads(response.read().decode())
                if mc_version in data:
                    modloader_version = data[mc_version][-1]
                else:
                    click.echo("Could not find suitable installer version.")
                    return
        except Exception as e:
            click.echo(f"Could not get installer URL: {e}")
            return

    download_url = download_url.replace("{ARTIFACT}", modloader_version)



    filename = f"forge-{mc_version}-{modloader_version}.jar"
    installer_path = CACHE_DIR / filename
    if installer_path.is_file():
        click.echo(f"Requirement already satisfied: forge installer in {installer_path}")
    elif not __download_file(download_url, installer_path):
        click.echo("Could not download forge installer")
        return
    else:
        click.echo(f"Installer downloaded successfully in {installer_path}")

    command = ["java", "-jar", installer_path]
    if silent:
        mc_dir = __find_default_minecraft_dir()
        if mc_dir is not None:
            command.extend(["--installClient", mc_dir])
        else:
            click.echo("Could not find default minecraft directory, installation aborted.")
            return
    subprocess.run(command, cwd=CACHE_DIR)


def __setup_neoforge(mc_version: str, modloader_version: str | None, silent: bool | None):
    versions_url = "https://maven.neoforged.net/api/maven/versions/releases/net/neoforged/neoforge"
    download_url = "https://maven.neoforged.net/releases/net/neoforged/neoforge/{MODLOADER}/neoforge-{MODLOADER}-installer.jar"
    if __compare_versions(mc_version, "26.1") >= 0:
        mc_version_prefix = mc_version + ".0."
    else:
        mc_version_prefix = mc_version[mc_version.find('.') + 1:] + '.'

    if modloader_version is None or modloader_version == "":
        try:
            with urllib.request.urlopen(urllib.request.Request(versions_url, headers={"User-Agent":HEADER})) as response:
                data:list[str] = json.loads(response.read().decode())['versions']     # Genuinely braindead version list
                for item in data[::-1]:
                    if mc_version_prefix in item:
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
    elif not __download_file(download_url, installer_path):
        click.echo("Could not download neoforge installer")
        return
    else:
        click.echo(f"Neoforge installer successfully downloaded in {installer_path}")

    command = ["java", "-jar", installer_path]
    if silent:
        mc_dir = __find_default_minecraft_dir()
        if mc_dir is not None:
            command.extend(["--installClient", mc_dir])
        else:
            click.echo("Could not find minecraft default directory, installation aborted")
            return
    subprocess.run(command, cwd=CACHE_DIR)

def __setup_quilt(mc_version: str, modloader_version: str | None, silent: bool | None):
    versions_url = ""
    download_url = ""
    pass

