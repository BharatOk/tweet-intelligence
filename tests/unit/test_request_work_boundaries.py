"""A blocked operation must not stop the ASGI event loop serving other requests."""
import asyncio
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

import httpx
from backend.tweet_intelligence import channels, core, repository, scheduler, youtube_retries
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner


class RequestWorkBoundaryTests(unittest.TestCase):
    def test_blocked_settings_run_and_channel_operations_leave_other_requests_responsive(self):
        with tempfile.TemporaryDirectory(prefix="ti-request-contract-") as folder:
            owner = DatabaseOwner(":memory:")
            owner.init_schema()
            config = ConfigManager(Path(folder) / "settings.json")
            config.load_settings()
            repository.upsert_author(owner, {"author_id": "author", "platform": "x"})
            channels.add_channel(owner, "UC_boundary", name="Boundary", enabled=False)
            app = core.create_app(db_owner=owner, config_manager=config)
            cases = [
                ("GET", "/v1/settings", None, config, "load_settings"),
                ("PUT", "/v1/settings", {}, config, "update_settings"),
                ("POST", "/v1/runs", {"scope": "x", "trigger": "manual"}, scheduler.SchedulerManager, "execute_manual_run"),
                ("POST", "/v1/channels", {"channel_id": "UC_new", "enabled": False}, channels, "add_channel"),
                ("PATCH", "/v1/channels/UC_boundary", {"enabled": False}, channels, "update_channel"),
                ("POST", "/v1/errors/retry", {"source": "youtube"}, core, "_youtube_cooldown"),
                ("PATCH", "/v1/authors/author/aliases", {"aliases": ["alias"]}, repository, "get_author"),
            ]
            try:
                for method, path, payload, target, attribute in cases:
                    with self.subTest(path=path, method=method):
                        entered = threading.Event()
                        release = threading.Event()
                        original = getattr(target, attribute)

                        def blocked(*args, **kwargs):
                            entered.set()
                            if not release.wait(2):
                                release.set()  # Unblock the intentionally broken implementation.
                            return original(*args, **kwargs)

                        async def exercise():
                            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as client:
                                pending = asyncio.create_task(client.request(method, path, json=payload))
                                try:
                                    while not entered.is_set() and not pending.done():
                                        await asyncio.sleep(0.01)
                                    self.assertTrue(entered.is_set(), "request did not reach its blocking operation")
                                    health = await client.get("/health")
                                    self.assertEqual(health.status_code, 200)
                                    self.assertFalse(release.is_set(), "event loop only served health after blocked operation was released")
                                finally:
                                    release.set()
                                    response = await pending
                                self.assertLess(response.status_code, 300, response.text)

                        with patch.object(target, attribute, side_effect=blocked, autospec=True), patch.object(youtube_retries, "requeue_manual", return_value=([], [])):
                            asyncio.run(exercise())
            finally:
                owner.close()


if __name__ == "__main__":
    unittest.main()
