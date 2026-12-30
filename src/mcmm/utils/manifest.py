"""
This file is fully generated with AI. I didn't have the patience nor the time to afford writing it myself unfortunately
Whenever I feel like, I will rewrite it with my bare hands
"""

import hashlib
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import click

from .detectors import read_mod_meta
from .installers import download_file
from .sources import get_versions, resolve_by_hashes
from rich.progress import (Progress, BarColumn, DownloadColumn, TextColumn,
                           TimeRemainingColumn, TransferSpeedColumn)
from .config import get_config

FIELDS = tuple(get_config()["manifest"]["fields"])
EMPTY = "-"


def sha512_of(path: Path) -> str:
    digest = hashlib.sha512()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            digest.update(chunk)
    return digest.hexdigest()


def _cell(value) -> str:
    s = str(value).strip() if value else ""
    if not s or s.lower() == "undefined":
        return EMPTY
    return s.replace("\t", " ").replace("\r", " ").replace("\n", " ")


def write_manifest(mods_dir: str, out: Path, loader: str | None, mc: str | None,
                   online: bool = False) -> int:
    rows = []
    for jar in sorted(Path(mods_dir).glob("*.jar")):
        meta = read_mod_meta(str(jar))
        rows.append({**{k: meta.get(k) for k in FIELDS[:-2]},
                     "slug": None, "file": jar.name, "sha512": sha512_of(jar)})

    if online and rows:
        found = resolve_by_hashes([r["sha512"] for r in rows])
        for r in rows:
            ver = found.get(r["sha512"])
            if ver:
                r["slug"] = ver.get("project_id")

    lines = ["# mcmm requirements v1",
             f"# instance\t{_cell(loader)}\t{_cell(mc)}",
             "# " + "\t".join(FIELDS)]
    lines += ["\t".join(_cell(r[k]) for k in FIELDS) for r in rows]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(rows)


def read_manifest(path: Path) -> tuple[dict, list[dict]]:
    instance, rows = {}, []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# instance\t"):
            _, loader, mc = (line.split("\t") + ["", ""])[:3]
            instance = {"loader": loader, "mc": mc}
            continue
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != len(FIELDS):
            click.echo(f"skipping malformed line: {line[:60]}", err=True)
            continue
        rows.append(dict(zip(FIELDS, parts)))
    return instance, rows


def __by_project(r: dict) -> dict | None:
    """Запасной путь: батч по хешам не сработал, но источник известен."""
    if r["slug"] == EMPTY:
        return None
    try:
        versions = get_versions(r["slug"],
                                None if r["mc"] == EMPTY else r["mc"],
                                None if r["loader"] == EMPTY else r["loader"])
    except Exception:
        return None
    for v in versions:
        for f in v["files"]:
            if f["hashes"].get("sha512") == r["sha512"]:
                return v
    return None


def __fetch_one(row, mods_dir, plan, progress, task_id, lock):
    url, filename, sha, size = plan[row["sha512"]]

    def hook(n):
        with lock:
            progress.update(task_id, advance=n)

    ok = download_file(url, Path(mods_dir) / filename, sha, hook=hook)
    with lock:
        progress.update(task_id, visible=False)
    return row, ("installed" if ok else "failed")


def restore_manifest(path: Path, mods_dir: str,
                     cur_loader: str | None, cur_mc: str | None, jobs: int = 4) -> None:
    instance, rows = read_manifest(path)
    if not rows:
        click.echo("Manifest is empty.")
        return

    want_loader, want_mc = instance.get("loader", EMPTY), instance.get("mc", EMPTY)
    if want_loader not in (EMPTY, _cell(cur_loader)) or want_mc not in (EMPTY, _cell(cur_mc)):
        click.echo(f"warning: manifest is for {want_loader} {want_mc}, "
                   f"current instance is {_cell(cur_loader)} {_cell(cur_mc)}")
        if not click.confirm("Continue anyway?", default=False):
            return

    todo, skipped = [], 0
    for r in rows:
        dest = Path(mods_dir) / r["file"]
        if dest.exists() and sha512_of(dest) == r["sha512"]:
            skipped += 1
        else:
            todo.append(r)
    if not todo:
        click.echo(f"done: 0 installed, {skipped} already present, 0 need manual download")
        return

    found = resolve_by_hashes([r["sha512"] for r in todo])
    plan, unresolved = {}, []
    for r in todo:
        ver = found.get(r["sha512"]) or __by_project(r)
        if ver is None:
            unresolved.append(r)
            continue
        f = next((x for x in ver["files"] if x.get("primary")), ver["files"][0])
        plan[r["sha512"]] = (f["url"], f["filename"],
                             f["hashes"].get("sha512") or r["sha512"], f.get("size", 0))

    downloadable = [r for r in todo if r["sha512"] in plan]

    results = []
    lock = threading.Lock()

    with Progress(TextColumn("[bold cyan]{task.description}"),
                  BarColumn(),
                  DownloadColumn(),
                  TransferSpeedColumn(),
                  TimeRemainingColumn()) as progress:
        # Создаём все tasks заранее в основном потоке
        tasks = {}
        for r in downloadable:
            label = f"{r['name']} {r['version']}"
            _, _, _, size = plan[r["sha512"]]
            with lock:
                tasks[r["sha512"]] = progress.add_task(label, total=size or None)

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            futs = [pool.submit(__fetch_one, r, mods_dir, plan, progress,
                                tasks[r["sha512"]], lock)
                    for r in downloadable]
            for fut in as_completed(futs):
                results.append(fut.result())

    counts = {"installed": 0, "failed": 0}
    for row, status in sorted(results, key=lambda x: x[0]["name"]):
        counts[status] += 1
        if status != "installed":
            click.echo(f"failed: {row['name']} {row['version']} ({row['file']})")
    for r in unresolved:
        click.echo(f"cannot fetch {r['name']} {r['version']} ({r['file']}) — "
                   f"not found on Modrinth; sha512:{r['sha512'][:16]}...", err=True)
    click.echo(f"done: {counts['installed']} installed, {skipped} already present, "
               f"{counts['failed']} failed, {len(unresolved)} need manual download")