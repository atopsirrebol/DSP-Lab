"""Paced WAV replay or synchronous multichannel capture. No audio served over HTTP."""
import argparse,threading,time,subprocess,json
from pathlib import Path
from collections import deque
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from contextlib import nullcontext
import numpy as np
import soundfile as sf
here=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
src=parser.add_mutually_exclusive_group(required=True)
src.add_argument('--input')
src.add_argument('--device',type=int)
src.add_argument('--list',action='store_true')
parser.add_argument('--channels',type=int)
parser.add_argument('--ref',type=int)
parser.add_argument('--mic',type=int)
parser.add_argument('--exe',default='build/aec11')
parser.add_argument('--model',default=here.parent/'NeuralAEC07/res.onnx')
parser.add_argument('--output')
parser.add_argument('--port',type=int,default=8811)
parser.add_argument('--offline',action='store_true')
args=parser.parse_args()
if args.list or args.device is not None:
    import sounddevice as sd
    if args.list:print(sd.query_devices());raise SystemExit
    if args.offline or None in (args.channels,args.ref,args.mic):
        parser.error('live input requires --channels --ref --mic and real time')
    ch=args.channels
    stream=sd.InputStream(device=args.device,channels=ch,samplerate=16000,blocksize=256,dtype='float32')
    left=None
else:
    stream=sf.SoundFile(args.input)
    ch=stream.channels
    left=len(stream)
    if stream.samplerate!=16000:parser.error('expected 16 kHz')
    if ch==2 and args.ref is args.mic is None:args.ref,args.mic=0,1
    if args.output and Path(args.input).resolve()==Path(args.output).resolve():parser.error('choose a new output')
if None in (args.ref,args.mic) or not 0<=args.ref<ch or not 0<=args.mic<ch or args.ref==args.mic:
    parser.error('choose distinct zero-based --ref and --mic')
history=deque(maxlen=375)
lock=threading.Lock()
class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path=='/':body=(here/'index.html').read_bytes();mime='text/html'
        elif self.path=='/metrics':
            with lock:data=list(history)
            body=json.dumps(data,allow_nan=False).encode();mime='application/json'
        else:self.send_error(404);return
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers();self.wfile.write(body)
    def log_message(self,*args):pass
if not args.offline:
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Page)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    print(f'http://127.0.0.1:{args.port}/',flush=True)
proc=subprocess.Popen([str(Path(args.exe).resolve()),args.model],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
errors=[]
def feed():
    try:
        with proc.stdin,stream:
            start=time.monotonic();count=0
            while True:
                if args.input:
                    chunk=stream.read(256,dtype='float64',always_2d=True)
                    if not len(chunk):break
                    count+=len(chunk)
                    if not args.offline:time.sleep(max(0,start+count/16000-time.monotonic()))
                else:
                    chunk,overflow=stream.read(256)
                    if overflow:raise RuntimeError('capture overflow, restart to reset AEC')
                proc.stdin.write(chunk[:,[args.ref,args.mic]].astype('<f8').tobytes())
                proc.stdin.flush()
    except Exception as e:errors.append(e)
worker=threading.Thread(target=feed,daemon=True)
worker.start()
try:
    with (sf.SoundFile(args.output,'x',16000,1,subtype='FLOAT') if args.output else nullcontext()) as wav:
        i=0
        while packet:=proc.stdout.read(304*4):
            a=np.frombuffer(packet,'<f4')
            if len(a)!=304 or a[0]!=i or not np.isfinite(a).all():raise ValueError('bad packet')
            i+=1
            if left==0:continue
            if wav:wav.write(a[48:][:left])
            if left is not None:left=max(0,left-256)
            with lock:history.append([float(f'{v:.5g}') if j else int(v) for j,v in enumerate(a[:48])])
    code=proc.wait()
    worker.join(1)
    if errors:raise errors[0]
    if code or left:raise RuntimeError(f'engine exit {code}, missing samples {left}')
    if not args.offline:
        print('Replay complete. Ctrl+C to close dashboard.',flush=True)
        threading.Event().wait()
except KeyboardInterrupt:pass
finally:
    if proc.poll() is None:proc.kill()
    proc.wait()
    if not args.offline:server.shutdown()