import os

import mcmm
import mcmm.utils.cache as cache
from mcmm.utils.detectors import *
from mcmm.utils.installers import *
from mcmm.utils.sources import search as srch


@click.group(invoke_without_command=True)
@click.option("--version", "-V", is_flag=True, help="Show version.")
@click.option("--dir", "-d", "target_dir", type=click.Path(exists=True, file_okay=False),
              default=None, help="Execute in provided directory.")
@click.pass_context
def cli(ctx, version, target_dir):
    """MCMM - MineCraft Mod Manager"""
    ctx.obj = dict()
    ctx.obj['dir'] = target_dir

    if version:
        click.echo(f"mcmm {mcmm.__version__} from {os.getcwd()}")
    if not version and ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@cli.command()
@click.option("--dir", "-d", "target_dir", type=click.Path(exists=True, file_okay=False),
              default=None, help="Execute in provided directory.")
@click.pass_context
def list(ctx, target_dir):
    """List all installed mods in current mods folder"""
    if target_dir is None:
        target_dir = ctx.obj['dir']
    mods_dir = find_mods_dir(target_dir)
    if mods_dir is None:
        click.echo("Could not find mods directory. Make sure it exists.")
        return
    mods = [entry.name for entry in os.scandir(mods_dir) if entry.is_file() and entry.name.endswith(".jar")]
    for mod in mods:
        click.echo(mod)


@cli.command()
@click.option("--dir", "-d", "target_dir", type=click.Path(exists=True, file_okay=False),
              default=None, help="Execute in provided directory.")
@click.pass_context
def dir(ctx, target_dir):
    """Show current mods path"""
    if target_dir is None:
        target_dir = ctx.obj['dir']
    mods_dir = find_mods_dir(target_dir)
    click.echo(mods_dir if mods_dir is not None else "Could not find mods directory. Make sure it exists.")


@cli.command()
@click.option("--dir", "-d", "target_dir", type=click.Path(exists=True, file_okay=False),
              default=None, help="Execute in provided directory.")
@click.pass_context
def client(ctx, target_dir):
    """Show current client version"""
    if target_dir is None:
        target_dir = ctx.obj['dir']
    client_v = detect_client(target_dir)
    click.echo("Minecraft " + client_v if client_v is not None else "Could not define Minecraft client version.")


@cli.command()
@click.option("--dir", "-d", "target_dir", type=click.Path(exists=True, file_okay=False),
              default=None, help="Execute in provided directory.")
@click.pass_context
def loader(ctx, target_dir):
    """Show current modloader and its version"""
    if target_dir is None:
        target_dir = ctx.obj['dir']
    loader_v = detect_modloader(target_dir)
    click.echo(loader_v if loader_v is not None else "Could not define modloader version. Consider downloading one.")


@cli.command()
@click.argument("modloader",
                type=click.Choice(["fabric", "forge", "neoforge", "quilt"], case_sensitive=False))
@click.option("--mc-version", default=None, help="Specify minecraft instance version.")
@click.option("--loader-version", help="Specify modloader version if needed. Will choose latest otherwise.")
@click.option("--silent", is_flag=True, help="Will pass arguments without opening the installer GUI")
@click.option("--server", is_flag=True, help="Will download server into provided location (current by default)")
@click.option("--dir", "-d", "target_dir", type=click.Path(exists=True, file_okay=False),
              default=None, help="Execute in provided directory.")
@click.pass_context
def setup(ctx, modloader, mc_version, loader_version, silent, server, target_dir):
    """Install specified modloader"""
    if target_dir is None:
        target_dir = ctx.obj['dir']
    if not mc_version:
        mc_version = detect_client(target_dir)
    if not mc_version:
        click.echo("Could not define current Minecraft instance version. Specify with --mc-version.")
        return

    click.echo(
        f"Installing {modloader} loader for Minecraft {mc_version} ({loader_version if loader_version else "latest"})")
    setup_modloader(modloader, mc_version, loader_version, silent, server, target_dir)


@cli.command(name="cache")
@click.argument("action", type=click.Choice(["dir", "list", "remove", "purge"], case_sensitive=False))
@click.argument("target", required=False, default=None)
def cache_func(action, target):
    """
    Manipulate util cache
    """
    match action:
        case "dir":
            click.echo(cache.dir())
        case "list":
            cache.list()
        case "remove":
            if target is None:
                click.echo("Usage: mcmm cache remove <filename>")
                return
            cache.remove(target)
        case "purge":
            cache.purge()


@cli.command()
@click.argument("target", required=True, default=None)
@click.argument("modloader", required=False, default=None,
                type=click.Choice(["fabric", "forge", "neoforge", "quilt"], case_sensitive=False))
@click.option("--mc-version", "-c", default=None, help="Specify Minecraft instance version")
@click.option("--loader-version", "-l", default=None, help="Specify modloader version")
@click.option("--dir", "-d", "target_dir", type=click.Path(exists=True, file_okay=False),
              default=None, help="Execute in provided directory.")
@click.pass_context
def search(ctx, target, modloader, mc_version, loader_version, target_dir):
    """
    Search for available downloads of target
    """
    if target is None:
        click.echo("Usage: mcmm search <target>")
        return
    if target_dir is None:
        temp = ctx.obj['dir']
        if temp is not None:
            target_dir = temp
    if modloader is None or loader_version is None:
        temp = detect_modloader(target_dir)
        if temp is not None:
            modloader = temp.split()[0].lower().strip() if modloader is None else modloader
            loader_version = temp.split()[-1].strip() if loader_version is None else loader_version
        if modloader is None or modloader == 'vanilla':
            click.echo("Could not define currently used modloader. Try specifying it.")
            return
        if loader_version is None:
            click.echo("Could not define current modloader version. Try specifying it with --loader-version")
    if mc_version is None:
        mc_version = detect_client(target_dir)
        if mc_version is None:
            click.echo("Could not define current Minecraft instance version. Try specifying it with --mc-version")
            return

    click.echo(f"Looking up {target} for {modloader} {loader_version} (Minecraft {mc_version})...")
    print(srch(target, mc_version, modloader))

if __name__ == "__main__":
    cli()
