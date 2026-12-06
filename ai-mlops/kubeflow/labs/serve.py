"""Small local-only custom KServe predictor; deliberately not a production server."""
import argparse
import json
import math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def predict(model, instances):
    if not isinstance(instances, list) or not 1 <= len(instances) <= 100:
        raise ValueError("instances must contain 1..100 rows")
    predictions = []
    for row in instances:
        if not isinstance(row, list) or len(row) != model["features"]:
            raise ValueError("each row must contain two numeric features")
        if any(type(value) not in (int, float) or not math.isfinite(value) or abs(value) > 1e6 for value in row):
            raise ValueError("features must be finite numbers with absolute value <= 1e6")
        distances = [sum((a - b) ** 2 for a, b in zip(row, center)) for center in model["centers"]]
        predictions.append(model["labels"][min(range(len(distances)), key=distances.__getitem__)])
    return {"predictions": predictions, "model_version": model["model_version"]}


def make_server(model_path, host="127.0.0.1", port=8080):
    model = json.loads(Path(model_path).read_text(encoding="utf-8"))
    if model.get("features") != 2 or model.get("labels") != [0, 1] or len(model.get("centers", [])) != 2:
        raise ValueError("unexpected model schema")
    if any(len(center) != 2 or any(type(v) not in (int, float) or not math.isfinite(v) for v in center) for center in model["centers"]):
        raise ValueError("invalid centroids")
    if not isinstance(model.get("model_version"), str) or not model["model_version"]:
        raise ValueError("model_version is required")

    class Handler(BaseHTTPRequestHandler):
        def respond(self, status, payload):
            body = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/v1/models/centroid":
                self.respond(200, {"name": "centroid", "ready": True, "model_version": model["model_version"]})
            else:
                self.respond(404, {"error": "unknown endpoint"})

        def do_POST(self):
            if self.path != "/v1/models/centroid:predict":
                self.respond(404, {"error": "unknown endpoint"})
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 65536:
                    raise ValueError("body size must be 1..65536 bytes")
                payload = json.loads(self.rfile.read(size))
                if not isinstance(payload, dict):
                    raise ValueError("body must be a JSON object")
                result = predict(model, payload.get("instances"))
            except (ValueError, UnicodeDecodeError) as exc:
                self.respond(400, {"error": str(exc)})
                return
            self.respond(200, result)

    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    make_server(args.model, args.host, args.port).serve_forever()
