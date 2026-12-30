import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from .config import get_config

cfg = get_config()
API = cfg["modrinth"]["api_url"]
HEADER = {"User-Agent": cfg["modrinth"]["user_agent"]}


def __get(path: str, params: dict | None = None):
    url = f"{API}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=HEADER)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode())

def __post(path: str, body: dict):
    req = urllib.request.Request(API + path,
                                 data=json.dumps(body).encode("utf-8"),
                                 headers={**HEADER, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode())


def resolve_by_hashes(hashes: list[str]) -> dict:
    """sha512 -> version object from Modrinth."""
    if not hashes:
        return {}
    try:
        return __post("/version_files", {"hashes": hashes, "algorithm": "sha512"}) or {}
    except Exception:
        return {}


def search(query: str, mc_version: str, loader: str, suitable:bool,
           limit: int = 10, offset: int = 0, index: str = "relevance") -> dict:
    """
    Поиск проектов. Возвращает ответ API целиком: hits, total_hits, offset, limit.
    """
    facets = [["project_type:mod"]]
    if suitable:
        facets.append([f"versions:{mc_version}"])
        facets.append([f"categories:{loader}"])

    return __get("/search", {
        "query": query,
        "facets": json.dumps(facets),
        "limit": limit,
        "offset": offset,
        "index": index,
    })


"""
hits:
    project_id: str - Random string
    project_type: str - mod
    all_project_types:list[str] - list of types
    slug:str - id for download
    author:str - -//-
    author_id:str - Random string
    organization:str - -//-
    organisation_id:str - Random string
    title:str - Mod name
    description: str - -//-
    categories: list[str] - modloaders, type of mod
    display_categories: list[str] - -//-
    versions: list[str] - Supported MC versions
    downloads: int - -//-
    follows: int - -//-
    icon_url: str - -//-
    date_created: str - -//-
    date_modified:str - -//-
    latest_version:str - hash
    license:str - -//-
    client_side:str - Required or not
    server_side:str - Supported or not
    environment:list[str] - Convenient side definition
    disclosure_types:str - ?
    gallery: list[str] - -//-
    featured_gallery: list[str] - ?
    color: int - ?
"""


def parse_search_output(hits: dict, suitable:bool) -> str:
    if suitable:
        rows = [[h['title'], h['slug'], h['environment'][0]] for h in hits['hits']]
    else:
        rows = []
        for h in hits['hits']:
            row = [h['title'], h['slug'], h['environment'][0], ', '.join(h['display_categories'])]
            def version_key(version: str):
                core, _, suffix = version.replace("+", "-").partition("-")
                def parts(s):
                    return tuple((0, int(p)) if p.isdigit() else (1, p)
                                 for p in s.split(".") if p)
                return (core.split(".")[0].isdigit(),
                        parts(core),
                        not suffix,
                        parts(suffix.replace("-", ".")))
            versions:list[str] = sorted([v for v in h['versions'] if v.replace('.', '').isdigit()], key=version_key)
            if versions:
                row.append(f"{versions[0].ljust(6)} ... {versions[-1].rjust(6)}")
            else:
                row.append("Undefined")
            rows.append(row)

    if not rows:
        return "Nothing found"

    if suitable:
        rows.insert(0, ['Title', 'Slug', 'Environment'])
    else:
        rows.insert(0, ['Title', 'Slug', 'Environment', 'Categories', 'Versions'])


    widths = [max(len(row[j]) for row in rows) for j in range(len(rows[0]))]
    rows.insert(1, ['=' * (sum(widths) + 3 * (len(rows[0]) - 1))])
    return '\n'.join(
        ' | '.join(cell.ljust(widths[j]) for j, cell in enumerate(row)).rstrip()
        for row in rows
    ) + "\n" + f"{len(rows) - 2} shown".rjust((sum(widths) + 3 * (len(rows[0]) - 1)))


def get_versions(slug: str, mc_version: str, loader: str) -> list[dict]:
    params = {}
    if loader:
        params["loaders"] = json.dumps([loader])
    if mc_version:
        params["game_versions"] = json.dumps([mc_version])
    return __get(f"/project/{slug}/version", params)


def install(target: str, modloader: str, mc_version: str, target_dir: str,
            mod_version: str | None = None):
    from .installers import download_file
    from .installers import download_file
    from rich.progress import Progress, BarColumn, DownloadColumn, TextColumn, TimeRemainingColumn, TransferSpeedColumn

    versions = [v for v in get_versions(target, mc_version, modloader) if v.get("status") == "listed"
                and v.get('version_type') == 'release']
    if not versions:
        raise LookupError(f"No builds of {target} for {modloader} {mc_version}")
    if mod_version is not None:
        versions = list(filter(lambda v: v['version_number'] == mod_version, versions))
        if not versions:
            raise LookupError(f"No builds of {target} {mod_version} for {modloader} {mc_version}")
        version = versions[0]
    else:
        version = versions[0]
    if version is None:
        raise LookupError(f"No builds of {target} {mod_version} for {modloader} {mc_version}")

    file = next((f for f in version["files"] if f.get("primary")), version["files"][0])
    dest = Path(target_dir) / file["filename"]

    with Progress(
            TextColumn("[bold cyan]{task.description}"),
            BarColumn(),
            DownloadColumn(),
            TransferSpeedColumn(),
            TimeRemainingColumn()
    ) as progress:
        task = progress.add_task(file["filename"], total=file.get("size"))

        def hook(n):
            progress.update(task, advance=n)

        if not download_file(file["url"], dest, file["hashes"].get("sha512"), hook=hook):
            raise RuntimeError(f"Failed to download {file['filename']}")

    required = [d for d in version["dependencies"] if d["dependency_type"] == "required"]
    return required
