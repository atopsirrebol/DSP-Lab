"""Read-only PortAudio check. No recording or firmware writes."""
import sounddevice as sd,sys
sys.stdout.reconfigure(errors='replace')
devices=sd.query_devices()
found=[]
for i,d in enumerate(devices):
    if not any(k in d['name'].lower() for k in ('xvf','xmos','respeaker')):continue
    print(i,d['name'],sd.query_hostapis(d['hostapi'])['name'],d['max_input_channels'],d['max_output_channels'])
    found.append(i)
if not found:print('No named XVF3800 endpoint. Inspect record.py devices for generic USB names.')
for i in found:
    for j in found:
        if devices[i]['hostapi']!=devices[j]['hostapi']:continue
        if devices[i]['max_input_channels']<6 or devices[j]['max_output_channels']<2:continue
        try:
            sd.check_input_settings(device=i,channels=6,dtype='float32',samplerate=16000)
            sd.check_output_settings(device=j,channels=2,dtype='float32',samplerate=16000)
        except sd.PortAudioError as e:print(i,j,e)
        else:print('Candidate input/output IDs',i,j,'verify same physical board and channel mapping')