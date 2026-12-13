"""Optional CDK synthesis. No deployment, account lookup or asset upload."""
import tempfile

from aws_cdk import App, Stack, assertions, aws_lambda, aws_sqs
from queue_check import check


def synth(seconds, directory):
    app = App(outdir=directory, analytics_reporting=False)
    stack = Stack(app, "LocalQueue")
    queue = aws_sqs.CfnQueue(stack, "Inbox", visibility_timeout=seconds)
    worker = aws_lambda.CfnFunction(
        stack, "Worker", runtime="python3.12", handler="index.handler", timeout=10,
        role="arn:aws:iam::123456789012:role/ExampleOnly",
        code=aws_lambda.CfnFunction.CodeProperty(zip_file="def handler(event, context): return None"))
    aws_lambda.CfnEventSourceMapping(
        stack, "Batch", event_source_arn=queue.attr_arn, function_name=worker.ref,
        maximum_batching_window_in_seconds=1, batch_size=5)
    template = assertions.Template.from_stack(stack)
    template.has_resource_properties("AWS::SQS::Queue", {"VisibilityTimeout": seconds})
    return check(template.to_json())


if __name__ == "__main__":
    for value in (30, 60, 61):
        with tempfile.TemporaryDirectory() as out:
            result = synth(value, out)
            assert result == (value, 61, True, value == 61)
            print("cdk", *result)
