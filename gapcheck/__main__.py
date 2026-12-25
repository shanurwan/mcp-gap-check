import argparse, json, pathlib, sys, time

from . import pipeline, sources


def report(r):
    line = lambda s: "%d of %d" % tuple(s)  # noqa: E731
    out = [f"# {r['tool']}: {len(r['findings'])} gaps tested\n", "Nothing has been posted. Decide on each one with `python -m gapcheck decide`.\n"]
    for i, f in enumerate(r["findings"], 1):
        g = f["gap"]
        out += [f"## {i}. {g['title']}\n", f"**{f['status']}**. {f['note']}\n", f"Documentation ({f['page']}):\n\n> {g['docs_quote']}\n", f"Tool:\n\n> {g['tool_quote']}\n"]
        if "after" in f:
            out += ["| Request | Tool as it is | With the change | Won by the change |", "|---|---|---|---|"] + [f"| {t['ask']} | {line(t['before'])} | {line(t['after'])} | {t['gain']} |" for t in f["table"]]
            out += [f"| **All** | **{line(f['before'])}** | **{line(f['after'])}** | **{f['gain']}** |\n", f"Change: {f['fix']['summary']}\n", "```json", json.dumps(f["fix"]["edits"], indent=1, ensure_ascii=False), "```\n"]
        else:
            out += [f"Requests met with the tool as it is: {line(f['before'])}\n"]
    out += ["## Not tested\n"] + [f"- {g['title']}" for g in r["not_tested"]] + [f"- {g['title']} (thrown away: {g['rejected']})" for g in r["scouted"] if g["rejected"]]
    return "\n".join(out) + "\n"


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="gapcheck")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("run")
    a.add_argument("--tools", required=True, help="MCP server URL, or a JSON file with tool definitions")
    a.add_argument("--tool", required=True), a.add_argument("--docs", required=True, help="URL of the documentation's llms.txt")
    a.add_argument("--out", required=True), a.add_argument("--repeat", type=int, default=2), a.add_argument("--max-gaps", type=int, default=4)
    d = sub.add_parser("decide")
    d.add_argument("out"), d.add_argument("number", type=int), d.add_argument("decision", choices=["approve", "reject"]), d.add_argument("--why", required=True)
    a = p.parse_args()
    out = pathlib.Path(a.out)
    if a.cmd == "decide":
        r = json.loads((out / "result.json").read_text(encoding="utf-8"))
        with open(out / "decisions.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"gap": r["findings"][a.number - 1]["gap"]["title"], "decision": a.decision, "why": a.why}, ensure_ascii=False) + "\n")
        return
    out.mkdir(parents=True, exist_ok=True)
    tools = sources.load_tools(a.tools)
    tool = next(t for t in tools if t["name"] == a.tool)
    (out / "tool.json").write_text(json.dumps(tool, indent=1, ensure_ascii=False), encoding="utf-8")
    start = time.time()
    r = pipeline.run(tool, [t for t in tools if t is not tool], a.docs, a.repeat, a.max_gaps)
    r["seconds"] = round(time.time() - start)
    (out / "result.json").write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "report.md").write_text(report(r), encoding="utf-8")
    print(f"{r['seconds']} s, ${sum(r['spent_usd'].values()):.2f}. Read {out / 'report.md'}")


main()
