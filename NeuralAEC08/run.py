"""Process 16 kHz stereo PCM, reference left and microphone right."""
from recover import Recovery,Path,np
from calibrated import Calibrated
from identify import fit
import argparse,soundfile as sf
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path);p.add_argument('output',type=Path)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--nkf',type=Path,help='Official 06 ONNX')
    mode.add_argument('--calibration',type=Path,help='Separate 8 s far-only stereo recording')
    p.add_argument('--model',choices=['mix','old','control'])
    args=p.parse_args()
    here=Path(__file__).parent
    model=args.model or ('old' if args.nkf else 'mix')
    path=here.parent/'NeuralAEC07/res.onnx' if model=='old' else here/(model+'.onnx')
    if args.nkf:st=Recovery(args.nkf,path,scale=.2)
    else:
        a,rate=sf.read(args.calibration,frames=128000,always_2d=True)
        if rate!=16000 or a.shape!=(128000,2) or not np.isfinite(a).all() or np.std(a[:,0])<.001:
            p.error('Need 8 seconds of active 16 kHz stereo calibration')
        st=Calibrated(fit(a[:,0],a[:,1],4096,1),path,True)
    with sf.SoundFile(args.input) as src:
        if src.samplerate!=16000 or src.channels!=2 or not src.frames:p.error('Expected 16 kHz stereo')
        left=src.frames
        with sf.SoundFile(args.output,'x',samplerate=16000,channels=1,format='WAV',subtype='FLOAT') as dst:
            for _ in range(max(3,(src.frames+255)//256)):
                y=st.push(src.read(256,dtype='float32',fill_value=0).T)[:left]
                dst.write(y);left-=len(y)
            dst.write(st.flush()[:left])
            assert dst.tell()==src.frames
    print('frames',src.frames,'model',model,'resets',len(st.trips) if args.nkf else 'fixed')
if __name__=='__main__':main()
