# mcp-gap-check

A team of agents that compares an MCP tool with its company's documentation, finds what the tool can't do, and tests a fix. Code enforces the rules, and a person decides what happens to each finding.

It's for people who maintain an MCP server. When a tool lacks an option, an agent often doesn't fail. It does something close to the request, and nobody sees an error.

A real example: [360dialog-mcp-server #55](https://github.com/360Dialog-berlin/360dialog-mcp-server/issues/55). I first found that gap by hand. Then I ran this team on the same tool without telling it what to look for, and it found the gap in 3 of 3 runs.

## The team

| Role | Job | Rule enforced by code |
|---|---|---|
| Librarian | Picks the documentation pages for the tool | Can only pick pages from the index |
| Scout, one per page | Lists what the page documents and the tool can't do | Both quotes must exist word for word, or the gap is dropped |
| Lead | Merges duplicates, worst first | Can't lose a gap |
| Tester | Writes requests a customer would type | Never sees the tool or the suspected gap. A request that gives away a field name is dropped |
| Test agents | Carry out the requests with two models | Use a stand-in server that checks each call against the schema and runs nothing |
| Fixer | Proposes the smallest change | Must accept every call that worked before, and can't allow unknown fields |
| Reviewer | Tries to prove the finding wrong | Gets the evidence, but not the scout's reasoning |
| You | Approve or reject | Nothing is posted anywhere |

The instructions are in [`roles/`](roles), and the rules are in [`gapcheck/rules.py`](gapcheck/rules.py).

A change only gets credit for a call that the original tool would have refused. Otherwise the agent could have made the same call all along, and the win is luck.

## Try it

You need Python 3.12 or newer and [Claude Code](https://code.claude.com), signed in. This runs the made-up example in `examples/clinic-bell`. It takes a few minutes and used about $0.80 of model time per run.

```
pip install -r requirements.txt
python -m gapcheck run --tools examples/clinic-bell/tools.json --tool create_reminder --docs examples/clinic-bell/docs/llms.txt --out runs/example --max-gaps 6
python examples/score.py runs/example
```

Here is [a report from one run](examples/clinic-bell/sample-report.md). For your own server:

```
python -m gapcheck run --tools https://example.com/mcp --tool create_thing --docs https://docs.example.com/llms.txt --out runs/mine
python -m gapcheck decide runs/mine 1 approve --why "checked against our API"
```

It reads the tool list from the server and never calls a tool there. A run on one large tool cost $4.49. Claude Code can include your account email in what it sends to the model, so read a report before you share it.

## How well it works

The example has three planted gaps and three traps: a removed field, an option another tool handles, and an option of a different operation. Results of three runs:

| | Result |
|---|---|
| Planted gaps found | 9 of 9 |
| Planted gaps proven by the test | 7 of 9 |
| Traps reported as gaps | 0 of 9 |

I improved the tool on this same example before these runs, so expect it to do worse on a server it hasn't seen.

## What went wrong while building it

- **Correct calls were marked as failures.** The first scorer compared nested values as text, so a working fix scored 0. The reviewer agent questioned the result, and saved calls confirmed it.
- **An unrelated fix got credit.** Agents wrote a phone number with `+` in one round and without it in the next. That is why a win now needs a call that the original tool refuses.
- **A gap was confirmed without a test behind it.** No request had used the option. Now that is reported as "not proven".
- **The fixer couldn't raise a limit.** It could add fields and change text, but not replace a number.

## Limits

- A confirmed gap means the documentation and the tool's schema disagree, and agents do better with the change. It doesn't show that the real API accepts the call.
- If the documentation is wrong, the finding is wrong too.
- The tester is told which passages to cover, but not why.
- "Not proven" can be a real gap. Read those as well.
- It needs documentation with an `llms.txt` index.
