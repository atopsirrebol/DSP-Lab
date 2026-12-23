from core import *
t.manual_seed(606)
base=NKF()
def sample(i):
    p=root/'full'/str(i)
    x,d=pair(p)[:,:96000]
    a=t.tensor(np.load(p/'truth.npz')['e'],dtype=t.float32)
    return base.stft(t.stack([x,d,a]))
data=t.stack([sample(i) for i in range(10000,10160)])
print(data.shape,flush=True)
for name,count,lr in [('fine',100,2e-5),('scratch',400,.002)]:
    m=get('official') if name=='fine' else NKF()
    if name=='scratch':
        with t.no_grad():
            for v in m.kg_net.fc_out[-1].parameters():v.mul_(.003)
    opt=t.optim.Adam(m.parameters(),lr=lr)
    with open(name+'.csv','w',newline='') as f:
        log=csv.writer(f);log.writerow(['step','loss','grad_norm'])
        for j in range(count):
            b=t.randint(160,(128,));k=t.randint(513,(128,));start=t.randint(313,(128,1))
            x,d,a=data[b[:,None],:,k[:,None],start+t.arange(63)].unbind(-1)
            # Uniform level reduction limits unstable untrained recursions.
            scale=.12 if name=='scratch' else 1.
            y=step_loop(m.kg_net,x*scale,d*scale,noise=.03 if t.rand(())<.5 else 0.)
            loss=(y/scale-a).abs().square().mean()
            opt.zero_grad();loss.backward()
            norm=t.nn.utils.clip_grad_norm_(m.parameters(),1,error_if_nonfinite=True)
            opt.step();log.writerow([j+1,loss.item(),norm.item()])
            if (j+1)%25==0:
                print(name,j+1,loss.item(),flush=True);f.flush()
                t.save(m.state_dict(),name+'.pt')
