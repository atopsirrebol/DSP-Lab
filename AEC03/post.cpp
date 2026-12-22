// Streaming residual suppressor. Paired S16-normalized doubles [mic, linear error].
#define main aec01_main
#include "../AEC/aec.cpp"
#undef main
constexpr int B=128,N=2*B;
struct Post {
    V oldE=V(B),oldH=V(B),tail=V(B),g=V(N,1),win=V(N);
    Spec E=Spec(N),H=Spec(N);
    V err=V(N),echo=V(N);
    double lastVoice=0;
    int good=0,ttl=0;
    double slowE=0,slowH=0;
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
        slowE=.98*slowE+.02*min(pe,ph*.15);
        slowH=.98*slowH+.02*ph;
        double leakage=max(.0015,min(.06, floorRatio));
        if(mode==7)leakage=max(leakage,min(.05,.85*slowE/(slowH+1e-9)));
        double activity=ie/(max(ih,.06*history)+1e-10);
        double onset=min(1.,max(0.,(activity-3*leakage)/(5*leakage)));
        
        // Learn a speech energy anchor when little predicted echo is present.
        if(ih<.015 && ie>.12)lastVoice=lastVoice==0?ie:.8*lastVoice+.2*ie;
        if(ie<.18*lastVoice)lastVoice=0;
        if(r<.004 && ph>1.)good++;else good=0;
        if(ttl>0)--ttl;
        if(good>=48)ttl=900;
        if(mode>=8){
            double adaptive=onset;
            double voice=lastVoice>0?min(1.,ie/(.55*lastVoice)):0.;
            onset=max(voice,min(1.,max(0.,(activity-.085)/.19)));
            // Strongly converged echo path: also react to a relative rise.
            if((mode==9 && floorRatio<.001)||(mode==10 && ttl>0))onset=max(onset,adaptive);
        }
        for(int k=0;k<N;k++){
            double re=0,rh=0;
            for(int j=-2;j<=2;j++){
                re+=err[(k+j+N)%N];rh+=echo[(k+j+N)%N];
            }
            double local=re/(rh+1e-9);
            double q=mode==1?r:local;
            // Blend echo-dominant and speech-protection regimes.
            double protect=min(1.,max(0.,(r-.06)/.30));
            double target=min(1.,max(.025,pow(q/.27,1.25)));
            if(mode==3)target+=protect*(1-target);
            if(mode>=4){
                double fast=ie/(ih+1e-10);
                double global=min(1.,max(.025,pow(r/.32,1.5)));
                target=global*(.6+.4*target);
                if(mode==5){
                    double open=min(1.,max(0.,(fast-.055)/.18));
                    target+=open*(1-target);
                }
            }
            if(mode>=6)target+=onset*(1-target);
            if(mode==0||ph<1e-7)target=1;
            g[k]+=(target>g[k]?.92:.45)*(target-g[k]);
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
    for(int m=0;m<11;m++){
        ifstream in(dir+"/pair.bin",ios::binary),lin(dir+"/mdf3.bin",ios::binary);
        ofstream file(dir+"/p"+to_string(m)+".bin",ios::binary);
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
