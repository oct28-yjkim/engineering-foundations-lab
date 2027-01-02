"""A loopback-only HTTP fixture that reads its response from a file at startup."""

import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--ready-file", required=True, type=Path)
    args = parser.parse_args()
    try:
        message = args.config.read_bytes()
    except OSError as error:
        parser.exit(1, f"config: {error}\n")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/health":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(message)))
            self.end_headers()
            self.wfile.write(message)

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        port = server.server_address[1]
        temporary = args.ready_file.with_suffix(".tmp")
        temporary.write_text(f"{port}\n", encoding="ascii")
        temporary.replace(args.ready_file)
        print(f"listening port={port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
