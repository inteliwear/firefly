#!/usr/bin/env python3
"""Loopback-only deterministic AI fixture for native app integration tests; no model is called."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[2]/'firmware/examples/ReferenceBlink/ReferenceBlink.ino').read_text()


class Mock(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_OPTIONS(self):
        self.send_response(204);self.send_header('Access-Control-Allow-Origin','*');self.send_header('Access-Control-Allow-Headers','Content-Type, Authorization');self.send_header('Access-Control-Allow-Methods','POST, OPTIONS');self.end_headers()
    def do_POST(self):
        request=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        messages=request['messages']
        repaired=any(m['role']=='user' and 'compiler errors' in m['content'] for m in messages)
        candidate=SOURCE if repaired else 'This intentionally fails to compile'
        value={'choices':[{'message':{'role':'assistant','content':json.dumps({'source':candidate,'summary':'Deterministic fixture: PB12 blink, repaired using compiler feedback.'})}}]}
        data=json.dumps(value).encode()
        self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Access-Control-Allow-Origin','*');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
        print(json.dumps({'model':request['model'],'messages':len(messages),'repair':repaired}),flush=True)


if __name__=='__main__':
    print('Test-only AI endpoint: http://127.0.0.1:8781/v1/chat/completions',flush=True)
    HTTPServer(('127.0.0.1',8781),Mock).serve_forever()
