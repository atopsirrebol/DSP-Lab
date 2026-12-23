// Streaming residual suppressor. Paired S16-normalized doubles [mic, linear error].
#define main aec01_main
#include "../AEC/aec.cpp"
#undef main
constexpr int B=128,N=2*B;
struct Post {
    V oldE=V(B),oldH=V(B),tail=V(B),g=V(N,1),win=V(N);
    Spec E=Spec(N),H=Spec(N);
    V err=V(N),echo=V(N);
    V erle=V(N,60),late=V(N),residual=V(N),band=V(N),delay[5]={V(N),V(N),V(N),V(N),V(N)};
    int pos=0;
    double lastVoice=0,base=0;
    int stable=0,hold=0;
    int quiet=0,good=0,ttl=0;
    double floorRatio=.1,history=0;
    Post(){for(int i=0;i<N;i++)win[i]=sin(acos(-1.)*(i+.5)/N);}
    void process(const V& d,const V& e,V& out,int mode){
        for(int i=0;i<B;i++){
            E[i]=oldE[i]*win[i]; H[i]=oldH[i]*win[i];
            oldE[i]=e[i];oldH[i]=d[i]-e[i];
            E[i+B]=oldE[i]*win[i+B];H[i+B]=oldH[i]*win[i+B];
        }
        fft(E);fft(H);
        double pe=0,ph=0,ie=0,ih=0;
        for(int k=0;k<N;k++){
            err[k]=.72*err[k]+.28*norm(E[k]);
            echo[k]=.72*echo[k]+.28*norm(H[k]);
            pe+=err[k];ph+=echo[k];ie+=norm(E[k]);ih+=norm(H[k]);
        }
        double r=pe/(ph+1e-10);
        history=max(ph,.94*history);
        if(ph>.1)floorRatio=min(r, floorRatio*1.005);
        double leakage=max(.0015,min(.06, floorRatio));
        double activity=ie/(max(ih,.06*history)+1e-10);
        double onset=min(1.,max(0.,(activity-3*leakage)/(5*leakage)));
        
        // Learn a speech energy anchor when little predicted echo is present.
        quiet=ih<.015 ? quiet+1 : 0;
        if(quiet>=(mode==5?1:8) && ie>.12)lastVoice=lastVoice==0?ie:.8*lastVoice+.2*ie;
        if(ie<.18*lastVoice)lastVoice=0;
        if(r<.004 && ph>1.)good++;else good=0;
        if(ttl>0)--ttl;
        if(good>=48)ttl=900;
        {
            double adaptive=onset;
            double voice=lastVoice>0?min(1.,ie/(.55*lastVoice)):0.;
            onset=max(voice,min(1.,max(0.,(activity-.085)/.19)));
            // Strongly converged echo path: also react to a relative rise.
            if(ttl>0)onset=max(onset,adaptive);
        }
        // Track residual power with a delayed, exponentially decaying tail.
        double total=0;
        for(int k=0;k<N;k++){
            double h=0,a=0;
            for(int j=-2;j<=2;j++){
                int u=(k+j+N)%N;
                h+=echo[u];a+=err[u];
            }
            if(r<.10 && h>.01){
                double obs=max(4.,min(300.,h/(a+1e-10)));
                erle[k]+=(obs<erle[k]?.10:.025)*(obs-erle[k]);
            }
            late[k]=.90*late[k]+.10*delay[pos][k];
            delay[pos][k]=h;
            residual[k]=(h+(mode==2?0.:1.2)*late[k])/(mode==1?60.:erle[k]);
            band[k]=a;
            total+=residual[k];
        }
        pos=(pos+1)%5;
        // Stable playback: sustained error growth may reveal a quiet talker.
        if(ph>30 && ph<500){
            base=stable==0 ? r : .98*base+.02*r;
            stable++;
        } else stable=0;
        if(hold>0)--hold;
        if(stable>160 && r>2.3*base && r>.022) hold=24;
        if(hold>0 && ph>30 && ph<500 && r>.022)hold=24;
        double ratio=5*pe/(total+1e-9);
        double open=min(1.,max(0.,(ratio-4.)/8.));
        if(ttl>0 || lastVoice>0)open=max(open,onset);
        if(mode==6 && hold>0)open=1;
        if(ph<1e-7 && total<1e-6)open=1;
        for(int k=0;k<N;k++){
            double local=band[k]/(residual[k]+1e-9);
            double score=mode==3?ratio:.8*ratio+.2*min(local,3*ratio);
            double target=max(.018,min(1.,pow(score/8.,2.)));
            if(mode!=4)target+=open*(1-target);
            g[k]+=(target>g[k]?.95:.65)*(target-g[k]);
            E[k]*=g[k];
        }
        fft(E,true);
        for(int i=0;i<B;i++){
            out[i]=tail[i]+E[i].real()*win[i];
            tail[i]=E[B+i].real()*win[B+i];
        }
    }
};
int main(int argc,char** argv){
    if(argc!=2)return 1;
    string dir=argv[1];
    for(int m=0;m<7;m++){
        ifstream in(dir+"/pair.bin",ios::binary),lin(dir+"/mdf3.bin",ios::binary);
        ofstream file(dir+"/q"+to_string(m)+".bin",ios::binary);
        Post proc;V buf(N),d(B),e(B),z(B);
        while(in.read((char*)buf.data(),sizeof(double)*N)){
            if(!lin.read((char*)e.data(),sizeof(double)*B))return 2;
            for(int i=0;i<B;i++)d[i]=buf[2*i+1];
            proc.process(d,e,z,m);
            file.write((char*)z.data(),B*sizeof(double));
        }
        if(!in.eof()||!file)return 3;
    }
    return 0;
}
