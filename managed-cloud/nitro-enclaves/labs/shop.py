"""Tiny offline experiments. No credentials, encryption, attestation or cloud calls."""
import argparse
import json
import socket
from pathlib import Path

ORDER = dict(order_id="B-102", policy_id="P2-v2", days=3, amount=16000, memo="lab-only")
PUBLIC = ("order_id", "policy_id", "days")
RULES = {"P2-v1": 7, "P2-v2": 3}
DEVICE = "aws.ec2.nitro/nitro_enclaves"
LAB = Path(__file__).resolve().parent


def boundary(early=False, echo=False):
    """Classify what the parent receives, not what hardware enforces."""
    before = ORDER if early else {"envelope": "opaque"}
    after = ORDER if echo else project(ORDER)
    return [name for name, data in (("input", before), ("output", after))
            if {"memo", "amount"}.intersection(data)]


def fits(count, pool_cpu=4, pool_mib=3072, cpu=2, mib=1024):
    # One shared pool on an example SMT-enabled node. Four is the service limit.
    if not all(type(v) is int and v > 0 for v in (count, pool_cpu, pool_mib, cpu, mib)):
        return False
    return cpu % 2 == 0 and count <= 4 and cpu * count <= pool_cpu and mib * count <= pool_mib


def phase(commands):
    current = "empty"
    transitions = {("empty", "build"): "ready", ("ready", "run"): "running",
                   ("running", "terminate"): "ready"}
    for cmd in commands:
        current = transitions.get((current, cmd), "invalid")
    return current


def receive(sock, limit=128):
    """A newline terminates one short request. Read through arbitrary fragments."""
    data = bytearray()
    while len(data) <= limit:
        chunk = sock.recv(1)
        if not chunk:
            raise ValueError("incomplete")
        if chunk == b"\n":
            obj = json.loads(data)
            if type(obj) is not dict or set(obj) != {"order_id"} or type(obj["order_id"]) is not str:
                raise ValueError("schema")
            return obj
        data.extend(chunk)
    raise ValueError("too long")


def exchange(parts):
    # socketpair is a local byte stream. It does not use AF_VSOCK.
    client, server = socket.socketpair()
    with client, server:
        client.settimeout(2)
        server.settimeout(2)
        for part in parts:
            client.sendall(part)
        client.shutdown(socket.SHUT_WR)
        return receive(server)["order_id"]


def response_kind(reply):
    if reply.get("Plaintext"):
        return "plaintext"
    return "wrapped" if reply.get("CiphertextForRecipient") else "empty"


def permitted(role, image, approved=("A",)):
    # A/B are labels for measured images. No real KMS request or PCR verification.
    return role == "shop" and image not in (None, "zero") and image in approved


def inspect_node(node, requested=1):
    # A teaching fixture. Counts already bound requests, not actual scheduler state.
    qty = int(node["status"]["allocatable"].get(DEVICE, "0"))
    free = qty - node["bound"]
    return "candidate" if 0 < requested <= free else "pending"


def authorize(assignment, requested, action, actual):
    # assignment comes from a simulated independent verifier, never from the caller.
    return bool(assignment) and assignment == requested == actual and action == "lookup_order"


def choose_runtime(scope, trust_host):
    if scope == "function":
        return "enclave"
    if scope == "pod":
        return "isolated-sandbox" if trust_host else "confidential-sandbox"
    raise ValueError("unknown scope")


def project(order):
    # A trusted assignment pins the order and policy version for this exercise.
    days = order.get("days")
    if (order.get("order_id") != "B-102" or order.get("policy_id") != "P2-v2"
            or type(days) is not int or days != RULES["P2-v2"]):
        raise ValueError("invalid order")
    return {key: order[key] for key in PUBLIC}


def tool_message(call, order, assignment):
    args = call.get("input")
    tid = call.get("toolUseId")
    if (type(tid) is not str or not tid or type(args) is not dict or set(args) != {"order_id"}
            or not authorize(assignment, args["order_id"], call.get("name"), order.get("order_id"))):
        raise ValueError("denied")
    result = {"toolUseId": tid, "content": [{"json": project(order)}]}
    return {"role": "user", "content": [{"toolResult": result}]}


def decide(image, approved, call, order, assignment):
    if not permitted("shop", image, approved):
        return "stop-image"
    try:
        tool_message(call, order, assignment)
    except ValueError:
        return "stop-order"
    return "send-minimal"


def demo(n):
    call = dict(name="lookup_order", toolUseId="turn7", input={"order_id": "B-102"})
    if n == 1:
        for a, b in [(False, False), (True, False), (False, True)]:
            print(f"early={a} echo={b} exposure={','.join(boundary(a, b)) or 'none'}")
    elif n == 2:
        for count in (1, 2, 3):
            print(f"count={count} vcpu={count*2}/4 memory={count*1024}/3072 fit={fits(count)}")
    elif n == 3:
        for commands in ["run", "build", "build run", "build run terminate"]:
            print(commands, "=>", phase(commands.split()))
    elif n == 4:
        for tail in (b'102"}\n', b'102"}'):
            try:
                print(exchange([b'{"order_id":"B-', tail]))
            except ValueError as error:
                print(error)
    elif n == 5:
        for reply in [{"Plaintext": "example"}, {"CiphertextForRecipient": "example"}, {}]:
            print(next(iter(reply), "missing"), response_kind(reply))
    elif n == 6:
        for role, image in [("shop", "A"), ("shop", "B"), ("shop", None),
                            ("shop", "zero"), ("other", "A")]:
            print(f"role={role} image={image} allow={permitted(role, image)}")
    elif n == 7:
        for node in json.loads((LAB / "nodes.json").read_text(encoding="utf-8")):
            print(node["name"], inspect_node(node))
    elif n == 8:
        for assigned, oid, op in [("B-102", "B-102", "lookup_order"), (None, "B-102", "lookup_order"),
                                  ("B-102", "B-101", "lookup_order"), ("B-102", "B-102", "refund")]:
            print(assigned, oid, op, authorize(assigned, oid, op, "B-102"))
    elif n == 9:
        for scope, trusted in [("function", False), ("pod", True), ("pod", False)]:
            print(scope, "trust_host=" + str(trusted), choose_runtime(scope, trusted))
    elif n == 10:
        for row in [ORDER, dict(ORDER, days=7), dict(ORDER, policy_id="P2-v1", days=7)]:
            try:
                print(json.dumps(project(row)))
            except ValueError:
                print(row["policy_id"], row["days"], "rejected")
    elif n == 11:
        print(json.dumps(tool_message(call, ORDER, "B-102")))
        for change in [dict(name="refund"), dict(toolUseId="")]:
            try:
                tool_message(dict(call, **change), ORDER, "B-102")
            except ValueError:
                print(next(iter(change)), "denied")
    elif n == 12:
        for allow in [("A",), ("A", "B"), ("B",)]:
            for image in "AB":
                print("".join(allow), image, decide(image, allow, call, ORDER, "B-102"))
        print("wrong-order", decide("B", ("B",), call, ORDER, "B-101"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson", type=int, choices=range(1, 13))
    demo(parser.parse_args().lesson)
