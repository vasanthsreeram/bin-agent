"""Offline Chat Completions fixture. No API key, model download or network service needed."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import json, os, platform, subprocess, sys, tempfile, threading

ROOT = Path(__file__).resolve().parent

class Demo(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        if self.path != '/v1/chat/completions':
            return self.send_error(404)
        req=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if 'Authorization' in self.headers or req['model']!='offline':
            return self.send_error(400)
        messages=req['messages']
        assert req['tools'][0]['function']['name']=='bash'
        last=messages[-1]
        msg={'role':'assistant'}
        if last['role']=='tool':
            assert last['tool_call_id']=='demo'
            msg['content']='Tool result: '+last['content']
        elif last['content'].lower()=='tool':
            command="printf 'Hello from Bash'"
            msg.update(content=None,tool_calls=[dict(id='demo', type='function',
                function=dict(name='bash',arguments=json.dumps(dict(command=command))))])
        else:
            n=sum(1 for m in messages if m['role']=='user')
            msg['content']=f"Offline turn {n}: "+last['content']
        buf=json.dumps({'choices':[{'message':msg}]}).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(buf)))
        self.end_headers()
        self.wfile.write(buf)

def run(binary, test=False):
    with HTTPServer(('127.0.0.1',0),Demo) as server, tempfile.TemporaryDirectory() as work:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        env=dict(PATH=os.environ['PATH'],HOME=work,MODEL='offline',
                 URL=f'http://127.0.0.1:{server.server_port}/v1/chat/completions')
        cmd=[str(ROOT/'bin'/binary)]
        if not test:
            print('Offline demo. Type tool to review a fixed printf command, or /quit to exit.', flush=True)
            return subprocess.call(cmd,env=env,cwd=work)
        for answer in ('y','n',''):
            r=subprocess.run(cmd,input='hello\ntool\n'+answer+'\nagain\n/quit\n',text=True,
                             capture_output=True,timeout=12,env=env,cwd=work)
            assert r.returncode==0 and 'Offline turn 1: hello' in r.stdout and 'Offline turn 3: again' in r.stdout, r
            assert 'Tool result: '+('Hello from Bash' if answer=='y' else 'Denied') in r.stdout, r
        r=subprocess.run(cmd,input='tool\n',text=True,capture_output=True,env=env,cwd=work,timeout=12)
        assert 'Tool result: Denied' in r.stdout, r
        print(binary,'PASS: chat, approval, denial, blank, EOF and history')

if __name__=='__main__':
    native={('Linux','x86_64'):'agent-linux-x86_64',('Darwin','arm64'):'agent-macos-arm64'}.get((platform.system(),platform.machine()))
    if '--test' in sys.argv:
        run('agent',True)
        if native:run(native,True)
    else:
        sys.exit(run(native if native and '--native' in sys.argv else 'agent'))
