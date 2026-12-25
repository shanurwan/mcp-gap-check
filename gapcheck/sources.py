"""Read tool definitions and documentation. Read-only: this never calls a tool on the server."""
import hashlib, json, pathlib, re, urllib.parse, urllib.request

CACHE = pathlib.Path(".cache")


def http(url, body=None, headers=None):
    req = urllib.request.Request(url, data=body and json.dumps(body).encode(), headers={"User-Agent": "mcp-gap-check", **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8"), r.headers


def list_tools(url):
    h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    init = {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "mcp-gap-check", "version": "0.1"}}
    _, got = http(url, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": init}, h)
    if got.get("mcp-session-id"):
        h["mcp-session-id"] = got["mcp-session-id"]
    http(url, {"jsonrpc": "2.0", "method": "notifications/initialized"}, h)
    tools, cursor, n = [], None, 2
    while True:
        text, _ = http(url, {"jsonrpc": "2.0", "id": n, "method": "tools/list", "params": {"cursor": cursor} if cursor else {}}, h)
        lines = [x[5:] for x in text.splitlines() if x.startswith("data:")] or [text]
        result = next(m["result"] for m in map(json.loads, lines) if m.get("id") == n)
        tools += result["tools"]
        cursor, n = result.get("nextCursor"), n + 1
        if not cursor:
            return tools


def load_tools(where):
    if where.startswith("http"):
        return list_tools(where)
    data = json.loads(pathlib.Path(where).read_text(encoding="utf-8"))
    return data if isinstance(data, list) else data.get("tools") or [data]


def page(url):
    if not url.startswith("http"):
        return pathlib.Path(url).read_text(encoding="utf-8")
    f = CACHE / (hashlib.sha256(url.encode()).hexdigest()[:16] + ".md")
    if not f.exists():
        CACHE.mkdir(exist_ok=True)
        f.write_text(http(url)[0], encoding="utf-8")
    return f.read_text(encoding="utf-8")


def index(url):
    """Parse an llms.txt file, on the web or on disk, into {address: title and summary}."""
    join = (lambda u: urllib.parse.urljoin(url, u)) if url.startswith("http") else (lambda u: (pathlib.Path(url).parent / u).as_posix())
    return {join(u): f"{t}: {rest.strip(': ')}" for t, u, rest in re.findall(r"\[([^\]]+)\]\(([^)\s]+)\)([^\n]*)", page(url)) if not u.endswith("llms.txt")}
