import json
import urllib.request, urllib.error, urllib.parse

API = "https://api.modrinth.com/v2"
HEADER = {"User-Agent": "mcmm/0.0.0 (https://github.com/shAWWWdy/mcmm)"}

def __get(path: str, params: dict | None = None):
    url = f"{API}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=HEADER)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode())

def search(query: str, mc_version: str, loader: str,
           limit: int = 10, offset: int = 0, index: str = "relevance") -> dict:
    """
    Поиск проектов. Возвращает ответ API целиком: hits, total_hits, offset, limit.
    """
    facets = [["project_type:mod"]]
    if mc_version:
        facets.append([f"versions:{mc_version}"])
    if loader:
        facets.append([f"categories:{loader}"])

    return __get("/search", {
        "query": query,
        "facets": json.dumps(facets),
        "limit": limit,
        "offset": offset,
        "index": index,
    })

def resolve(name: str, mc_version: str | None = None, loader: str | None = None):
    """
    Ищет проект по имени. Возвращает (проект или None, список кандидатов).
    Нужна для install <name> — там нельзя угадывать при неоднозначности.
    """
    hits = search(name, mc_version, loader, limit=10)["hits"]
    if not hits:
        return None, []

    lowered = name.lower()
    for h in hits:
        if h["slug"].lower() == lowered or h["title"].lower() == lowered:
            return h, hits

    return (hits[0], hits) if len(hits) == 1 else (None, hits)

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


def parse_search_output(hits: dict) -> str:
    rows = [[h['title'], h['slug'], h['environment'][0]] for h in hits['hits']]
    if not rows:
        return "Nothing found"
    rows.insert(0, ['Title', 'Slug', 'Environment'])

    widths = [max(len(row[j]) for row in rows) for j in range(len(rows[0]))]
    rows.insert(1, ['='*(sum(widths) + 3 * (len(rows[0]) - 1))])
    return '\n'.join(
        ' | '.join(cell.ljust(widths[j]) for j, cell in enumerate(row)).rstrip()
        for row in rows
    ) + "\n" + f"{len(rows)} total".rjust((sum(widths) + 3 * (len(rows[0]) - 1)))
