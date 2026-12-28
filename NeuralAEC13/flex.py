"""One fixed 34-second Flex-only duplex run. No third party Python modules."""
import pathlib, ctypes as c, sys, wave, threading
lib=c.CDLL('libasound.so.2')
def check(n):
    if n<0:
        lib.snd_strerror.restype=c.c_char_p
        raise RuntimeError(lib.snd_strerror(n))
    return n
def device(kind,ch):
    h=c.c_void_p()
    check(lib.snd_pcm_open(c.byref(h),b'hw:L16K6Ch,0',kind,0))
    check(lib.snd_pcm_set_params(h,2,3,ch,16000,0,120000))
    return h
if sys.argv[1:] not in (['--check'],['--confirm-play-record']):sys.exit('explicit mode required')
rec=device(1,6)
play=device(0,2)
if sys.argv[1]=='--check':
    print('Flex ALSA duplex open OK')
    sys.exit()
with wave.open('play.wav') as f:
    if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes())!=(1,2,16000,512000):
        sys.exit('expected mono 16-bit 16kHz 32s play.wav')
    data=f.readframes(512000)
import array
a=array.array('h',data)
if len(a)!=512000 or max(map(abs,a))>2622:
    sys.exit('truncated or excessive playback level')
if pathlib.Path('six.wav').exists():
    sys.exit('use a fresh directory')
stereo=array.array('h',[0])*1088000
stereo[32000:-32000:2]=stereo[32001:-32000:2]=a
buf=c.create_string_buffer(stereo.tobytes())
out=c.create_string_buffer(544000*12)
done=[]
def writer():
    n=0
    while n<544000:
        k=check(lib.snd_pcm_writei(play,c.byref(buf,n*4),min(320,544000-n)))
        n+=k
    check(lib.snd_pcm_drain(play))
    done.append(True)
with open('six.partial.wav','xb') as target, wave.open(target,'wb') as f:
    f.setparams((6,2,16000,0,'NONE',''))
    check(lib.snd_pcm_start(rec))
    w=threading.Thread(target=writer)
    w.start()
    n=0
    try:
        while n<544000:
            n+=check(lib.snd_pcm_readi(rec,c.byref(out,n*12),min(320,544000-n)))
    finally:
        f.writeframes(out.raw[:n*12])
        w.join(2)
    if not done: raise RuntimeError('playback incomplete')
import os
os.link('six.partial.wav','six.wav')
os.unlink('six.partial.wav')
print('OK 544000 frames')
