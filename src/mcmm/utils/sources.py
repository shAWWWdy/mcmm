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

def search(query: str, mc_version: str | None = None, loader: str | None = None,
           limit: int = 10, offset: int = 0, index: str = "relevance") -> dict:
    """
    Поиск проектов. Возвращает ответ API целиком: hits, total_hits, offset, limit.
    Исключения намеренно не глушим — их обрабатывает CLI.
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