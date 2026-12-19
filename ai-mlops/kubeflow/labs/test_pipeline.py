"""Check actual component math and serving compatibility without Kubernetes."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import pipeline
from serve import predict


class PipelineContract(unittest.TestCase):
    def test_data_training_evaluation_and_serving(self):
        with tempfile.TemporaryDirectory() as directory:
            def artifact(name):
                return SimpleNamespace(path=str(Path(directory) / name), metadata={})
            training, testing, model = artifact("train.json"), artifact("test.json"), artifact("model.json")
            pipeline.prepare.python_func(42, training, testing)
            self.assertEqual(training.metadata["rows"], 160)
            self.assertEqual(testing.metadata["rows"], 40)
            train_rows = json.loads(Path(training.path).read_text())
            test_rows = json.loads(Path(testing.path).read_text())
            self.assertFalse({tuple(r["x"]) for r in train_rows} & {tuple(r["x"]) for r in test_rows})
            pipeline.train.python_func(training, model)
            metrics = {}
            recorder = SimpleNamespace(log_metric=lambda key, value: metrics.update({key: value}))
            pipeline.evaluate.python_func(testing, model, 0.95, recorder)
            self.assertEqual(metrics, {"accuracy": 1.0, "test_rows": 40})
            fitted = json.loads(Path(model.path).read_text())
            self.assertEqual(predict(fitted, [[0, 0], [3, 3]])["predictions"], [0, 1])
            with self.assertRaisesRegex(ValueError, "Quality gate"):
                pipeline.evaluate.python_func(testing, model, 1.1, recorder)
            previous = Path(model.path).read_bytes()
            pipeline.prepare.python_func(42, training, testing)
            pipeline.train.python_func(training, model)
            self.assertEqual(Path(model.path).read_bytes(), previous)
            pipeline.prepare.python_func(43, training, testing)
            pipeline.train.python_func(training, model)
            self.assertNotEqual(Path(model.path).read_bytes(), previous)


if __name__ == "__main__":
    unittest.main()
