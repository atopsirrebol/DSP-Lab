"""Run on Orange Pi only. No hardware is opened when imported."""
import ctypes as c, sys, wave, time, threading, json, re, os
from pathlib import Path
from array import array
F=16000
def plan(source,mode,route,gain):
    if mode not in ('ambient','echo','near','double') or route not in ('L','R','LR') or gain not in (-12,-6,0,3,6):
        raise ValueError('bad plan')
    with wave.open(str(source)) as f:
        if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes())!=(1,2,F,32*F):raise ValueError('use note 14 speech reference')
        x=array('h',f.readframes(32*F))
    if max(map(abs,x))>63 or max(map(abs,x))<50:raise ValueError('reference outside calibrated limits')
    y=array('h',[0])*(12*F)
    if mode in ('echo','double'):
        for t,j in [(1,1),(11,30)]:y[t*F:t*F+6400]=x[j*F:j*F+6400]
        y[2*F:10*F]=array('h',(round(v*10**(gain/20)) for v in x[2*F:10*F]))
        for i in range(320):y[10*F-1-i]=round(y[10*F-1-i]*i/320)
    stereo=array('h',[0])*(len(y)*2)
    if 'L' in route:stereo[::2]=y
    if 'R' in route:stereo[1::2]=y
    return stereo

def capture(key,mode,route,gain):
    if not re.fullmatch('[a-z0-9_]{1,48}',key):raise ValueError('bad key')
    os.umask(0o077)
    x=plan('source.wav',mode,route,gain)
    folder=Path(key);folder.mkdir()
    lib=c.CDLL('libasound.so.2')
    def check(n):
        if n<0:raise OSError(-n,'ALSA')
        return n
    def device(kind,ch):
        h=c.c_void_p()
        check(lib.snd_pcm_open(c.byref(h),b'hw:L16K6Ch,0',kind,1))
        check(lib.snd_pcm_nonblock(h,0))
        check(lib.snd_pcm_set_params(h,2,3,ch,F,0,100000))
        return h
    rec=device(1,6);play=device(0,2)
    buf=c.create_string_buffer(x.tobytes()); N=len(x)//2
    out=c.create_string_buffer(N*12)
    stop=threading.Event(); errors=[];done=[]
    def writer():
        try:
            n=0
            while n<N and not stop.is_set():
                n+=check(lib.snd_pcm_writei(play,c.byref(buf,n*4),min(320,N-n)))
            if n==N:check(lib.snd_pcm_drain(play));done.append(True)
        except Exception as e:errors.append(str(e));stop.set()
    def save(name,ch,data):
        with wave.open(str(folder/name),'wb') as f:
            f.setparams((ch,2,F,0,'NONE',''));f.writeframes(data)
    save('play.wav',2,x.tobytes())
    n=0
    check(lib.snd_pcm_start(rec))
    w=threading.Thread(target=writer,daemon=True);w.start()
    try:
        while n<N:
            if (folder/'STOP').exists() or stop.is_set():raise RuntimeError(errors or 'cancelled')
            n+=check(lib.snd_pcm_readi(rec,c.byref(out,n*12),min(320,N-n)))
            if n%4000==0:
                a=memoryview(out).cast('B')[(n-4000)*12:n*12].cast('h')
                print(json.dumps([n/F]+[max(map(abs,a[i::6])) for i in range(2,6)]),flush=True)
        w.join(2)
        if not done:raise RuntimeError('incomplete playback')
    finally:
        stop.set()
        ok=n==N and bool(done)
        save('six.wav' if ok else 'partial.wav',6,out.raw[:12*n])
        (folder/'meta.json').write_text(json.dumps(dict(id=key,mode=mode,route=route,gain=gain,frames=n,complete=ok,rate=F,spacing_mm=33)))
if __name__=='__main__':
    if len(sys.argv)!=6 or sys.argv[1]!='--record':raise SystemExit('use --record ID MODE L|R|LR GAIN')
    capture(*sys.argv[2:5],int(sys.argv[5]))
