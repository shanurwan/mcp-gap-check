"""The rules that agents can't talk their way around. Each returns a reason to reject, or None."""
import copy, json, re

import jsonschema


def squash(s):
    return re.sub(r"\s+", "", s.replace("\\", ""))


def quotes_are_exact(gap, tool, docs):
    for side, text in (("docs_quote", docs), ("tool_quote", json.dumps(tool, ensure_ascii=False) + tool.get("description", ""))):
        q = squash(gap[side])
        if len(q) < 8 or q not in squash(text):
            return f"{side} is not in the source"


def request_is_blind(req, docs):
    for n in req["needs"]:
        if n["key"] not in docs:
            return f"{n['key']} is not on the page"
        if "_" in n["key"] and n["key"].lower() in req["ask"].lower():
            return f"the request gives away the field name {n['key']}"
    return None if req["needs"] else "nothing to check"


def values(obj, key):
    if isinstance(obj, str) and obj.lstrip()[:1] in ("{", "["):
        try:
            obj = json.loads(obj)
        except ValueError:
            return
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == key:
                yield v
            yield from values(v, key)
    elif isinstance(obj, list):
        for v in obj:
            yield from values(v, key)


def parsed(v):
    if isinstance(v, str):
        try:
            return json.loads(v)
        except ValueError:
            pass
    return v


def norm(v):
    s = re.sub(r"\s+", " ", v if isinstance(v, str) else json.dumps(v)).strip().lower()
    phone = re.sub(r"[ ()-]", "", s)
    return phone.lstrip("+") if re.fullmatch(r"\+\d{7,15}", phone) else s  # +1 555 005-1310 and 15550051310 are the same number


def matches(got, want):
    """True if got holds everything in want. Extra fields are fine. List items must appear in the same order."""
    got, want = parsed(got), parsed(want)
    if isinstance(want, dict):
        return isinstance(got, dict) and all(k in got and matches(got[k], v) for k, v in want.items())
    if isinstance(want, list):
        rest = iter(got if isinstance(got, list) else [])
        return all(any(matches(g, w) for g in rest) for w in want)
    if isinstance(got, list):  # a single sample value inside the lists the API asks for
        return len(got) == 1 and matches(got[0], want)
    return not isinstance(got, dict) and norm(got) == norm(want)


def meets(call, needs):
    """Return the needs that the call misses."""
    return [n for n in needs if not any(matches(v, n["value"]) for v in values(call, n["key"]))]


def at(doc, pointer):
    for part in pointer.strip("/").split("/") if pointer.strip("/") else []:
        part = part.replace("~1", "/").replace("~0", "~")
        doc = doc[int(part)] if isinstance(doc, list) else doc[part]
    return doc


def apply(tool, edits):
    new = copy.deepcopy(tool)
    for e in edits:
        parent, _, last = e["path"].rpartition("/")
        spot = at(new, parent)
        if e["op"] == "add":
            v = json.loads(e["value_json"])
            if isinstance(spot, list):
                spot.append(v) if last == "-" else spot.insert(int(last), v)
            elif last in spot:
                raise ValueError(f"{e['path']} already exists")
            else:
                spot[last] = v
        elif e["op"] == "set":
            v, key = json.loads(e["value_json"]), int(last) if isinstance(spot, list) else last
            if isinstance(spot[key], (dict, list)) or isinstance(v, (dict, list)):
                raise ValueError(f"set only works on single values, not at {e['path']}")
            spot[key] = v
        else:
            old = at(new, e["path"])
            if old.count(e["old"]) != 1:
                raise ValueError(f"old text occurs {old.count(e['old'])} times at {e['path']}")
            spot[int(last) if isinstance(spot, list) else last] = old.replace(e["old"], e["new"])
    return new


def open_objects(schema):
    """Count object schemas that name their fields but also accept unknown ones."""
    n = 0
    if isinstance(schema, dict):
        n += "properties" in schema and schema.get("additionalProperties", True) is not False
        n += sum(open_objects(v) for v in schema.values())
    elif isinstance(schema, list):
        n += sum(open_objects(v) for v in schema)
    return n


def patch_is_safe(tool, edits, accepted_calls):
    """Apply the edits. Return (new tool, None) or (None, reason)."""
    if not 1 <= len(edits) <= 6:
        return None, "needs 1 to 6 edits"
    if any(not e["path"].startswith(("/description", "/inputSchema/")) for e in edits):
        return None, "edits may only touch the description and the input schema"
    try:
        new = apply(tool, edits)
        jsonschema.Draft202012Validator.check_schema(new["inputSchema"])
    except (KeyError, IndexError, ValueError, TypeError, AttributeError, jsonschema.SchemaError) as e:
        return None, f"doesn't apply: {type(e).__name__} {str(e)[:200]}"
    if len(new["description"]) - len(tool["description"]) > 600:
        return None, "adds more than 600 characters to the description"
    if open_objects(new["inputSchema"]) > open_objects(tool["inputSchema"]):
        return None, "allows unknown fields"
    v = jsonschema.Draft202012Validator(new["inputSchema"])
    if any(not v.is_valid(c) for c in accepted_calls):
        return None, "refuses a call the tool accepts today"
    return new, None


def gain(tool, edits, before, after):
    """Count the runs that the change won. before and after are runs of the same single request.

    A schema change earns a run only if the original tool would have refused that call.
    Otherwise the agent could have made the same call all along, and the win is luck.
    """
    v = jsonschema.Draft202012Validator(tool["inputSchema"])
    schema_change = any(e["path"].startswith("/inputSchema/") for e in edits)
    won = [r for r in after if not r["missed"] and not (schema_change and v.is_valid(r["accepted"]))]
    more = sum(not r["missed"] for r in after) - sum(not r["missed"] for r in before)
    return max(0, min(len(won), more))
