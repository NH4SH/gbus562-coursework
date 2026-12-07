import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest

spec = importlib.util.spec_from_file_location("comparison", Path(__file__).with_name("compare.py"))
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


class ComparisonTests(unittest.TestCase):
    def test_counting_and_generation_share_sonnet_thinking_pin(self):
        rows, _, _ = c.read_inputs()
        row = rows[1]
        count_calls = []
        client = SimpleNamespace(messages=SimpleNamespace(
            count_tokens=lambda **kw: count_calls.append(kw) or SimpleNamespace(input_tokens=100)
        ))
        prepared = c.preflight(client, [row], {row["job_id"]: []}, "test")
        self.assertEqual(count_calls[0]["thinking"], {"type": "disabled"})
        self.assertNotIn("thinking", count_calls[1])
        for i, (model, pre) in enumerate(prepared):
            generate_calls = []
            client.messages.create = lambda **kw: generate_calls.append(kw) or SimpleNamespace(
                model=model, id="test-only", stop_reason="end_turn", content=[],
                usage=SimpleNamespace(input_tokens=100, output_tokens=40)
            )
            results, audit = [], []
            expected = {k: row[k] for k in c.FIELDS}
            helpers = (lambda raw, invalid: expected, lambda draft, records: draft,
                       lambda draft, records: draft, lambda: {})
            c.compare_one(client, pre, model, lambda *args: None, results.append, helpers, audit.append)
            self.assertEqual(generate_calls, [dict(count_calls[i], max_tokens=460)])
            self.assertEqual(results[0]["result"], "PASS")
            self.assertEqual(len(results[0]), 9)
            self.assertEqual(audit[0]["response_id"], "test-only")
            self.assertEqual(audit[0]["stop_reason"], "end_turn")
            self.assertEqual(audit[0]["thinking_mode"], "disabled" if i == 0 else "provider_default")

    def test_token_stop_holds_even_if_text_is_valid(self):
        row = c.read_inputs()[0][1]
        model = c.MODELS[0]
        client = SimpleNamespace(messages=SimpleNamespace(create=lambda **kw: SimpleNamespace(
            model=model, id="test-only", stop_reason="max_tokens", content=[],
            usage=SimpleNamespace(input_tokens=100, output_tokens=460)
        )))
        expected = {k: row[k] for k in c.FIELDS}
        hold = {"status": "needs_review"}
        helpers = (lambda raw, invalid: expected, lambda draft, records: draft,
                   lambda draft, records: draft, lambda: hold)
        audits = []
        result = c.compare_one(client, (row, [], {}, {"thinking": {"type": "disabled"}}),
                               model, lambda *args: None, lambda receipt: None, helpers, audits.append)
        self.assertEqual(result["result"], "FAIL")
        self.assertEqual(result["output"], hold)
        self.assertEqual(audits[0]["stop_reason"], "max_tokens")
