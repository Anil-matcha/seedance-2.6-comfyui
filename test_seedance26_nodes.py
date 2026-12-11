import unittest
from unittest.mock import patch

try:
    import torch
except ModuleNotFoundError:
    raise unittest.SkipTest("Contract tests require the PyTorch runtime bundled with ComfyUI.")

from seedance26_nodes import NODE_CLASS_MAPPINGS, Seedance26TextToVideo


class Seedance26NodeContractTests(unittest.TestCase):
    def test_registered_nodes(self):
        self.assertEqual(
            set(NODE_CLASS_MAPPINGS),
            {"Seedance26ApiKey", "Seedance26TextToVideo", "Seedance26ImageToVideo", "Seedance26ReferenceToVideo"},
        )

    @patch("seedance26_nodes._first_frame", return_value=torch.zeros(1, 2, 2, 3))
    @patch("seedance26_nodes._poll", return_value={"outputs": ["https://video.test/t2v.mp4"]})
    @patch("seedance26_nodes._submit", return_value="t2v-request")
    def test_t2v_endpoint_and_payload(self, submit, _poll, _frame):
        result = Seedance26TextToVideo().run(
            "A red kite over the sea", "1080p", "16:9", "basic", 5, True, False, -1, "mp4", api_key="k"
        )
        self.assertEqual(result[0], "https://video.test/t2v.mp4")
        _key, endpoint, payload = submit.call_args.args
        self.assertEqual(endpoint, "seedance-2.6-text-to-video")
        self.assertEqual(payload["resolution"], "1080p")
        self.assertEqual(payload["prompt"], "A red kite over the sea")


if __name__ == "__main__":
    unittest.main()
