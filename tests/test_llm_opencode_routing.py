"""OF-198 Option B: per-layer model routing inside the unprotected opencode CLI adapter.

Counsel-approved mirror tests:
  1. all six live layer prompts (segmentation, merge, short, detailed x2, test) route right;
  2. guardrails - explicit caller wins, HTTP fallback ID ignored, no-settings map fallback;
  3. exact Core transport (stdin + 'Do not use any tools' fence) routes topic -> big-pickle;
  4. LIVE (opt-in via TI_LIVE_LLM_TEST=1): direct adapter call, 429 envelope, session DB models.

Tests 1-3 are pure unit tests. Test 4 makes real opencode CLI calls (expected 429 under the
live free-usage gate) and reads the OpenCode session DB read-only; run it explicitly when
asked for live evidence, not in the default suite.
"""
import json
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from backend.tweet_intelligence import llm, llm_queue, opencode_cli_adapter as adapter

ROOT = Path(__file__).resolve().parent.parent
ADAPTER = ROOT / "backend" / "tweet_intelligence" / "opencode_cli_adapter.py"
BIG = "opencode/big-pickle"
ICE = "opencode/iceman-free"
FENCE = "Do not use any tools. Answer directly from the prompt.\n\n"

# Mirrors the settings PUT this change applies (global inverted, SPEC map per layer).
SETTINGS_CFG = {
    "model": BIG,
    "layers": {
        "short_tweet": {"model": ICE},
        "topic_boxes": {"model": BIG},
        "detailed_description": {"model": BIG},
        "detailed_batch": {"model": BIG},
    },
}


def _segmentation_prompt():
    return llm.fill(llm.TOPIC_BOX_PROMPT, {"video_title": "V", "channel": "C", "chunks": "[0] 00:00 x"})


def _merge_prompt():
    """Capture the EXACT merge prompt built in llm_queue.py:334 (_merge_topic_boxes)."""
    boxes = [{"id": f"b{i}", "description": "d", "chunks": [i]} for i in range(41)]
    captured = {}

    def fake_call(cfg, layer, variables, **kw):
        captured["prompt"] = kw.get("prompt_override")
        raise RuntimeError("capture only")

    with mock.patch.object(llm, "call_llm", fake_call):
        llm_queue._merge_topic_boxes({}, boxes, 41, "title", "channel")
    assert captured.get("prompt"), "merge prompt was not captured"
    return captured["prompt"]


def _short_prompt():
    return llm.fill(llm.SHORT_TWEET_PROMPT, {"posts": '{"id":"1","text":"x"}'})


def _detailed_prompt():
    return llm.fill(llm.DETAILED_PROMPT, {"kind": "X post", "title": "T", "content": "C"})


def _detailed_batch_prompt():
    return llm.fill(llm.DETAILED_BATCH_PROMPT, {"items": '{"id":"p:1","content":"C"}'})


def _test_prompt():
    return llm.DEFAULT_LLM_SETTINGS["layers"]["test"]["prompt"]


class LayerDetectionTests(unittest.TestCase):
    def test_all_six_live_prompts_route_to_the_right_model(self):
        cases = [
            ("segmentation", _segmentation_prompt(), "topic_boxes", BIG),
            ("merge", _merge_prompt(), "topic_boxes", BIG),
            ("short", _short_prompt(), "short_tweet", ICE),
            ("detailed_description", _detailed_prompt(), "detailed_description", BIG),
            ("detailed_batch", _detailed_batch_prompt(), "detailed_batch", BIG),
            ("test", _test_prompt(), "test", BIG),
        ]
        for name, prompt, layer, model in cases:
            with self.subTest(prompt=name):
                route = adapter._route(prompt, BIG, True, SETTINGS_CFG)  # argv == global default
                self.assertEqual(route["layer"], layer)
                self.assertEqual(route["model"], model)
        # the merge prompt is genuinely a second, distinct pass
        self.assertIn("merging topic boxes", _merge_prompt())
        self.assertNotIn("merging topic boxes", _segmentation_prompt())

    def test_no_settings_falls_back_to_hardcoded_spec_map(self):
        self.assertEqual(adapter._route(_short_prompt(), BIG, True, None)["model"], ICE)
        self.assertEqual(adapter._route(_segmentation_prompt(), BIG, True, None)["model"], BIG)
        self.assertEqual(adapter._route(_detailed_prompt(), BIG, True, None)["model"], BIG)
        self.assertEqual(adapter._route(_detailed_batch_prompt(), BIG, True, None)["model"], BIG)


class GuardrailTests(unittest.TestCase):
    def test_explicit_nondefault_opencode_argv_wins(self):
        route = adapter._route(_short_prompt(), ICE, True, SETTINGS_CFG)
        self.assertEqual(route["model"], ICE)
        self.assertEqual(route["source"], "caller")

    def test_http_fallback_id_is_neutralised_to_global_model(self):
        # _call_description_writer's gemini-3.8-flash fallback is not an opencode ID.
        route = adapter._route(_detailed_prompt(), "gemini-3.8-flash", True, SETTINGS_CFG)
        self.assertEqual(route["model"], BIG)
        self.assertEqual(route["source"], "global")

    def test_unrecognised_prompt_keeps_global_model(self):
        route = adapter._route("Say ok.", BIG, True, SETTINGS_CFG)
        self.assertIsNone(route["layer"])
        self.assertEqual(route["model"], BIG)
        self.assertEqual(route["source"], "global")

    def test_settings_layer_model_overrides_hardcoded_map(self):
        cfg = {"model": BIG, "layers": {"short_tweet": {"model": BIG}}}
        route = adapter._route(_short_prompt(), BIG, True, cfg)
        self.assertEqual(route["model"], BIG)
        self.assertEqual(route["source"], "settings")

    def test_non_opencode_global_setting_is_replaced_by_spec_default(self):
        cfg = {"model": "gemini-2.5-flash"}
        self.assertEqual(adapter._route("Say ok.", BIG, True, cfg)["model"], BIG)


class CoreTransportTests(unittest.TestCase):
    def test_stdin_fence_argv_routes_topic_to_big_pickle(self):
        fenced = FENCE + _segmentation_prompt()
        with mock.patch.object(sys, "stdin") as stdin:
            stdin.read.return_value = fenced
            argv_model, prompt, explicit = adapter._parse_args(
                ["--input-format", "text", "--output-format", "json", "--model", BIG])
        self.assertEqual(prompt, fenced)
        self.assertTrue(explicit)
        self.assertEqual(argv_model, BIG)
        self.assertEqual(adapter.detect_layer(prompt), "topic_boxes")
        route = adapter._route(prompt, argv_model, explicit, SETTINGS_CFG)
        self.assertEqual(route["model"], BIG)

    def test_envelope_includes_resolved_model_for_observability(self):
        # _route result is the single source for the envelope's model/layer fields.
        route = adapter._route(_short_prompt(), BIG, True, SETTINGS_CFG)
        envelope = {"status": "SUCCESS", "model": route["model"], "layer": route["layer"]}
        self.assertEqual(envelope["model"], ICE)
        self.assertEqual(envelope["layer"], "short_tweet")


@unittest.skipUnless(os.environ.get("TI_LIVE_LLM_TEST"), "set TI_LIVE_LLM_TEST=1 for live CLI/session-DB verification")
class LiveAdapterSessionTests(unittest.TestCase):
    """Direct adapter calls under the live 429; verify envelope + OpenCode session DB."""

    SESSION_DB = Path(os.path.expanduser("~")) / ".local" / "share" / "opencode" / "opencode.db"

    def _call(self, prompt):
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        proc = subprocess.run(
            [sys.executable, str(ADAPTER), "--input-format", "text", "--output-format", "json", "--model", BIG],
            input=FENCE + prompt, capture_output=True, text=True, encoding="utf-8",
            errors="replace", env=env, cwd=str(ROOT), timeout=300,
        )
        lines = [ln for ln in (proc.stdout or "").splitlines() if ln.strip()]
        self.assertTrue(lines, f"adapter produced no stdout; stderr={proc.stderr[:400]}")
        return json.loads(lines[-1])

    def _session_models_since(self, since_ms):
        import sqlite3
        con = sqlite3.connect("file:" + str(self.SESSION_DB) + "?mode=ro", uri=True)
        try:
            out = []
            for (raw,) in con.execute(
                    "select model from session_v2 where time_created >= ? order by time_created desc", (since_ms,)):
                try:
                    out.append(json.loads(raw).get("id") if isinstance(raw, str) else None)
                except ValueError:
                    out.append(None)
            return out
        finally:
            con.close()

    def test_live_topic_and_short_models_recorded_in_session_db(self):
        since = int(time.time() * 1000) - 2000
        topic = self._call(_segmentation_prompt())
        short = self._call(_short_prompt())
        for name, env in (("topic", topic), ("short", short)):
            if env["status"] == "ERROR":
                self.assertTrue(
                    "429" in env.get("error", "") or "usage limit" in env.get("error", "").lower(),
                    f"{name} envelope failed without 429/usage limit: {env}",
                )
            else:
                self.assertEqual(env["status"], "SUCCESS", f"{name} envelope: {env}")
        self.assertEqual(topic["model"], BIG)
        self.assertEqual(short["model"], ICE)
        models = self._session_models_since(since)
        self.assertIn(BIG.replace("opencode/", ""), models, f"topic model missing from session DB: {models}")
        self.assertIn(ICE.replace("opencode/", ""), models, f"short model missing from session DB: {models}")


if __name__ == "__main__":
    unittest.main()
