"""Local-only countdown controller. Opening the page never starts a take."""
import json,sys,time,threading,secrets,subprocess
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import rem02
from bench import run
HERE=Path(__file__).resolve().parent
PLAN=[('ambient',0),('echo',0),('echo',3),('echo',6),('near',0),('double',6)]
lock=threading.Lock()
stop=threading.Event()
state={'phase':'idle'}
def update(**v):
    with lock:state.update(v)

def batch(cfg,demo=False):
    folders=[]
    try:
        if not demo:
            if not all(Path(cfg[k]).is_file() for k in ['source','exe']):raise ValueError('check files')
            if not (Path(cfg['nkf'])/'nkf_epoch70.pt').is_file():raise ValueError('missing NKF')
            cfg=dict(cfg,root=str(Path(cfg['root']).parent/('session_'+secrets.token_hex(5))))
        for i,(mode,gain) in enumerate(PLAN):
            update(i=i,phase='ready',seconds=7)
            for n in range(7,0,-1):
                update(seconds=n)
                if stop.wait(1):return
            update(phase='link',seconds=0)
            def emit(e):
                if 'progress' in e:
                    t=e['progress'][0]
                    update(phase='record',seconds=t)
                if stop.is_set():raise InterruptedError()
            if demo:
                for tick in range(48):
                    emit({'progress':[tick/4]})
                    if stop.wait(.25):return
            else:
                folders.append(rem02.record(cfg,mode,'LR',gain,emit))
            if stop.is_set():return
        if demo:return
        update(phase='evaluate',seconds=0)
        result=run(cfg,folders)
        (Path(cfg['root'])/'scores.json').write_text(json.dumps(result,allow_nan=False))
        update(result=result)
    except InterruptedError:pass
    except Exception as e:
        print(type(e).__name__,e,flush=True)
        update(phase='error')
        return
    finally:
        if state['phase']!='error':update(phase='stopped' if stop.is_set() else 'done')
        update(busy=False)

class Handler(BaseHTTPRequestHandler):
    def reply(self,b,kind='application/json'):
        self.send_response(200)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.end_headers();self.wfile.write(b)
    def do_GET(self):
        if self.headers.get('Host')!=HOST:return self.send_error(403)
        if self.path=='/':return self.reply((HERE/'index.html').read_bytes(),'text/html')
        if self.path=='/state':
            with lock:b=json.dumps(state).encode()
            return self.reply(b)
        self.send_error(404)
    def do_POST(self):
        if self.headers.get('Host')!=HOST or self.headers.get('Origin')!='http://'+HOST or self.headers.get('X-Lab')!='16':return self.send_error(403)
        if self.path=='/stop':stop.set()
        elif self.path in ('/demo','/start'):
            with lock:
                if state.get('busy'):return self.send_error(409)
                demo=self.path=='/demo'
                if not demo and not config:return self.send_error(403)
                stop.clear();state.clear();state.update(phase='ready',busy=True,demo=demo,i=0,seconds=7)
            threading.Thread(target=batch,args=(config,demo),daemon=True).start()
        else:return self.send_error(404)
        self.reply(b'{}')

HOST='127.0.0.1:8616'
if __name__=='__main__':
    config=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')) if len(sys.argv)>1 else None
    ThreadingHTTPServer(('127.0.0.1',8616),Handler).serve_forever()
