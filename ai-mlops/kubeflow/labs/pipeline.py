"""CPU-only KFP v2: synthetic data -> centroids -> held-out evaluation.

Run with the pinned SDK in requirements.txt; outputs runs/centroid-pipeline.yaml.
"""
from pathlib import Path

from kfp import compiler, dsl
from kfp.dsl import Dataset, Input, Metrics, Model, Output


@dsl.component(base_image="python:3.11.14-slim", packages_to_install=[])
def prepare(seed: int, training: Output[Dataset], testing: Output[Dataset]):
    import json
    import random

    rng = random.Random(seed)
    # Each split contains both classes; test rows never enter training.
    for artifact, count in ((training, 80), (testing, 20)):
        rows = []
        for label in (0, 1):
            for _ in range(count):
                rows.append({"x": [rng.gauss(3 * label, 0.3) for _ in range(2)], "y": label})
        rng.shuffle(rows)
        with open(artifact.path, "w") as stream:
            json.dump(rows, stream)
        artifact.metadata["seed"] = seed
        artifact.metadata["rows"] = len(rows)


@dsl.component(base_image="python:3.11.14-slim", packages_to_install=[])
def train(training: Input[Dataset], model: Output[Model]):
    import hashlib
    import json

    with open(training.path) as stream:
        rows = json.load(stream)
    centers = []
    for label in (0, 1):
        subset = [row["x"] for row in rows if row["y"] == label]
        centers.append([sum(x[j] for x in subset) / len(subset) for j in range(2)])
    payload = {"centers": centers, "features": 2, "labels": [0, 1]}
    version = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:12]
    payload["model_version"] = version
    with open(model.path, "w") as stream:
        json.dump(payload, stream)
    model.metadata["model_version"] = version
    # Tiny, synthetic artifact only. Copy this single JSON line for LAB 06.
    print("LAB_MODEL_JSON=" + json.dumps(payload, sort_keys=True))


@dsl.component(base_image="python:3.11.14-slim", packages_to_install=[])
def evaluate(testing: Input[Dataset], model: Input[Model], min_accuracy: float, metrics: Output[Metrics]):
    import json

    with open(testing.path) as stream:
        rows = json.load(stream)
    with open(model.path) as stream:
        fitted = json.load(stream)
    correct = 0
    for row in rows:
        distances = [sum((a - b) ** 2 for a, b in zip(row["x"], center)) for center in fitted["centers"]]
        prediction = fitted["labels"][min(range(len(distances)), key=distances.__getitem__)]
        correct += prediction == row["y"]
    accuracy = correct / len(rows)
    metrics.log_metric("accuracy", accuracy)
    metrics.log_metric("test_rows", len(rows))
    print(json.dumps({"accuracy": accuracy, "min_accuracy": min_accuracy, "model_version": fitted["model_version"]}))
    if accuracy < min_accuracy:
        raise ValueError("Quality gate rejected the model; nothing was deployed.")


@dsl.pipeline(name="vagrant-centroid-lab")
def centroid_pipeline(seed: int = 42, min_accuracy: float = 0.95):
    data = prepare(seed=seed)
    fitted = train(training=data.outputs["training"])
    scored = evaluate(testing=data.outputs["testing"], model=fitted.outputs["model"], min_accuracy=min_accuracy)
    for task in (data, fitted, scored):
        task.set_cpu_request("100m").set_cpu_limit("1")
        task.set_memory_request("128Mi").set_memory_limit("512Mi")
    scored.set_caching_options(False)


if __name__ == "__main__":
    target = Path(__file__).resolve().parents[1] / "runs" / "centroid-pipeline.yaml"
    target.parent.mkdir(exist_ok=True)
    compiler.Compiler().compile(pipeline_func=centroid_pipeline, package_path=str(target))
    print(target)
