"""16 kHz stereo WAV to float WAV, no advance path calibration."""
from tracker import Fast,N
import argparse,numpy as np,soundfile as sf
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input');p.add_argument('output')
    p.add_argument('--mode',choices=['buffered','full','no_gain'],default='buffered')
    p.add_argument('--transfer',action='store_true',help='Experimentally shift the long filter on confirmed delay jumps')
    args=p.parse_args()
    st=Fast(transfer=args.transfer,buffered=args.mode=='buffered',attenuate=args.mode!='no_gain')
    with sf.SoundFile(args.input) as src:
        if src.samplerate!=16000 or src.channels!=2 or not src.frames:p.error('Expected 16 kHz stereo: reference, mic')
        left=src.frames
        with sf.SoundFile(args.output,'x',samplerate=16000,channels=1,format='WAV',subtype='FLOAT') as dst:
            for _ in range(max(3,(src.frames+N-1)//N)):
                y=st.push(src.read(N,dtype='float64',fill_value=0).T)[:left]
                dst.write(y);left-=len(y)
            dst.write(st.flush()[:left]);assert dst.tell()==src.frames
    print('change flags',sum(r[5] for r in st.trace))
if __name__=='__main__':main()
