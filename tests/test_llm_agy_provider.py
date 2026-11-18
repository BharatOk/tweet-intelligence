"""The local Antigravity provider: same prompt, same parsers, one-time free backfill."""
import json
import unittest
from unittest import mock
from types import SimpleNamespace

from backend.tweet_intelligence import llm


def cfg(**kw):
    return {**llm.DEFAULT_LLM_SETTINGS, "enabled": True, "provider": "agy", "model": "gemini-3.8-flash-medium", **kw}


def envelope(status="SUCCESS", response="", **extra):
    return json.dumps({"status": status, "response": response, "num_turns": 1, **extra})


class AgyProviderTests(unittest.TestCase):
    def test_configured_needs_no_key_but_still_needs_enabled(self):
        self.assertTrue(llm.configured(cfg(api_key="")))
        self.assertFalse(llm.configured(cfg(enabled=False)))
        self.assertFalse(llm.configured({**llm.DEFAULT_LLM_SETTINGS, "enabled": True, "api_key": ""}))

    def test_prompt_goes_to_the_cli_and_the_response_comes_back(self):
        seen = {}

        def fake_run(cmd, **kw):
            seen["cmd"], seen["input"], seen["cwd"] = cmd, kw["input"], kw["cwd"]
            return mock.Mock(stdout=envelope(response='{"topics": []}\n'), stderr="", returncode=0)

        with mock.patch("subprocess.run", fake_run):
            out = llm.call_llm(cfg(), "short_tweet", {"posts": '{"id":"1"}'})
        self.assertEqual(out, '{"topics": []}')
        self.assertEqual(seen["cmd"][0], "agy")
        self.assertIn("--model", seen["cmd"])
        self.assertIn("gemini-3.8-flash-medium", seen["cmd"])
        self.assertIn("Do not use any tools", seen["input"])
        self.assertIn('{"id":"1"}', seen["input"])

    def test_quota_failure_trips_the_gate_instead_of_burning_attempts(self):
        run = mock.Mock(return_value=SimpleNamespace(stdout=envelope(status="ERROR", response="", error="RESOURCE_EXHAUSTED: quota exceeded"), stderr="", returncode=0))
        with mock.patch("subprocess.run", run):
            with self.assertRaises(llm.LLMError) as got:
                llm.call_llm(cfg(), "short_tweet", {"posts": ""})
        self.assertEqual(got.exception.status, 429)

    def test_a_non_quota_failure_is_provider_shaped_but_not_a_park(self):
        run = mock.Mock(return_value=SimpleNamespace(stdout=envelope(status="ERROR", response="", error="model overloaded"), stderr="", returncode=0))
        with mock.patch("subprocess.run", run):
            with self.assertRaises(llm.LLMError) as got:
                llm.call_llm(cfg(), "short_tweet", {"posts": ""})
        self.assertEqual(got.exception.status, 503)

    def test_no_envelope_is_an_error_not_an_empty_description(self):
        run = mock.Mock(return_value=SimpleNamespace(stdout="", stderr="agy: not authenticated", returncode=1))
        with mock.patch("subprocess.run", run):
            with self.assertRaises(llm.LLMError) as got:
                llm.call_llm(cfg(), "short_tweet", {"posts": ""})
        self.assertIn("not authenticated", str(got.exception))

    def test_http_is_still_the_default_provider(self):
        self.assertEqual(llm.DEFAULT_LLM_SETTINGS["provider"], "http")
        self.assertIn("max_output_tokens", llm.DEFAULT_LLM_SETTINGS)


if __name__ == "__main__":
    unittest.main()
