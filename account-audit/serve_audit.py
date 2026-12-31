#!/usr/bin/env python3
"""Loopback-only audit desk. CSV stays on this machine and is never stored."""
import argparse
import csv
import json
import os
import secrets
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from account_audit import Invalid, MAX_BYTES, run

ROOT=Path(__file__).resolve().parent
class Handler(BaseHTTPRequestHandler):
    server_version="PayoutProof/1"
    def log_message(self,*args):pass # do not log input or file names
    def send_payload(self,status,kind,body):
        self.send_response(status);self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(body)));self.send_header("Cache-Control","no-store")
        self.send_header("Referrer-Policy","no-referrer");self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; script-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers();self.wfile.write(body)
    def expected(self):return f"127.0.0.1:{self.server.server_port}"
    def do_GET(self):
        if self.headers.get("Host")!=self.expected():return self.send_payload(403,"text/plain",b"Local access only.")
        if self.path=="/":
            return self.send_payload(200,"text/html; charset=utf-8",(ROOT/"audit.html").read_bytes().replace(b"__NONCE__",self.server.csrf.encode()))
        allowed={"/desk.js":("text/javascript","desk.js"),"/sample.csv":("text/csv","example-testnet.csv")}
        if self.path in allowed:
            kind,name=allowed[self.path];return self.send_payload(200,kind,(ROOT/name).read_bytes())
        return self.send_payload(404,"text/plain",b"Not found.")
    def do_POST(self):
        if (self.path!="/audit" or self.headers.get("Host")!=self.expected()
                or self.headers.get("Origin")!="http://"+self.expected()
                or self.headers.get("X-Audit-Session")!=self.server.csrf
                or self.headers.get_content_type()!="application/json"):
            return self.send_payload(403,"text/plain",b"Local audit desk only.")
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 1<=n<=MAX_BYTES*2:raise Invalid("INPUT_SIZE")
            payload=json.loads(self.rfile.read(n))
            if not isinstance(payload,dict) or set(payload)!={"csv","source","pages"}:raise Invalid("INVALID_INPUT")
            res=run(payload["csv"],payload["source"],payload["pages"])
            return self.send_payload(200,"application/json",json.dumps(res).encode())
        except (ValueError,TypeError,KeyError,OSError,csv.Error) as e:
            msg=str(e) if isinstance(e,Invalid) else "INVALID_INPUT"
            return self.send_payload(400,"application/json",json.dumps({"error":msg}).encode())

def make_server(port=0):
    server=HTTPServer(("127.0.0.1",port),Handler);server.csrf=secrets.token_hex(24)
    return server
if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--port",type=int,default=8789)
    args=ap.parse_args()
    with make_server(args.port) as s:
        print("Open http://127.0.0.1:%d/  |  Ctrl-C to stop"%s.server_port,flush=True)
        try:s.serve_forever()
        except KeyboardInterrupt:pass
