"""Stand-in MCP server for one tool. It checks calls against the tool's published schema and logs them. It runs nothing."""
import json, sys

import jsonschema


def serve(tool_file, log_file):
    for s in (sys.stdin, sys.stdout):
        s.reconfigure(encoding="utf-8")
    with open(tool_file, encoding="utf-8") as f:
        tool = json.load(f)
    check = jsonschema.Draft202012Validator(tool["inputSchema"])
    for line in sys.stdin:
        m = json.loads(line)
        if m.get("id") is None:
            continue
        r = {}
        if m["method"] == "initialize":
            r = {"protocolVersion": m["params"]["protocolVersion"], "capabilities": {"tools": {}}, "serverInfo": {"name": "standin", "version": "0"}}
        elif m["method"] == "tools/list":
            r = {"tools": [{k: tool[k] for k in ("name", "description", "inputSchema")}]}
        elif m["method"] == "tools/call":
            args = m["params"].get("arguments") or {}
            errors = []
            for e in check.iter_errors(args):
                errors += [f"{'.'.join(map(str, x.absolute_path))}: {x.message[:200]}" for x in (e.context or [e])]
            errors = list(dict.fromkeys(errors))[:30]
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps({"args": args, "errors": errors}, ensure_ascii=False) + "\n")
            text = "Input validation error\n" + "\n".join(errors) if errors else '{"status": "ok", "id": "1"}'
            r = {"isError": bool(errors), "content": [{"type": "text", "text": text}]}
        print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": r}), flush=True)


if __name__ == "__main__":
    serve(*sys.argv[1:])
