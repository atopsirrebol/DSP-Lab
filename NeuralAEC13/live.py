"""Local dashboard and finite synchronized acquisition. No hardware opens by default."""
from session13 import *
import argparse,json,threading,time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from collections import deque
p=argparse.ArgumentParser()
g=p.add_mutually_exclusive_group()
g.add_argument('--list',action='store_true')
g.add_argument('--session')
g.add_argument('--capture',type=Path,help='NEW directory; plays audio and records six channels')
p.add_argument('--devices',nargs=2,type=int)
p.add_argument('--order',default='2,3,4,5')
p.add_argument('--port',type=int,default=8813)
p.add_argument('--confirm-play-record',action='store_true')
args=p.parse_args()
order=list(map(int,args.order.split(',')))
if sorted(order)!=[2,3,4,5]:p.error('order must permute 2,3,4,5')
if args.list or args.capture:
    import sounddevice as sd
    if args.list:print(sd.query_devices());sys.exit()
if args.capture:
    if not args.confirm_play_record or not args.devices:p.error('need devices and explicit playback/record switch')
    for dev,kind in zip(args.devices,['input','output']):
        name=sd.query_devices(dev,kind)['name'].lower()
        if not any(word in name for word in ('xvf','respeaker','xmos')):p.error('check Flex device '+name)
    sd.check_input_settings(device=args.devices[0],channels=6,samplerate=F,dtype='float32')
    sd.check_output_settings(device=args.devices[1],channels=2,samplerate=F,dtype='float32')
    args.capture.mkdir(parents=True)
    x=scene()[0]
    x=(63/32768)*x/abs(x).max()
    sf.write(args.capture/'play.wav',x,F,subtype='FLOAT')
    x=np.pad(x,F).astype('f')
    six=np.zeros((len(x),6),'f')
    sent=0;error=[];finished=threading.Event()
    def callback(data,out,n,info,status):
        global sent
        out.fill(0)
        if status:
            error.append(str(status));raise sd.CallbackAbort
        k=min(n,len(x)-sent)
        six[sent:sent+k]=data[:k]
        out[:k]=x[sent:sent+k,None]
        sent+=k
        if sent>=len(x):raise sd.CallbackStop
    label='Flex · 未对齐预览'
elif args.session:
    x,d,board,_=load(args.session,order);label='Flex · 同步回放'
else:
    x,d,_,_=scene();label='模拟四麦 · 噪声激励'
history=deque(maxlen=400);lock=threading.Lock()
class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path=='/':body=Path(__file__).with_name('index.html').read_bytes();mime='text/html'
        elif self.path=='/metrics':
            with lock:rows=list(history)
            body=json.dumps(dict(label=label,rows=rows),allow_nan=False).encode();mime='application/json'
        else:self.send_error(404);return
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8');self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',args.port),Page)
threading.Thread(target=server.serve_forever,daemon=True).start()
engine=Engine()
print(f'http://127.0.0.1:{args.port} · {label}',flush=True)
def process(i,m):
    _,_,_,row=engine.push(x[i:i+H],m)
    row['t']=round(i/F-(1 if args.capture else 0),3)
    if args.capture:row['board']=round(db(six[i:i+H,0]),1)
    if args.session:row['board']=round(db(board[i:i+H]),1)
    with lock:history.append(row)
if args.capture:
    print('Play timeline: quiet until 13 s, speak 13-17 s and 18-29 s, then quiet.',flush=True)
    with sd.Stream(device=tuple(args.devices),samplerate=F,channels=(6,2),dtype='float32',
                   blocksize=H,callback=callback,finished_callback=finished.set):
        for i in range(0,len(x),H):
            deadline=time.monotonic()+3
            while sent<i+H and not error and time.monotonic()<deadline:time.sleep(.002)
            if error or sent<i+H:raise RuntimeError(error or 'capture timeout')
            process(i,six[i:i+H,order].astype(float))
        if not finished.wait(3) or error:raise RuntimeError(error or 'stream timeout')
    sf.write(args.capture/'six.wav',six,F,subtype='FLOAT')
    load(args.capture,order)
else:
    start=time.monotonic()
    for i in range(0,len(x),H):
        time.sleep(max(0,start+(i+H)/F-time.monotonic()))
        process(i,d[i:i+H])
label+=' · 已结束'
print('Complete. Ctrl+C to exit.',flush=True)
try:threading.Event().wait()
except KeyboardInterrupt:server.shutdown()