"""Optional integration check. Target only a disposable DynamoDB Local container."""
import argparse
from uuid import uuid4

import boto3
from botocore.config import Config


def run(port):
    client = boto3.client("dynamodb", region_name="us-east-1",
                          endpoint_url=f"http://127.0.0.1:{port}",
                          aws_access_key_id="local", aws_secret_access_key="local",
                          config=Config(proxies={}, retries={"max_attempts": 4}))
    name = "lab-" + uuid4().hex
    key = {"sku": {"S": "A"}}
    client.create_table(TableName=name, BillingMode="PAY_PER_REQUEST",
                        AttributeDefinitions=[{"AttributeName": "sku", "AttributeType": "S"}],
                        KeySchema=[{"AttributeName": "sku", "KeyType": "HASH"}])
    try:
        client.put_item(TableName=name, Item={**key, "units": {"N": "1"}, "rev": {"N": "0"}})

        def read():
            return client.get_item(TableName=name, Key=key, ConsistentRead=True)["Item"]

        snapshots = [read(), read()]
        results = []
        for item in snapshots:
            try:
                client.update_item(
                    TableName=name, Key=key,
                    UpdateExpression="SET #u = #u - :one, #v = #v + :one",
                    ConditionExpression="#v = :seen AND #u >= :one",
                    ExpressionAttributeNames={"#u": "units", "#v": "rev"},
                    ExpressionAttributeValues={":seen": item["rev"], ":one": {"N": "1"}})
                results.append("accepted")
            except client.exceptions.ConditionalCheckFailedException:
                results.append("conflict")
        final = read()
        assert results == ["accepted", "conflict"]
        assert (final["units"]["N"], final["rev"]["N"]) == ("0", "1")
        print(*results, "left=0 version=1")
    finally:
        client.delete_table(TableName=name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("port", type=int)
    run(parser.parse_args().port)
