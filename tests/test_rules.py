import json, unittest
from gapcheck import rules

TOOL = {"name": "send", "description": "Send a note.", "inputSchema": {"type": "object", "additionalProperties": False, "required": ["text"], "properties": {"text": {"type": "string"}}}}
DOCS = 'Set `expires_in` to hide the note later. {"text": "hi", "expires_in": 5}'
ADD = {"op": "add", "path": "/inputSchema/properties/expires_in", "value_json": '{"type": "integer"}'}


class Rules(unittest.TestCase):
    def test_quotes(self):
        gap = {"docs_quote": "Set `expires_in` to\n hide the note", "tool_quote": '"required": ["text"]'}
        self.assertIsNone(rules.quotes_are_exact(gap, TOOL, DOCS))
        self.assertIn("docs_quote", rules.quotes_are_exact({**gap, "docs_quote": "Set expires_in to delete it"}, TOOL, DOCS))
        self.assertIn("tool_quote", rules.quotes_are_exact({**gap, "tool_quote": "Send a letter now."}, TOOL, DOCS))

    def test_requests_stay_blind(self):
        need = [{"key": "expires_in", "value": "5"}]
        self.assertIsNone(rules.request_is_blind({"ask": "Hide it after 5 days", "needs": need}, DOCS))
        self.assertIn("gives away", rules.request_is_blind({"ask": "Set expires_in to 5", "needs": need}, DOCS))
        self.assertIn("not on the page", rules.request_is_blind({"ask": "x", "needs": [{"key": "ttl", "value": "5"}]}, DOCS))
        self.assertIsNotNone(rules.request_is_blind({"ask": "x", "needs": []}, DOCS))

    def test_meets(self):
        need = [{"key": "expires_in", "value": "5"}]
        self.assertEqual(rules.meets({"a": [{"expires_in": 5}]}, need), [])
        self.assertEqual(rules.meets({"body": '{"expires_in": "5"}'}, need), [])
        self.assertEqual(rules.meets({"expires_in": 6}, need), need)
        self.assertEqual(rules.meets({"text": "expires_in 5"}, need), need)

    def test_meets_nested(self):
        call = {"parts": [{"type": "BODY", "example": {"body_text": [["Ana", "20%"]]}}, {"type": "FOOTER", "minutes": 10}]}
        ok = lambda k, v: not rules.meets(call, [{"key": k, "value": v}])  # noqa: E731
        self.assertTrue(ok("body_text", '[["Ana", "20%"]]'))
        self.assertTrue(ok("parts", '[{"type": "body"}, {"type": "FOOTER", "minutes": 10}]'))
        self.assertFalse(ok("body_text", '[["20%", "Ana"]]'))
        self.assertFalse(ok("body_text", "Ana"))
        self.assertFalse(ok("parts", '[{"type": "FOOTER", "minutes": 5}]'))
        self.assertFalse(ok("parts", '[{"type": "BODY", "minutes": 10}]'))
        self.assertTrue(rules.matches([["Pablo"]], "Pablo"))
        self.assertFalse(rules.matches({"a": 1}, "1"))

    def test_good_patch(self):
        new, why = rules.patch_is_safe(TOOL, [ADD, {"op": "replace_text", "path": "/description", "old": "note.", "new": "note. It can expire."}], [{"text": "hi"}])
        self.assertIsNone(why)
        self.assertIn("expires_in", new["inputSchema"]["properties"])
        self.assertNotIn("expires_in", TOOL["inputSchema"]["properties"])

    def test_gain_needs_a_call_the_old_tool_refused(self):
        miss, new, old = ({"missed": m, "accepted": a} for m, a in (([1], None), ([], {"text": "a", "expires_in": 5}), ([], {"text": "a"})))
        words = [{"op": "replace_text", "path": "/description", "old": "note", "new": "memo"}]
        self.assertEqual(rules.gain(TOOL, [ADD], [miss, miss], [new, new]), 2)
        self.assertEqual(rules.gain(TOOL, [ADD], [miss, miss], [old, old]), 0)
        self.assertEqual(rules.gain(TOOL, [ADD], [old, old], [new, new]), 0)
        self.assertEqual(rules.gain(TOOL, words, [miss, miss], [old, old]), 2)
        self.assertTrue(rules.matches("+15550051310", "15550051310"))
        self.assertTrue(rules.matches("+1 555-005 1310", "15550051310"))
        self.assertFalse(rules.matches("+15", "15"))
        self.assertFalse(rules.matches("2027-01-05", "20270105"))

    def test_set(self):
        capped = json.loads(json.dumps(TOOL))
        capped["inputSchema"]["properties"]["text"]["maxLength"] = 3
        new, why = rules.patch_is_safe(capped, [{"op": "set", "path": "/inputSchema/properties/text/maxLength", "value_json": "5"}], [{"text": "hi"}])
        self.assertEqual((why, new["inputSchema"]["properties"]["text"]["maxLength"]), (None, 5))
        self.assertIsNone(rules.patch_is_safe(capped, [{"op": "set", "path": "/inputSchema/properties/text/maxLength", "value_json": "1"}], [{"text": "hi"}])[0])

    def test_bad_patches(self):
        for want, edits in {
            "1 to 6": [], "refuses a call": [ADD, {"op": "add", "path": "/inputSchema/required/-", "value_json": '"expires_in"'}],
            "unknown fields": [{"op": "add", "path": "/inputSchema/properties/o", "value_json": '{"type": "object", "properties": {"a": {}}}'}],
            "doesn't apply": [{"op": "replace_text", "path": "/description", "old": "letter", "new": "x"}],
            "already exists": [{"op": "add", "path": "/inputSchema/additionalProperties", "value_json": "true"}],
            "600": [{"op": "replace_text", "path": "/description", "old": "note", "new": "n" * 700}],
            "single values": [{"op": "set", "path": "/inputSchema/properties", "value_json": "1"}],
            "only touch": [{"op": "replace_text", "path": "/name", "old": "send", "new": "x"}],
        }.items():
            with self.subTest(want):
                new, why = rules.patch_is_safe(TOOL, edits, [{"text": "hi"}])
                self.assertIsNone(new)
                self.assertIn(want, why)


if __name__ == "__main__":
    unittest.main()
