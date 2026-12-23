"""Stream aligned 16 kHz stereo WAV (reference, microphone) into mono float WAV."""
from cascade import Cascade
from pathlib import Path
import argparse,numpy as np,soundfile as sf
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('nkf',type=Path)
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--res',type=Path,default=Path(__file__).with_name('res.onnx'))
    parser.add_argument('--scratch',action='store_true')
    args=parser.parse_args()
    if args.output.exists():parser.error('Output exists')
    st=Cascade(args.nkf,args.res,.12 if args.scratch else 1.)
    with sf.SoundFile(args.input) as src:
        if src.channels!=2 or src.samplerate!=16000 or not src.frames:
            parser.error('Expected nonempty 16 kHz stereo WAV')
        left=src.frames
        with sf.SoundFile(args.output,'x',samplerate=16000,channels=1,format='WAV',subtype='FLOAT') as dst:
            for j in range(max(3,(src.frames+255)//256)):
                block=src.read(256,dtype='float32',fill_value=0).T
                y=st.push(block)[:left];dst.write(y);left-=len(y)
            dst.write(st.flush()[:left])
            assert dst.tell()==src.frames
    print('Resets',len(st.trips),'pre-limiter peak',st.peak,'pre-limiter over',st.over)
if __name__=='__main__':main()
