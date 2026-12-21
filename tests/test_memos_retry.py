"""E-001 contract tests — Memos transient retry policy."""
import io
import json
import unittest
import urllib.error
from unittest.mock import MagicMock, patch

import memos_cli


class _Resp:
    def __init__(self, payload):
        self._body = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _http_error(code):
    return urllib.error.HTTPError(
        "https://example.test", code, "err", {}, io.BytesIO(b"error"))


class TestMemosRetry(unittest.TestCase):
    def setUp(self):
        self.token = patch.object(
            memos_cli, "_get_url_token",
            return_value=("https://example.test/api/v1/memos", "tok"))
        self.sleep = patch.object(memos_cli.time, "sleep")
        self.token.start()
        self.sleep.start()

    def tearDown(self):
        self.token.stop()
        self.sleep.stop()

    def _run(self, method, effects):
        calls = {"n": 0}

        def fake_urlopen(req, timeout=15):
            calls["n"] += 1
            effect = effects[min(calls["n"] - 1, len(effects) - 1)]
            if isinstance(effect, BaseException):
                raise effect
            return _Resp(effect)

        with patch.object(memos_cli.urllib.request, "urlopen", side_effect=fake_urlopen):
            raised = None
            try:
                result = memos_cli._api_request(method, "", {"content": "x"})
            except RuntimeError as e:
                raised = e
                result = None
        return calls["n"], result, raised

    def test_http_500_retried_then_ok(self):
        n, result, raised = self._run("POST", [_http_error(500), _http_error(500), {"name": "memos/1"}])
        self.assertEqual(n, 3)
        self.assertEqual(result, {"name": "memos/1"})
        self.assertIsNone(raised)

    def test_http_429_retried_then_ok(self):
        n, result, raised = self._run("PATCH", [_http_error(429), {"name": "memos/1"}])
        self.assertEqual(n, 2)
        self.assertIsNone(raised)

    def test_network_patch_retried_then_ok(self):
        n, result, raised = self._run("PATCH", [urllib.error.URLError("down"), {"ok": True}])
        self.assertEqual(n, 2)
        self.assertIsNone(raised)

    def test_http_400_not_retried(self):
        n, result, raised = self._run("POST", [_http_error(400)])
        self.assertEqual(n, 1)
        self.assertIn("HTTP 400", str(raised))

    def test_http_401_not_retried(self):
        n, result, raised = self._run("POST", [_http_error(401)])
        self.assertEqual(n, 1)
        self.assertIn("HTTP 401", str(raised))

    def test_post_timeout_not_retried(self):
        n, result, raised = self._run("POST", [TimeoutError("timeout")])
        self.assertEqual(n, 1)
        self.assertIsNotNone(raised)

    def test_max_attempts_three(self):
        n, result, raised = self._run("DELETE", [_http_error(503)])
        self.assertEqual(n, 3)
        self.assertIn("HTTP 503", str(raised))
        self.assertEqual(memos_cli.time.sleep.call_count, 2)


if __name__ == "__main__":
    unittest.main()
