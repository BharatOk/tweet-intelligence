"""SPEC 2 (D-092): the description writer retries on HTTP 429 with the gemini-3.8-flash fallback.

Live-realistic shape: Stage 1 baked the hydrogen model into the layer's endpoint, so the
fallback must override the per-layer endpoint — swapping cfg["model"] alone never changes
the URL (counsel review 2026-11-21).
"""
import copy
import unittest

from backend.tweet_intelligence import llm, llm_queue as Q

_DESC = ('{"description": "hooks the reader", "topics": ["x"], "problems": [], '
         '"solutions": [], "tools": [], "numbers": []}')


class _Resp:
    def __init__(self, status, payload=None, text=""):
        self.status_code, self._p, self.text, self.headers = status, payload, text, {}

    def json(self):
        return self._p


class DescriptionWriterFallbackTests(unittest.TestCase):
    def setUp(self):
        # Wave 1b: FALLBACK_API_KEY is env-sourced (scrubbed from source); inject a fake backup key.
        self._orig_fallback = llm.FALLBACK_API_KEY
        llm.FALLBACK_API_KEY = "BACKUP-TEST-KEY"

    def tearDown(self):
        llm.FALLBACK_API_KEY = self._orig_fallback

    def _hydrogen_cfg(self):
        # deepcopy: {**DEFAULT_LLM_SETTINGS} is shallow and would share the layers dict.
        cfg = copy.deepcopy(llm.DEFAULT_LLM_SETTINGS)
        cfg.update({"enabled": True, "api_key": "PRIMARY", "model": "gemini-4-hydrogen"})
        # Stage 1 live shape: the description layers' endpoints are baked (no {model} placeholder).
        for layer in ("detailed_description", "detailed_batch"):
            cfg["layers"][layer]["endpoint"] = ("https://generativelanguage.googleapis.com/v1beta/models/"
                                                "gemini-4-hydrogen:generateContent")
        return cfg

    def test_429_falls_back_to_the_38_flash_endpoint(self):
        calls = []

        def post(url, headers=None, json=None, timeout=None):
            calls.append(url)
            # SPEC-1 retries once on the backup key: 2nd call is 429 too; the helper's
            # 3rd call overrides the endpoint and returns 200.
            if len(calls) < 3:
                return _Resp(429, text='{"error":{"code":429,"message":"quota"}}')
            return _Resp(200, payload={"candidates": [{"content": {"parts": [{"text": _DESC}]}}]})

        out = Q._call_description_writer(self._hydrogen_cfg(), "detailed_description",
                                         {"kind": "X post", "title": "t", "content": "c"}, post=post)
        self.assertEqual(len(calls), 3)
        self.assertIn("gemini-3.8-flash", calls[2])
        self.assertNotIn("gemini-4-hydrogen", calls[2])
        self.assertIn("hooks the reader", out)

    def test_non_429_propagates_without_a_fallback(self):
        calls = []

        def post(url, headers=None, json=None, timeout=None):
            calls.append(url)
            return _Resp(400, text="bad request")

        with self.assertRaises(llm.LLMError):
            Q._call_description_writer(self._hydrogen_cfg(), "detailed_description", {}, post=post)
        self.assertEqual(len(calls), 1)

    def test_no_fallback_when_model_is_already_the_fallback(self):
        cfg = self._hydrogen_cfg()
        cfg["api_key"] = llm.FALLBACK_API_KEY  # SPEC-1 inert; the helper must not retry either
        cfg["model"] = Q.DESCRIPTION_WRITER_FALLBACK_MODEL
        calls = []

        def post(url, headers=None, json=None, timeout=None):
            calls.append(url)
            return _Resp(429, text="{}")

        with self.assertRaises(llm.LLMError):
            Q._call_description_writer(cfg, "detailed_description", {}, post=post)
        self.assertEqual(len(calls), 1)

    def test_spec1_then_spec2_interaction_scrubs_primary_on_fallback_429(self):
        cfg = self._hydrogen_cfg()
        cfg["api_key"] = "PRIMARY-SECRET"
        calls = []

        def post(url, headers=None, json=None, timeout=None):
            calls.append((url, dict(headers or {})))
            if len(calls) < 3:
                return _Resp(429, text='{"error":{"code":429,"message":"quota PRIMARY-SECRET"}}')
            return _Resp(429, text='{"error":{"code":429,"message":"quota PRIMARY-SECRET"}}')

        with self.assertRaises(llm.LLMError) as ctx:
            Q._call_description_writer(cfg, "detailed_description",
                                       {"kind": "X post", "title": "t", "content": "c"}, post=post)
        self.assertEqual(len(calls), 3)
        self.assertIn("gemini-4-hydrogen", calls[0][0])
        self.assertIn("gemini-4-hydrogen", calls[1][0])
        self.assertIn("gemini-3.8-flash", calls[2][0])
        self.assertEqual(calls[1][1].get("x-goog-api-key"), llm.FALLBACK_API_KEY)
        self.assertEqual(calls[2][1].get("x-goog-api-key"), llm.FALLBACK_API_KEY)
        msg = str(ctx.exception)
        self.assertNotIn("PRIMARY-SECRET", msg)
        self.assertNotIn(llm.FALLBACK_API_KEY, msg)

    def test_spec1_then_spec2_interaction_success_uses_backup_and_fallback_endpoint(self):
        cfg = self._hydrogen_cfg()
        cfg["api_key"] = "PRIMARY-SECRET"
        calls = []

        def post(url, headers=None, json=None, timeout=None):
            calls.append((url, dict(headers or {})))
            if len(calls) < 3:
                return _Resp(429, text='{"error":{"code":429,"message":"quota PRIMARY-SECRET"}}')
            return _Resp(200, payload={"candidates": [{"content": {"parts": [{"text": _DESC}]}}]})

        out = Q._call_description_writer(cfg, "detailed_description",
                                         {"kind": "X post", "title": "t", "content": "c"}, post=post)
        self.assertEqual(len(calls), 3)
        self.assertIn("gemini-3.8-flash", calls[2][0])
        self.assertEqual(calls[2][1].get("x-goog-api-key"), llm.FALLBACK_API_KEY)
        self.assertIn("hooks the reader", out)


    def test_agy_provider_429_fallback_is_model_only(self):
        """AGY provider: llm.call_llm routes to _call_agy (endpoint override irrelevant).
        SPEC2 fallback should still swap model; _call_agy receives fallback model."""
        cfg = self._hydrogen_cfg()
        cfg.update({"provider": "agy", "api_key": "PRIMARY-SECRET", "model": "gemini-4-hydrogen"})
        calls = []
        orig_agy = llm._call_agy

        def fake_agy(c, prompt):
            calls.append({"model": c.get("model"), "key": c.get("api_key"), "provider": c.get("provider")})
            if len(calls) <= 2:  # SPEC1 primary+backup retry both 429
                raise llm.LLMError("quota PRIMARY-SECRET", status=429)
            return _DESC

        llm._call_agy = fake_agy
        try:
            out = Q._call_description_writer(cfg, "detailed_description",
                                             {"kind": "X post", "title": "t", "content": "c"})
        finally:
            llm._call_agy = orig_agy
        self.assertIn("hooks the reader", out)
        self.assertEqual(len(calls), 3)
        self.assertEqual(calls[0]["model"], "gemini-4-hydrogen")
        self.assertEqual(calls[1]["model"], "gemini-4-hydrogen")
        self.assertEqual(calls[2]["model"], Q.DESCRIPTION_WRITER_FALLBACK_MODEL)
        self.assertEqual(calls[1]["key"], llm.FALLBACK_API_KEY)
        self.assertEqual(calls[2]["key"], llm.FALLBACK_API_KEY)


if __name__ == "__main__":
    unittest.main()
