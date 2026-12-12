#!/usr/bin/env python3
"""Serve the simulator with a local-only C++ compiler endpoint. No hardware is accessed."""
import argparse,http.server,json,pathlib,subprocess,sys,tempfile,urllib.parse
ROOT=pathlib.Path(__file__).resolve().parents[1]
class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(ROOT/'simulator/dist'),**kwargs)
    def do_POST(self):
        if self.path!='/compile':self.send_error(404);return
        # Only the simulator served from this exact loopback origin may invoke the compiler.
        origin=self.headers.get('Origin')
        if self.headers.get('Host') not in {f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}:
            self.send_error(403,'Use the loopback simulator URL');return
        if origin and origin!='http://'+self.headers.get('Host',''):
            self.send_error(403,'Compiler is available only to this local simulator');return
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=32768:raise ValueError('Sketch request too large')
            request=json.loads(self.rfile.read(n));source=request['source']
            if not isinstance(source,str):raise ValueError('Expected sketch source text')
            outbase=ROOT.parent/'.build/firefly-simulator';outbase.mkdir(parents=True,exist_ok=True)
            with tempfile.TemporaryDirectory(dir=outbase) as temp:
                out=pathlib.Path(temp);sketch=out/'Sketch.ino';sketch.write_text(source)
                proc=subprocess.run([sys.executable,str(ROOT/'tools/build.py'),'--app-only','--no-assets','--sketch',str(sketch),'--output',str(out)],capture_output=True,text=True,timeout=25)
                if proc.returncode:
                    body=(proc.stderr+proc.stdout)[-12000:].encode();self.send_response(422);self.send_header('Content-Type','text/plain; charset=utf-8')
                else:
                    body=(out/'Sketch.uf2').read_bytes();self.send_response(200);self.send_header('Content-Type','application/octet-stream')
                self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        except (ValueError,KeyError,json.JSONDecodeError) as e:self.send_error(400,str(e))
        except subprocess.TimeoutExpired:self.send_error(408,'Compilation timed out')
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port',type=int,default=8774);a=p.parse_args()
    server=http.server.ThreadingHTTPServer(('127.0.0.1',a.port),Handler)
    print(f'FireFLY simulator: http://127.0.0.1:{a.port}',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
