"""Compare runs of the Clinic Bell example with its answers: python examples/score.py RUN_FOLDER..."""
import json, pathlib, sys

answers = json.loads((pathlib.Path(__file__).parent / "clinic-bell/answers.json").read_text(encoding="utf-8"))
words = {"fallback_channel": "fallback", "backup_phones": "backup", "pt": "portuguese"}
for run in sys.argv[1:]:
    r = json.loads((pathlib.Path(run) / "result.json").read_text(encoding="utf-8"))
    seen = {" ".join([f["gap"]["title"], f["gap"]["docs_quote"], f["gap"]["tool_quote"]]): f["status"] for f in r["findings"]}
    print(f"{run}: {r['seconds']} s, ${sum(r['spent_usd'].values()):.2f}")
    for key in answers["planted_gaps"]:
        print(f"  planted {key}: " + (", ".join(v for k, v in seen.items() if words[key] in k.lower()) or "MISSED"))
    extra = {k: v for k, v in seen.items() if not any(w in k.lower() for w in words.values())}
    print("  anything else: " + ("; ".join(f"{v}: {k[:120]}" for k, v in extra.items()) or "none"))
