import os
import click
import mcmm
import mcmm.utils.cache as cache
from mcmm.utils.detectors import *
from mcmm.utils.installers import *
from mcmm.utils.manifest import write_manifest, restore_manifest
from mcmm.utils.sources import search as srch, parse_search_output, install as instl
from .utils.config import get_config

cfg = get_config()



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
@click.option("--raw", is_flag=True, default=False)
@click.option("-r", "--requirements", default=None, type=click.Path(file_okay=True))
@click.option("--online", is_flag=True, default=False,
              help="Resolve Modrinth project ids while writing the manifest.")
@click.pass_context
def list(ctx, target_dir, raw, requirements, online):
    """List all installed mods in current mods folder"""
    if target_dir is None:
        target_dir = ctx.obj['dir']
    mods_dir = find_mods_dir(target_dir)
    if mods_dir is None:
        click.echo("Could not find mods directory. Make sure it exists.")
        return

    if requirements:
        loader_raw = detect_modloader(target_dir)
        n = write_manifest(mods_dir, Path(requirements),
                           loader_raw.split()[0].lower() if loader_raw else None,
                           detect_client(target_dir), online)
        click.echo(f"{n} mods written to {requirements}")
        return

    if raw:
        mods = [entry.name for entry in os.scandir(mods_dir) if entry.is_file() and entry.name.endswith(".jar")]
        for mod in mods:
            click.echo(mod)
        return

    mods = listfunc(mods_dir)
    if not mods:
        click.echo(f"No mods detected at {mods_dir}")
        return
    widths = [max(len(row[j]) for row in mods) for j in range(len(mods[0]))]
    mods.insert(1, ['=' * (sum(widths) + 3 * (len(mods[0]) - 1))])
    click.echo(
        '\n'.join([' | '.join(item.ljust(widths[i]) for (i, item) in enumerate(row)) for row in mods]) + '\n' +
        f"{len(mods) - 2} total".rjust(sum(widths) + (len(mods[0]) - 1) * 3)
    )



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
            click.echo('\n'.join(cache.list() or ["Cache is empty"]))
        case "remove":
            if target is None:
                click.echo("Usage: mcmm cache remove <filename>")
                return
            cache.remove(target)
        case "purge":
            cache.purge()


@cli.command()
@click.argument("target", required=True, default=None)
@click.argument("modloader", required=False, default="any",
                type=click.Choice(["fabric", "forge", "neoforge", "quilt", "any"], case_sensitive=False))
@click.option("--mc-version", "-c", required=False, default='any', help="Specify Minecraft instance version")
@click.option("--dir", "-d", "target_dir", type=click.Path(exists=True, file_okay=False),
              default=None, help="Execute in provided directory.")
@click.option("--limit", "-l", default=cfg["general"]["default_limit"], help="How many rows to show")
@click.option("--offset", "-f", default=0, help="How many rows to skip")
@click.option("--suitable", "-s", default=False, is_flag=True, help="Show suitable mods only")
@click.pass_context
def search(ctx, target, modloader, mc_version, target_dir, limit, offset, suitable):
    """
    Search for available downloads of target
    """
    if target is None:
        click.echo("Provide a target to search")
        return
    if target_dir is None:
        temp = ctx.obj['dir']
        if temp is not None:
            target_dir = temp
    if suitable:
        if modloader == 'any':
            temp = detect_modloader(target_dir)
            if temp is not None:
                modloader = temp.split()[0].lower().strip()
            if modloader in ('vanilla', None):
                click.echo("Could not define currently used modloader. Try specifying it.")
                return
        if mc_version == 'any':
            mc_version = detect_client(target_dir)
            if mc_version is None:
                click.echo("Could not define current Minecraft instance version. Try specifying it with --mc-version")
                return

    click.echo(f"Looking up {target} for {modloader + (" modloader" if modloader == "any" else "")} (Minecraft {mc_version})...")
    click.echo(parse_search_output(srch(target, mc_version, modloader, suitable, limit, offset), suitable))

@cli.command()
@click.argument("target", required=False)
@click.argument("modloader", required=False, default=None,
                type=click.Choice(["fabric", "forge", "neoforge", "quilt"], case_sensitive=False))
@click.option("--mc-version", "-c", default=None, help="Specify Minecraft instance version")
@click.option("--mod-version", "-v", default=None, help="Specify mod version")
@click.option("--dir", "-d", "target_dir", type=click.Path(exists=True, file_okay=False),
              default=None, help="Execute in provided directory.")
@click.option("--requirements", "-r",
              type=click.Path(exists=True, dir_okay=False), default=None,
              help="Restore mods from manifest FILE instead of installing TARGET.")
@click.pass_context
def install(ctx, target, modloader, mc_version, mod_version, target_dir, requirements):
    """
    Install a mod with provided slug. Currently, Modrinth only.
    """
    target_dir = ctx.obj['dir'] if target_dir is None else target_dir
    mods_dir = find_mods_dir(target_dir)
    if mods_dir is None:
        click.echo("Could not find mods directory.")
        return

    if requirements:
        loader_raw = detect_modloader(target_dir)
        restore_manifest(Path(requirements), mods_dir,
                         loader_raw.split()[0].lower() if loader_raw else None,
                         detect_client(target_dir))
        return

    if target is None:
        click.echo("Provide a target or --requirements FILE.")
        return

    try:
        modloader = detect_modloader(target_dir).split()[0].lower() if modloader is None else modloader
        mc_version = detect_client(target_dir).split()[-1] if mc_version is None else mc_version
    except Exception as e:
        click.echo("Could not define modloader of client version. Try specifying it.")
        return
    if modloader is None:
        click.echo("Could not define currently used modloader. Try specifying it.")
        return
    if mc_version is None:
        click.echo("Could not define Minecraft instance version. Try specifying it.")
        return
    try:
        dependencies = instl(target, modloader, mc_version, mods_dir, mod_version)
        if dependencies:
            click.echo(f"There are {len(dependencies)} dependencies for this mod. Proceed with installation? [y/N] (Yes by default)")
            answer = input().lower()
            while answer not in ['y', 'n', '']:
                click.echo(f"There are {len(dependencies)} dependencies for this mod. Proceed with installation? [y/N] (Yes by default)")
                answer = input()
            if answer == 'n':
                return
            click.echo("Dependencies are currently unsupported") #TODO: Deps
    except (LookupError, RuntimeError) as e:
        click.echo(e)

@cli.command()
@click.argument("target", required=True)
@click.option("--dir", "-d", "target_dir", type=click.Path(exists=True, file_okay=False),
              default=None, help="Execute in provided directory.")
@click.pass_context
def uninstall(ctx, target, target_dir):
    """
    Remove the provided mod by ID or filename
    If ID provided, removes the first occurrence of it
    """
    if target_dir is None:
        target_dir = ctx.obj['dir']
    mods_dir = find_mods_dir(target_dir)
    if mods_dir is None:
        click.echo("Could not find mods directory. Make sure it exists.")
        return

    entries = [entry.path for entry in os.scandir(mods_dir) if entry.is_file() and entry.name.endswith(".jar")]
    mods = listfunc(mods_dir)
    if target in entries:
        os.remove(target)
        click.echo(f"{target} uninstalled successfully")
        return

    target_path = os.path.join(mods_dir, target)
    if target_path in entries:
        os.remove(target_path)
        click.echo(f"{target_path} uninstalled successfully")
        return

    for entry in entries:
        meta = read_mod_meta(entry)
        if meta.get("id") == target:
            os.remove(entry)
            click.echo(f"{entry} uninstalled successfully")
            return
    click.echo(f"Could not find {target}.")

def main():
    cli()

if __name__ == "__main__":
    main()
