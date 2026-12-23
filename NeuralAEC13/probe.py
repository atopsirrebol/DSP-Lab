"""Read-only PortAudio discovery. No recording or playback."""
import platform
import sounddevice as sd
from pathlib import Path
import onnxruntime as ort
print(platform.system(),platform.machine(),ort.get_available_providers())
if Path('/proc/device-tree/model').exists():
    print(Path('/proc/device-tree/model').read_bytes().rstrip(b'\0').decode(errors='replace'))
matches=[]
for i,d in enumerate(sd.query_devices()):
    if not any(k in d['name'].lower() for k in ['xvf','respeaker','xmos']):continue
    print(i,d['name'],sd.query_hostapis(d['hostapi'])['name'])
    for kind,n in [('input',6),('output',2)]:
        if d['max_'+kind+'_channels']<n:continue
        try:
            getattr(sd,'check_'+kind+'_settings')(device=i,channels=n,dtype='float32',samplerate=16000)
            matches.append(kind);print(' ',kind,n,'16k OK')
        except sd.PortAudioError as e:print(e)
if set(matches)!={'input','output'}:raise SystemExit('Need verified six-in/two-out Flex. No default fallback.')