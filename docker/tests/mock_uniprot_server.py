#!/usr/bin/env python3
"""Tiny local UniProt ID Mapping mock used by offline TAFFISH smoke tests."""

from __future__ import annotations

import json
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


JOB_ID = "taf-mock-job"
RESULT_TSV = (
    "From\tEntry\tEntry Name\tGene Names\n"
    "P00720\tP00720\tLYSC_CHICK\tLYZ\n"
)


class Handler(BaseHTTPRequestHandler):
    server_version = "TAFMockUniProt/1.0"

    def log_message(self, fmt: str, *args: object) -> None:
        return

    def _json(self, payload: dict[str, object], status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-UniProt-Release", "TAF_MOCK")
        self.send_header("X-UniProt-Release-Date", "20-May-2026")
        self.send_header("X-API-Deployment-Date", "20-May-2026")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        if self.path != "/idmapping/run":
            self._json({"error": "not found"}, status=404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        params = urllib.parse.parse_qs(raw)
        if not params.get("from") or not params.get("to") or not params.get("ids"):
            self._json({"error": "missing mapping fields"}, status=400)
            return
        self._json({"jobId": JOB_ID})

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == f"/idmapping/status/{JOB_ID}":
            self._json({"results": [{"from": "P00720", "to": "P00720"}], "failedIds": []})
            return
        if parsed.path == f"/idmapping/details/{JOB_ID}":
            host, port = self.server.server_address
            self._json(
                {
                    "redirectURL": (
                        f"http://{host}:{port}/idmapping/uniprotkb/results/{JOB_ID}"
                    )
                }
            )
            return
        if parsed.path in {
            f"/idmapping/uniprotkb/results/{JOB_ID}",
            f"/idmapping/uniprotkb/results/stream/{JOB_ID}",
        }:
            body = RESULT_TSV.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-UniProt-Release", "TAF_MOCK")
            self.send_header("X-UniProt-Release-Date", "20-May-2026")
            self.send_header("X-API-Deployment-Date", "20-May-2026")
            self.send_header("X-Total-Results", "1")
            self.end_headers()
            self.wfile.write(body)
            return
        self._json({"error": "not found"}, status=404)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: mock_uniprot_server.py PORTFILE", file=sys.stderr)
        return 2
    server = HTTPServer(("127.0.0.1", 0), Handler)
    Path(args[0]).write_text(str(server.server_address[1]))
    server.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
