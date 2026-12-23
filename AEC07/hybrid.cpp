// Mono 16 kHz. With no weights, export supervised examples. Otherwise infer.
#define main aec01_demo
#include "../AEC/aec.cpp"
#undef main
#include <array>
#include <iomanip>
constexpr int B=128,N=256,K=16,I=6*K+5;
using Row=array<double,I>;
struct Layer {
    int in,out;
    V w,b;
    Layer(int a,int z):in(a),out(z),w(a*z),b(z){}
    void read(istream& f){
        for(auto& v:w)f>>v;
        for(auto& v:b)f>>v;
        if(!f)throw runtime_error("weights");
    }
    V apply(const V& x,bool last=false)const{
        V y=b;
        for(int j=0;j<out;j++){
            for(int i=0;i<in;i++)y[j]+=x[i]*w[j*in+i];
            y[j]=last?1./(1+exp(-y[j])):max(0.,y[j]);
        }
        return y;
    }
};
#ifdef TEMPORAL_AEC
#include "../NeuralAEC03/stream.hpp"
#else
struct Net {
    Layer a{I,48},b{48,32},c{32,K+2};
    void load(string path){ifstream f(path);a.read(f);b.read(f);c.read(f);}
    V infer(const Row& r)const{return c.apply(b.apply(a.apply(V(r.begin(),r.end()))),true);}
};
#endif
struct Spectrum {
    V old=V(B);Spec v=Spec(N);
    void push(const V& x,const V& win){
        for(int i=0;i<B;i++){
            v[i]=old[i]*win[i];v[i+B]=x[i]*win[i+B];old[i]=x[i];
        }
        fft(v);
    }
};
struct Corr {
    double xx=0,ee=0,dd=0;
    C xe=0,xd=0;
    void update(C x,C e,C d){
        xx=.88*xx+.12*norm(x);ee=.88*ee+.12*norm(e);dd=.88*dd+.12*norm(d);
        xe=.88*xe+.12*conj(x)*e;xd=.88*xd+.12*conj(x)*d;
    }
    double ce()const{return norm(xe)/(xx*ee+1e-12);}
    double cd()const{return norm(xd)/(xx*dd+1e-12);}
};
double logp(double p){return log10(1e-9+p);}
struct Front {
    FrequencyFilter active{B},learner{B};
    V u=V(B);
    int count=0,good=0;
    double a=0,b=0,c=0;
    void step(const V& x,const V& d,V& e){
        bool freeze=energy(x)<B*1e-4||energy(d)>4*energy(x);
        active.process(x,d,e,true);learner.process(x,d,u,freeze);
        good+=!freeze;a+=energy(e);b+=energy(u);c+=energy(d);
        if(++count%16==0){
            if(good>=6&&b<.94*a&&b<.95*c)active.H=learner.H;
            else if(b>1.5*a)learner.H=active.H;
            a=b=c=0;good=0;
        }
    }
};
struct Gate {
    int hits=0,hold=0;
    bool step(double p){
        hits=p>.6?min(3,hits+1):max(0,hits-1);
        if(hits==3)hold=12;
        else if(hold)hold--;
        return hold>0;
    }
};
#ifdef TEMPORAL_AEC
int temporal_pipeline(int argc,char**argv){
#else
int main(int argc,char**argv){
#endif
    if(argc<2||argc>3)return 1;
    string dir=argv[1];bool train=argc==2;
    Net net;if(!train)net.load(argv[2]);
    ifstream in(dir+"/pair.bin",ios::binary),clean;
    ofstream examples,trace,raw,linear,guarded;
    if(train){
        clean.open(dir+"/target.bin",ios::binary);
        examples.open(dir+"/examples.bin",ios::binary);
    }else{
        trace.open(dir+"/state.csv");trace<<"time,ratio,msc,pnear,pchange,near,change,unsafe,gain\n"<<setprecision(10);
        raw.open(dir+"/net.bin",ios::binary);guarded.open(dir+"/hybrid.bin",ios::binary);
        linear.open(dir+"/mdf3.bin",ios::binary);
    }
    Front front;Gate nearGate,pathGate;
    V buf(N),x(B),d(B),e(B),s(B),win(N),tail(B),safeTail(B);
    for(int i=0;i<N;i++)win[i]=sin(acos(-1.)*(i+.5)/N);
    Spectrum X,D,E,S;
    Corr corr[B+1];int frames=0;
    while(in.read((char*)buf.data(),sizeof(double)*N)){
        ++frames;
        for(int j=0;j<B;j++){x[j]=buf[2*j];d[j]=buf[2*j+1];}
        front.step(x,d,e);
        X.push(x,win);D.push(d,win);E.push(e,win);
        if(train){
            if(!clean.read((char*)s.data(),B*sizeof(double)))return 2;
            S.push(s,win);
        }
        Row feat{};array<double,K> target{};
        double msc=0;
        for(int k=0;k<=B;k++)corr[k].update(X.v[k],E.v[k],D.v[k]);
        for(int j=0;j<K;j++){
            double px=0,pd=0,pe=0,ce=0,cd=0,num=0;
            int hi=j==K-1?B+1:(j+1)*8;
            for(int k=8*j;k<hi;k++){
                px+=norm(X.v[k]);pd+=norm(D.v[k]);pe+=norm(E.v[k]);
                ce+=corr[k].ce();cd+=corr[k].cd();
                if(train)num+=real(conj(E.v[k])*S.v[k]);
            }
            double count=hi-j*8;
            feat[6*j]=logp(px);feat[6*j+1]=logp(pd);feat[6*j+2]=logp(pe);
            feat[6*j+3]=logp(pe)-logp(pd);
            feat[6*j+4]=ce/count;feat[6*j+5]=cd/count;msc+=ce/count/K;
            target[j]=max(0.,min(1.,num/(pe+1e-10)));
        }
        double px=energy(x),pd=energy(d),pe=energy(e);
        feat[96]=logp(px);feat[97]=logp(pd);feat[98]=logp(pe);
        feat[99]=logp(pe)-logp(pd);feat[100]=logp(energy(front.u))-logp(pe);
        if(train){
            examples.write((char*)feat.data(),I*sizeof(double));
            examples.write((char*)target.data(),K*sizeof(double));
            continue;
        }
        V y=net.infer(feat);
        bool near=nearGate.step(y[K]),change=pathGate.step(y[K+1]);
        bool unsafe=pe>1.5*pd && pd>1e-5;
        double gain=0;
        Spec safe(N);
        for(int k=0;k<N;k++){
            double g=y[min(K-1,min(k,N-k)/8)];gain+=g/N;
            double floor=near?(change?.60:.85):0.;
            safe[k]=(unsafe?D.v[k]:E.v[k])*max(g,floor);
            E.v[k]*=g;
        }
        trace<<frames*.008<<','<<pe/(pd+1e-12)<<','<<msc<<','<<y[K]<<','<<y[K+1]<<','<<near<<','<<change<<','<<unsafe<<','<<gain<<'\n';
        fft(E.v,true);fft(safe,true);
        for(int j=0;j<B;j++){
            double z=tail[j]+win[j]*E.v[j].real(),q=safeTail[j]+win[j]*safe[j].real();
            tail[j]=win[B+j]*E.v[B+j].real();safeTail[j]=win[B+j]*safe[B+j].real();
            raw.write((char*)&z,sizeof z);guarded.write((char*)&q,sizeof q);
        }
        linear.write((char*)e.data(),B*sizeof(double));
    }
    return frames&&in.eof()&&(train?bool(examples):bool(raw&&guarded&&linear&&trace))?0:3;
}
