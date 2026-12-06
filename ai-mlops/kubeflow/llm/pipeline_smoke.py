"""One real container task; confirms orchestration, not GPT training."""
from pathlib import Path

from kfp import compiler, dsl, kubernetes


@dsl.container_component
def gpt_smoke():
    return dsl.ContainerSpec(
        image="gpt-scratch-lab:smoke",
        command=["python", "/app/train_gpt.py", "--smoke"],
    )


@dsl.pipeline(name="gpt-from-scratch-environment-smoke")
def smoke_pipeline():
    task = gpt_smoke().set_caching_options(False)
    task.set_cpu_request("100m").set_cpu_limit("1")
    task.set_memory_request("64Mi").set_memory_limit("256Mi")
    kubernetes.set_image_pull_policy(task, "Never")


if __name__ == "__main__":
    target = Path(__file__).resolve().parents[1] / "runs" / "gpt-smoke-pipeline.yaml"
    target.parent.mkdir(exist_ok=True)
    compiler.Compiler().compile(pipeline_func=smoke_pipeline, package_path=str(target))
    print(target)
