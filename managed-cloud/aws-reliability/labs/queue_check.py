"""Check a single SQS queue, Lambda function and event source mapping."""
import argparse


def example(visibility):
    return {"Resources": {
        "Worker": {"Type": "AWS::Lambda::Function", "Properties": {"Timeout": 10}},
        "Inbox": {"Type": "AWS::SQS::Queue", "Properties": {"VisibilityTimeout": visibility}},
        "Batch": {"Type": "AWS::Lambda::EventSourceMapping",
                  "Properties": {"MaximumBatchingWindowInSeconds": 1}},
    }}


def check(template):
    def value(resource_type, key):
        matches = [r["Properties"][key] for r in template["Resources"].values()
                   if r["Type"] == resource_type]
        if len(matches) != 1 or type(matches[0]) is not int or matches[0] < 0:
            raise ValueError(f"expected one literal {key}")
        return matches[0]
    timeout = value("AWS::Lambda::Function", "Timeout")
    window = value("AWS::Lambda::EventSourceMapping", "MaximumBatchingWindowInSeconds")
    visible = value("AWS::SQS::Queue", "VisibilityTimeout")
    target = 6 * timeout + window
    return visible, target, visible >= timeout, visible >= target


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("seconds", type=int, choices=[9, 10, 30, 60, 61])
    seconds = parser.parse_args().seconds
    visible, target, allowed, recommended = check(example(seconds))
    print(f"visibility={visible} target={target} mapping_time_ok={allowed} retry_budget_ok={recommended}")
