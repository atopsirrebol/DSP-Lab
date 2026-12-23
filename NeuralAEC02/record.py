"""Prepare / capture / synchronize. No device opens unless 'usb' is requested."""
from pathlib import Path
import numpy as np, soundfile as sf, subprocess, sys, argparse
F=16000
N=32*F
def read(path):
    if Path(path).suffix.lower()=='.wav':
        y,fs=sf.read(path,always_2d=True)
        if fs==F:return y
    import imageio_ffmpeg
    import io
    b=subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i',str(path),'-ar','16000','-c:a','pcm_s16le','-f','wav','pipe:1'])
    return sf.read(io.BytesIO(b),always_2d=True)[0]
def marker(reverse):
    t=np.arange(6400)/F
    y=np.sin(2*np.pi*(550*t+3900*t*t))*np.hanning(len(t))*.18
    return y[::-1] if reverse else y
def prepare(p,source):
    x=np.zeros(N)
    if source:
        y=read(source)[:,0]
    else:
        rng=np.random.default_rng(99)
        y=np.convolve(rng.normal(size=N),.94**np.arange(60))[:N]
        y*=.55+.45*np.sin(2*np.pi*3.4*np.arange(N)/F)
    if not np.isfinite(y).all() or np.std(y)<1e-6:raise ValueError('silent playback')
    y=np.resize(y,N)
    y=y/max(abs(y))*.55
    for l,h in [(2,12),(18,29)]:
        x[l*F:h*F]=y[l*F:h*F]
    for j,t in enumerate([1,30]):x[t*F:t*F+6400]=marker(j)
    sf.write(p/'play.wav',x,F,subtype='PCM_16')
    import base64
    html=Path(__file__).with_name('guide.tpl').read_text(encoding='utf8')
    (p/'guide.html').write_text(html.replace('WAVE',base64.b64encode((p/'play.wav').read_bytes()).decode()),encoding='utf8')
def locate(y,rev):
    w=marker(rev)
    n=1<<(len(y)+len(w)-1).bit_length()
    score=np.fft.irfft(np.fft.rfft(y,n)*np.fft.rfft(w[::-1],n),n)[len(w)-1:len(y)]
    k=int(np.argmax(abs(score)))
    c=abs(score[k])/(np.linalg.norm(w)*np.linalg.norm(y[k:k+len(w)])+1e-15)
    if c<.22:raise ValueError(f'Pilot correlation too low {c:.3f}')
    return k,round(float(c),4)
def align(p,a,mic,board):
    if len(a)<31*F or len(a)>180*F:raise ValueError('Expected 31–180 seconds')
    if not 0<=mic<a.shape[1]:raise ValueError('mic channel')
    if board is not None and (a.shape[1]!=6 or not 0<=board<6 or board==mic):raise ValueError('check six-channel map')
    y=a[:,mic]
    i,c=locate(y,0);j,d=locate(y,1)
    ratio=(j-i)/(29*F)
    ppm=(ratio-1)*1e6
    if abs(ppm)>1500:raise ValueError('Check dropouts / speed / pilots')
    # Preserve 8 ms of causal margin before main acoustic peak.
    u=i+(np.arange(N)-F-128)*ratio
    if u[0]<0 or u[-1]>=len(y):raise ValueError('Record extra time at both ends')
    x=read(p/'play.wav')[:,0]
    if len(x)!=N:raise ValueError('wrong reference')
    def warp(v):return np.interp(u,np.arange(len(y)),v)
    micwave=warp(y)
    if any(np.std(micwave[l*F:h*F])<1e-5 for l,h in [(4,11),(13,17),(19,27)]):
        raise ValueError('missing far, near or mixed speech')
    np.column_stack([x,micwave]).tofile(p/'pair.bin')
    if board is not None:warp(a[:,board]).tofile(p/'board.bin')
    import json
    result=dict(first=i,last=j,ppm=round(ppm,2),correlation=[c,d],mic=mic,board=board,
                input_over=int(np.sum(abs(y)>=.9999)))
    (p/'sync.json').write_text(json.dumps(result))
    print(result)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['prepare','devices','usb','import'])
    parser.add_argument('folder',nargs='?',type=Path)
    parser.add_argument('--file')
    parser.add_argument('--mic',type=int,default=0)
    parser.add_argument('--board',type=int)
    parser.add_argument('--devices',nargs=2,type=int)
    args=parser.parse_args();p=args.folder
    if args.mode=='devices':
        import sounddevice as sd
        sys.stdout.reconfigure(errors='replace');print(sd.query_devices());sys.exit()
    p.mkdir(exist_ok=True,parents=True)
    if (p/'pair.bin').exists() or (args.mode=='usb' and (p/'six.wav').exists()):raise SystemExit('Use a new session folder')
    if args.mode=='prepare':prepare(p,args.file)
    elif args.mode=='import':align(p,read(args.file),args.mic,args.board)
    else:
        import sounddevice as sd,time
        if not args.devices or args.board is None:raise ValueError('Specify confirmed devices, mic and board')
        for idx,kind in zip(args.devices,['input','output']):
            name=sd.query_devices(idx,kind)['name'].lower()
            if not any(s in name for s in ['xvf','respeaker','xmos']):raise ValueError(name)
        x=read(p/'play.wav')[:,0]
        out=np.pad(np.repeat(x[:,None],2,axis=1),((F,F),(0,0)))
        captured=sd.playrec(out,F,channels=6,device=tuple(args.devices),dtype='float32',blocking=False)
        for sec in range(34):
            print(sec-1,'SPEAK' if 13<=sec<29 else 'QUIET',flush=True)
            time.sleep(1)
        status=sd.wait()
        if status:raise RuntimeError(str(status))
        sf.write(p/'six.wav',captured,F,subtype='FLOAT')
        align(p,captured,args.mic,args.board)
