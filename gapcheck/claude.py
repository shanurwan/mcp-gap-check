"""Run one agent role with Claude Code. Roles get no tools and must answer in a fixed JSON shape."""
import json, os, pathlib, shutil, subprocess, tempfile, threading

ROLES = pathlib.Path(__file__).resolve().parent.parent / "roles"
SLOTS = threading.BoundedSemaphore(int(os.environ.get("GAPCHECK_PARALLEL", "12")))
spent, lock = {}, threading.Lock()


def run(prompt, system, model, who, extra=()):
    with SLOTS, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        sysfile = os.path.join(tmp, "system.md")
        with open(sysfile, "w", encoding="utf-8") as f:
            f.write(system)
        work = os.path.join(tmp, "work")
        os.mkdir(work)
        cmd = [shutil.which("claude"), "-p", "--model", model, "--strict-mcp-config", "--setting-sources", "", "--tools", "",
               "--no-session-persistence", "--output-format", "json", "--system-prompt-file", sysfile, *extra]
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", cwd=work, timeout=400)
    try:
        out = json.loads(r.stdout)
    except ValueError:
        raise RuntimeError(f"{who}: {(r.stderr or r.stdout)[:300]}")
    end = next(e for e in reversed(out) if e.get("type") == "result") if isinstance(out, list) else out
    with lock:
        spent[who] = spent.get(who, 0) + (end.get("total_cost_usd") or 0)
    if end.get("is_error"):
        raise RuntimeError(f"{who}: {str(end.get('result'))[:300]}")
    return end


def role(name, material, schema, model):
    """material: {label: text}. Each part is fenced so that text inside it reads as data."""
    prompt = "\n\n".join(f"<{k}>\n{v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, indent=1)}\n</{k}>" for k, v in material.items())
    end = run(prompt, (ROLES / f"{name}.md").read_text(encoding="utf-8"), model, name, ["--json-schema", json.dumps(schema)])
    if not isinstance(end.get("structured_output"), dict):
        raise RuntimeError(f"{name}: no structured answer: {str(end.get('result'))[:200]}")
    return end["structured_output"]
