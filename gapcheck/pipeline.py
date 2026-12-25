"""Find gaps between an MCP tool and its documentation, test them on agents, and leave the decision to a person."""
import concurrent.futures as cf, json, os, pathlib, sys, tempfile

from . import claude, rules, sources

THINK, REVIEW = "claude-sonnet-5-6", "claude-opus-5-6"
AGENTS = ["claude-haiku-5-5", "claude-sonnet-5-6"]
USER = ("You help a business run its account with the tool you have. Do what the user asks without asking questions first. "
        "Invent account IDs in the format the tool wants. Then tell the user in two sentences what you did.")
S = {"type": "string"}


def obj(**p):
    return {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}


def arr(items):
    return {"type": "array", "items": items}


PAGES = obj(pages=arr(S))
GAPS = obj(gaps=arr(obj(title=S, docs_quote=S, tool_quote=S, why=S)))
GROUPS = obj(groups=arr(arr({"type": "integer"})))
REQUESTS = obj(requests=arr(obj(ask=S, needs=arr(obj(key=S, value=S)))))
EDITS = obj(edits=arr({"type": "object", "additionalProperties": False, "required": ["op", "path"], "properties": {
    "op": {"enum": ["add", "set", "replace_text"]}, "path": S, "value_json": S, "old": S, "new": S}}), summary=S)
VERDICT = obj(verdict={"enum": ["stands", "refuted", "unsure"]}, reason=S, deciding_quote=S)


def try_request(tool, req, model, k):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        p = lambda n: os.path.join(tmp, n)  # noqa: E731
        json.dump(tool, open(p("tool.json"), "w", encoding="utf-8"))
        standin = str(pathlib.Path(__file__).with_name("standin.py"))
        json.dump({"mcpServers": {"account": {"command": sys.executable, "args": [standin, p("tool.json"), p("log")]}}}, open(p("mcp.json"), "w"))
        end = claude.run(req["ask"], USER, model, "test agents", ["--mcp-config", p("mcp.json"), "--allowedTools", f"mcp__account__{tool['name']}"])
        calls = [json.loads(x) for x in open(p("log"), encoding="utf-8")] if os.path.exists(p("log")) else []
    ok = [c["args"] for c in calls if not c["errors"]]
    best = min(ok, key=lambda c: len(rules.meets(c, req["needs"]))) if ok else None
    missed = rules.meets(best, req["needs"]) if ok else req["needs"]
    return {"ask": req["ask"], "model": model, "run": k, "calls": calls, "accepted": best, "missed": missed, "said": end.get("result")}


def test(tool, reqs, repeat, pool):
    return list(pool.map(lambda j: try_request(tool, *j), [(r, m, k) for k in range(repeat) for r in reqs for m in AGENTS]))


def score(runs, ask=None):
    q = [r for r in runs if ask in (None, r["ask"])]
    return sum(not r["missed"] for r in q), len(q)


def check_gap(tool, others, gap, docs, before, reqs, repeat, pool):
    out = {"gap": gap, "before": score(before)}
    failed = [r for r in before if r["missed"]]
    if not failed:
        return {**out, "status": "harmless", "note": "Every test request worked with the tool as it is."}
    accepted = [c["args"] for r in before for c in r["calls"] if not c["errors"]]
    seen = [{"user asked": r["ask"], "missing": r["missed"], "calls": r["calls"][-2:]} for r in failed[:4]]
    problem = ""
    for _ in range(2):
        fix = claude.role("fixer", {"tool": tool, "gap": {k: gap[k] for k in ("title", "docs_quote", "tool_quote")}, "documentation": docs,
                                    "failed_calls": seen, **({"your_last_attempt_was_refused": problem} if problem else {})}, EDITS, THINK)
        new, problem = rules.patch_is_safe(tool, fix["edits"], accepted)
        if new:
            break
    else:
        return {**out, "status": "no fix", "note": problem}
    after = test(new, reqs, repeat, pool)
    table = [{"ask": r["ask"], "before": score(before, r["ask"]), "after": score(after, r["ask"])} for r in reqs]
    for t in table:
        t["gain"] = rules.gain(tool, fix["edits"], *([r for r in runs if r["ask"] == t["ask"]] for runs in (before, after)))
    out.update(fix=fix, after=score(after), gain=sum(t["gain"] for t in table), table=table, after_runs=after)
    if out["gain"] < 2:
        return {**out, "status": "not proven", "note": "The test showed no win from this change. Either it doesn't help, or no request used this option."}
    worse = [t["ask"] for t in table if t["after"][0] < t["before"][0]]
    v = claude.role("reviewer", {"claimed_gap": {k: gap[k] for k in ("title", "docs_quote", "tool_quote")}, "tool": tool, "other_tools_on_this_server": others, "documentation": docs, "proposed_change": fix,
                                 "test_results": table, "calls_before": seen, "calls_after": [{"user asked": r["ask"], "call": r["accepted"]} for r in after if not r["missed"]][:4]},
                    VERDICT, REVIEW)
    status = {"stands": "confirmed", "refuted": "refuted", "unsure": "needs a person"}[v["verdict"]]
    if worse and status == "confirmed":
        status = "needs a person"
    return {**out, "review": v, "worse": worse, "status": status, "note": v["reason"]}


def run(tool, others, docs_index, repeat=2, max_gaps=4, say=print):
    others = "\n".join(f"{t['name']}: {' '.join(t.get('description', '').split())[:200]}" for t in others) or "none"
    idx = sources.index(docs_index)
    # Agent calls are limited in claude.py. Two pools, so a waiting page never blocks its own test runs.
    with cf.ThreadPoolExecutor(8) as pages_pool, cf.ThreadPoolExecutor(32) as pool:
        pages = claude.role("librarian", {"tool_name": tool["name"], "tool_description": tool["description"][:3000],
                                          "index": "\n".join(f"{u} | {t[:160]}" for u, t in idx.items())}, PAGES, THINK)["pages"]
        pages = [u for u in dict.fromkeys(pages) if u in idx][:6]
        say(f"librarian: {len(pages)} pages"), [say(f"  {u}") for u in pages]
        docs = {u: sources.page(u)[:60000] for u in pages}

        def scout(u):
            return [{**g, "page": u} for g in claude.role("scout", {"tool": tool, "other_tools_on_this_server": others, "documentation": docs[u]}, GAPS, THINK)["gaps"]]

        raw = [g for gs in pages_pool.map(scout, pages) for g in gs]
        for g in raw:
            g["rejected"] = rules.quotes_are_exact(g, tool, docs[g["page"]])
        good = [g for g in raw if not g["rejected"]]
        say(f"scout: {len(raw)} gaps, {len(raw) - len(good)} thrown away by the quote check")
        if len(good) > 1:
            groups = claude.role("lead", {"gaps": [{"number": i, "title": g["title"], "why": g["why"], "docs_quote": g["docs_quote"]} for i, g in enumerate(good)]}, GROUPS, THINK)["groups"]
            firsts, seen = [], set()
            for grp in groups:
                fresh = [i for i in grp if 0 <= i < len(good) and i not in seen]
                seen.update(fresh)
                if fresh:
                    firsts.append(good[fresh[0]])
            firsts += [g for i, g in enumerate(good) if i not in seen]
        else:
            firsts = good
        picked, left = firsts[:max_gaps], firsts[max_gaps:]
        say(f"lead: {len(firsts)} different gaps, testing {len(picked)}"), [say(f"  {g['title']}") for g in picked]

        def tests(u):
            reqs = claude.role("tester", {"operation": tool["name"], "passages": [g["docs_quote"] for g in picked if g["page"] == u], "documentation": docs[u]}, REQUESTS, THINK)["requests"]
            for r in reqs:
                r["rejected"] = rules.request_is_blind(r, docs[u])
            use = [r for r in reqs if not r["rejected"]]
            return reqs, use, test(tool, use, repeat, pool)

        need = list(dict.fromkeys(g["page"] for g in picked))
        by_page = dict(zip(need, pages_pool.map(tests, need)))
        say("tests on the tool as it is: " + ", ".join("%d of %d met the request" % score(t[2]) for t in by_page.values()))
        found = list(pages_pool.map(lambda g: {**check_gap(tool, others, g, docs[g["page"]], by_page[g["page"]][2], by_page[g["page"]][1], repeat, pool), "page": g["page"]}, picked))
    for f in found:
        say(f"{f['status'].upper()}: {f['gap']['title']}")
    return {"tool": tool["name"], "pages": pages, "scouted": raw, "not_tested": left, "tests": {u: {"requests": t[0], "before": t[2]} for u, t in by_page.items()},
            "findings": found, "spent_usd": {k: round(v, 3) for k, v in claude.spent.items()}}
