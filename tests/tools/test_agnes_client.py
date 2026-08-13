from __future__ import annotations

import unittest
from unittest.mock import patch

from tools import agnes_client


class WaitForVideoTests(unittest.TestCase):
    def test_retries_transient_poll_error(self) -> None:
        responses = iter(
            [
                agnes_client.AgnesAPIError(
                    "<urlopen error [SSL: UNEXPECTED_EOF_WHILE_READING]>"
                ),
                agnes_client.AgnesAPIError(
                    "Remote end closed connection without response"
                ),
                {"status": "completed", "video_url": "https://example.test/video.mp4"},
            ]
        )

        def fake_poll(task_id: str, *, timeout: int = 120) -> dict[str, object]:
            response = next(responses)
            if isinstance(response, Exception):
                raise response
            return response

        with (
            patch.object(agnes_client, "poll_video_status", side_effect=fake_poll),
            patch.object(agnes_client.time, "sleep"),
        ):
            result = agnes_client.wait_for_video("task-1", poll_interval_seconds=8)

        self.assertEqual(result["status"], "completed")

    def test_does_not_retry_non_transient_error(self) -> None:
        with patch.object(
            agnes_client,
            "poll_video_status",
            side_effect=agnes_client.AgnesAPIError("HTTP 401: unauthorized"),
        ):
            with self.assertRaisesRegex(agnes_client.AgnesAPIError, "HTTP 401"):
                agnes_client.wait_for_video("task-1", poll_interval_seconds=8)


if __name__ == "__main__":
    unittest.main()
