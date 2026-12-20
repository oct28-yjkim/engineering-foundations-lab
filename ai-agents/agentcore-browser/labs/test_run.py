"""The default tests need neither a browser nor AWS credentials."""
from contextlib import redirect_stdout
from datetime import datetime, timezone
from io import StringIO
import os
import unittest
from unittest.mock import ANY, Mock, patch

from run import remote, timeline_ok


class FlowTests(unittest.TestCase):
    def test_valid_retry(self):
        self.assertTrue(timeline_ok("lookup ready approved saved duplicate".split()))

    def test_approval_removed(self):
        self.assertFalse(timeline_ok("lookup ready saved".split()))

    def test_change_requires_review(self):
        self.assertFalse(timeline_ok("lookup ready approved changed saved".split()))
        self.assertTrue(timeline_ok("lookup ready approved changed approved saved".split()))

    def test_second_lookup_invalidates_approval(self):
        self.assertFalse(timeline_ok("lookup ready approved lookup ready saved".split()))

    def test_stop_after_connection_failure(self):
        client, chromium = Mock(), Mock()
        client.generate_ws_headers.return_value = ("wss://example.invalid", {})
        chromium.connect_over_cdp.side_effect = TimeoutError
        with redirect_stdout(StringIO()), self.assertRaises(TimeoutError):
            with remote(client, chromium, "aws.browser.v1"):
                self.fail("must not reach exercise")
        client.stop.assert_called_once_with()

    def test_stop_after_close_failure(self):
        client, chromium = Mock(), Mock()
        client.generate_ws_headers.return_value = ("wss://example.invalid", {})
        browser = chromium.connect_over_cdp.return_value
        browser.contexts = [Mock(pages=[object()])]
        browser.close.side_effect = RuntimeError
        with redirect_stdout(StringIO()), self.assertRaises(RuntimeError):
            with remote(client, chromium, "aws.browser.v1"):
                pass
        client.stop.assert_called_once_with()

    def test_sdk_offline(self):
        try:
            from bedrock_agentcore.tools.browser_client import BrowserClient
            from botocore.stub import Stubber
        except ModuleNotFoundError:
            self.skipTest("install requirements-aws.txt for SDK contract test")
        now = datetime.now(timezone.utc)
        ids = {"browserIdentifier": "aws.browser.v1", "sessionId": "Demo123"}
        env = dict(AWS_ACCESS_KEY_ID="example", AWS_SECRET_ACCESS_KEY="example",
                   AWS_EC2_METADATA_DISABLED="true")
        base = {k: v for k, v in os.environ.items() if not k.startswith("AWS_")}
        with patch.dict(os.environ, {**base, **env}, clear=True):
            client = BrowserClient(region="us-west-2")
            with Stubber(client.data_plane_client) as stub:
                stub.add_response("start_browser_session", dict(ids, createdAt=now),
                                  dict(browserIdentifier="aws.browser.v1", name=ANY,
                                       sessionTimeoutSeconds=180))
                stub.add_response("stop_browser_session", dict(ids, lastUpdatedAt=now), ids)
                chrome = Mock()
                chrome.connect_over_cdp.return_value.contexts = [Mock(pages=["mock page"])]
                with redirect_stdout(StringIO()), remote(client, chrome, "aws.browser.v1") as page:
                    self.assertEqual(page, "mock page")
                    args, kwargs = chrome.connect_over_cdp.call_args
                    self.assertTrue(args[0].endswith("/sessions/Demo123/automation"))
                    self.assertIn("Authorization", kwargs["headers"])
                stub.assert_no_pending_responses()
                self.assertIsNone(client.session_id)


if __name__ == "__main__":
    unittest.main()
