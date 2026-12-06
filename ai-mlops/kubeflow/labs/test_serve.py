"""Real HTTP contract checks; no VM, Kubernetes, GPU or network download."""
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from serve import make_server


class ServingContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        model = Path(cls.directory.name) / "model.json"
        model.write_text(json.dumps({"features": 2, "centers": [[0, 0], [3, 3]], "labels": [0, 1], "model_version": "test-v1"}), encoding="utf-8")
        cls.server = make_server(model, port=0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()
        cls.directory.cleanup()

    def post(self, payload, endpoint="/v1/models/centroid:predict"):
        request = urllib.request.Request(self.url + endpoint, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as exc:
            return exc.code, json.load(exc)

    def test_predictions_and_version(self):
        self.assertEqual(self.post({"instances": [[0, 0], [3, 3]]}), (200, {"predictions": [0, 1], "model_version": "test-v1"}))

    def test_bad_shapes_types_and_nonfinite(self):
        for value in ([], [[1]], [[1, 2, 3]], [["a", 2]], [[True, 2]], [[float("nan"), 2]], [[float("inf"), 2]], [[1e7, 2]]):
            with self.subTest(value=value):
                self.assertEqual(self.post({"instances": value})[0], 400)
        self.assertEqual(self.post([])[0], 400)

    def test_error_then_same_valid_request(self):
        self.assertEqual(self.post({"instances": [[1]]})[0], 400)
        self.assertEqual(self.post({"instances": [[0, 0], [3, 3]]})[1]["predictions"], [0, 1])

    def test_wrong_model_name(self):
        self.assertEqual(self.post({"instances": [[0, 0]]}, "/v1/models/other:predict")[0], 404)


if __name__ == "__main__":
    unittest.main()
