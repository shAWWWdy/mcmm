import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.modrinth.com/v2"
HEADER = {"User-Agent": "mcmm/0.0.0 (https://github.com/shAWWWdy/mcmm)"}


def __get(path: str, params: dict | None = None):
    url = f"{API}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=HEADER)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode())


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
            row.append(f"{versions[0].ljust(6)} ... {versions[-1].rjust(6)}")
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


def get_versions(project: str, mc_version: str,
                 loader: str) -> list[dict]:
    params = {}
    if loader:
        params["loaders"] = json.dumps([loader])  # '["fabric"]'
    if mc_version:
        params["game_versions"] = json.dumps([mc_version])  # '["1.21.1"]'
    return __get(f"/project/{project}/version", params)

def __pick_version(versions: list[dict], wanted: str) -> dict:
    import re
    # 1. Точное совпадение по номеру или id — всегда приоритет
    for v in versions:
        if wanted in (v["version_number"], v["id"]):
            return v

    # 2. Подстрока с границами
    pattern = re.compile(r"(?<![\d.])" + re.escape(wanted) + r"(?!\d)")
    candidates = [v for v in versions if pattern.search(v["version_number"])]
    if not candidates:
        raise LookupError(f"No version matching {wanted}. Available: "
                          + ", ".join(v["version_number"] for v in versions))

    # 3. Среди совпавших предпочитаем релиз
    releases = [v for v in candidates if v["version_type"] == "release"]
    if releases:
        candidates = releases

    # 4. Всё ещё неоднозначно — не угадываем
    if len(candidates) > 1:
        raise LookupError("Ambiguous, be more specific: "
                          + ", ".join(v["version_number"] for v in candidates))
    return candidates[0]


def install(target: str, modloader: str, mc_version: str, target_dir: str,
            mod_version: str | None = None):
    from .installers import __download_file
    versions = [v for v in get_versions(target, mc_version, modloader)
                if v.get("status") == "listed"]
    if not versions:
        raise LookupError(f"No builds of {target} for {modloader} {mc_version}")

    if mod_version is not None:
        version = __pick_version(versions, mod_version)
    else:
        version = next((v for v in versions if v["version_type"] == "release"), versions[0])

    file = next((f for f in version["files"] if f.get("primary")), version["files"][0])
    dest = Path(target_dir) / file["filename"]

    if not __download_file(file["url"], dest):
        raise RuntimeError(f"Failed to download {file['filename']}")

    required = [d for d in version["dependencies"] if d["dependency_type"] == "required"]
    return version, file, dest, required
