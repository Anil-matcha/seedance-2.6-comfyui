import unittest
from unittest.mock import patch

try:
    import torch
except ModuleNotFoundError:
    raise unittest.SkipTest("Contract tests require the PyTorch runtime bundled with ComfyUI.")

from seedance26_nodes import (
    NODE_CLASS_MAPPINGS,
    Seedance26TextToVideo,
    Seedance26VideoExtend,
)


class Seedance26NodeContractTests(unittest.TestCase):
    def test_registered_nodes(self):
        self.assertEqual(
            set(NODE_CLASS_MAPPINGS),
            {
                "Seedance26ApiKey",
                "Seedance26TextToVideo",
                "Seedance26ImageToVideo",
                "Seedance26FirstLastFrame",
                "Seedance26ReferenceToVideo",
                "Seedance26VideoEdit",
                "Seedance26VideoExtend",
            },
        )

    @patch("seedance26_nodes._first_frame", return_value=torch.zeros(1, 2, 2, 3))
    @patch("seedance26_nodes._poll", return_value={"outputs": ["https://video.test/t2v.mp4"]})
    @patch("seedance26_nodes._submit", return_value="t2v-request")
    def test_t2v_endpoint_and_payload(self, submit, _poll, _frame):
        result = Seedance26TextToVideo().run("A red kite over the sea", "1080p", "16:9", 5, True, -1, api_key="k")
        self.assertEqual(result[0], "https://video.test/t2v.mp4")
        _key, endpoint, payload = submit.call_args.args
        self.assertEqual(endpoint, "seedance-2.6-intl-text-to-video")
        self.assertEqual(payload["resolution"], "1080p")
        self.assertEqual(payload["duration"], 5)
        self.assertNotIn("seed", payload)

    def test_resolution_choices_have_no_480p(self):
        choices = Seedance26TextToVideo.INPUT_TYPES()["required"]["resolution"][0]
        self.assertEqual(choices, ["720p", "1080p", "4k"])

    @patch("seedance26_nodes._first_frame", return_value=torch.zeros(1, 2, 2, 3))
    @patch("seedance26_nodes._poll", return_value={"outputs": ["https://video.test/ext.mp4"]})
    @patch("seedance26_nodes._submit", return_value="ext-request")
    def test_extend_endpoint_and_payload(self, submit, _poll, _frame):
        Seedance26VideoExtend().run(
            "Continue", "720p", 8, True, -1, api_key="k", video_url_1="https://video.test/src.mp4"
        )
        _key, endpoint, payload = submit.call_args.args
        self.assertEqual(endpoint, "seedance-2.6-intl-video-extend")
        self.assertEqual(payload["video_url"], "https://video.test/src.mp4")
        self.assertEqual(payload["duration"], 8)


if __name__ == "__main__":
    unittest.main()
