// AEC lab | C++14 | mono float64, 16 kHz. State persists across blocks.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <complex>
#include <iostream>
#include <fstream>
#include <random>
#include <stdexcept>
#include <vector>
#include <string>
using namespace std;
using C=complex<double>;
using V=vector<double>;
using Spec=vector<C>;
constexpr int FS=16000, L=512;
double db(double x){return 10*log10(max(x,1e-16));}
double energy(const V& a){double p=0;for(double x:a)p+=x*x;return p;}

// Radix-2, forward unscaled, inverse scaled by 1/N.
void fft(Spec& a,bool inv=false){
    int n=a.size();
    for(int i=1,j=0;i<n;i++){
        int bit=n/2;
        for(;j&bit;bit>>=1)j^=bit;
        j^=bit;
        if(i<j)swap(a[i],a[j]);
    }
    for(int len=2;len<=n;len*=2){
        C root=polar(1.,(inv?2:-2)*acos(-1.)/len);
        for(int i=0;i<n;i+=len){
            C w=1;
            for(int j=0;j<len/2;j++){
                C u=a[i+j],v=w*a[i+j+len/2];
                a[i+j]=u+v;a[i+j+len/2]=u-v;w*=root;
            }
        }
    }
    if(inv)for(C& z:a)z/=double(n);
}

struct NLMS{
    V h=V(L),x=V(2*L);
    int pos=0;
    double power=0;
    void process(const V& ref,const V& mic,V& e,bool freeze,double rate=1){
        for(size_t i=0;i<ref.size();i++){
            pos=(pos+L-1)%L;
            power+=ref[i]*ref[i]-x[pos]*x[pos];
            x[pos]=x[pos+L]=ref[i];
            double y=0;
            for(int j=0;j<L;j++)y+=h[j]*x[pos+j];
            e[i]=mic[i]-y;
            if(!freeze && power>1e-7){
                double g=rate*.45*e[i]/(power+1e-6);
                for(int j=0;j<L;j++)h[j]+=g*x[pos+j];
            }
        }
    }
};

// K=1: constrained FDAF. K>1: uniformly partitioned constrained MDF.
struct FrequencyFilter{
    int b,n,k,head=0;
    vector<Spec> X,H;
    Spec y,E,G;
    V prev,P;
    FrequencyFilter(int block):b(block),n(2*b),k(L/b),
        X(k,Spec(n)),H(k,Spec(n)),y(n),E(n),G(n),prev(b),P(n){}
    void process(const V& ref,const V& mic,V& e,bool freeze,double rate=1){
        head=(head+k-1)%k;
        for(int i=0;i<b;i++){
            X[head][i]=prev[i];X[head][i+b]=prev[i]=ref[i];
        }
        fft(X[head]);
        for(int f=0;f<n;f++){
            y[f]=0;double power=0;
            for(int j=0;j<k;j++){
                C a=X[(head+j)%k][f];
                y[f]+=H[j][f]*a;power+=norm(a);
            }
            P[f]=.8*P[f]+.2*power;
        }
        fft(y,true);
        for(int i=0;i<b;i++){
            e[i]=mic[i]-y[i+b].real();
            E[i]=0;E[i+b]=e[i];
        }
        if(freeze)return;
        fft(E);
        for(int j=0;j<k;j++){
            auto& a=X[(head+j)%k];
            for(int f=0;f<n;f++)G[f]=rate*.32*conj(a[f])*E[f]/(P[f]+.02);
            fft(G,true);
            fill(G.begin()+b,G.end(),C(0));
            fft(G);
            for(int f=0;f<n;f++)H[j][f]+=G[f];
        }
    }
};

struct Detector{
    int hold=0;
    // Calibrated for this fixture. Strong echo paths can cause false alarms.
    bool detect(double far,double mic){
        if(far>1e-7 && mic>.56*far)hold=5;
        bool active=hold>0;
        if(active)--hold;
        return active;
    }
};
struct Suppressor{
    double gain=1;
    // Broadband residual estimate, deliberately conservative during speech.
    void apply(const V& mic,const V& e,V& out,bool protect,bool fast){
        double echo=0;
        for(size_t i=0;i<e.size();i++)echo+=pow(mic[i]-e[i],2);
        double target=protect?1.:sqrt(max(.04,1.-.012*echo/(energy(e)+1e-12)));
        if(fast && protect)gain=1;
        double next=gain+(target-gain)*(target<gain?.7:.45);
        for(size_t i=0;i<e.size();i++)out[i]=e[i]*(gain+(next-gain)*(i+1)/e.size());
        gain=next;
    }
};
struct Scene{
    V x,s,d;
    Scene(int seed):x(12*FS),s(x.size()),d(x.size()){
        mt19937 r(seed);normal_distribution<double> noise;
        double a=0,b=0;
        for(int i=0;i<int(x.size());i++){
            a=.72*a+.055*noise(r);b=.85*b+.034*noise(r);
            if(i<3*FS||i>=5*FS)x[i]=a;
            if(i>=3*FS&&i<8*FS)s[i]=b;
            auto lag=[&](int l){return i>=l?x[i-l]:0.;};
            double echo=i<8*FS?.55*lag(48)-.22*lag(163)+.13*lag(381):
                .48*lag(91)+.26*lag(241)-.15*lag(437);
            d[i]=echo+s[i]+.002*noise(r);
        }
    }
};

template<class Filter>
void run(const Scene& a,int seed,string name,Filter filter,int B,int mode,int res){
    V x(B),d(B),e(B),out(B),times;
    times.reserve(a.x.size()/B);
    Detector det;Suppressor post;
    double in[5]={},err[5]={},raw[5]={};
    bool quiet=true;
    int cooldown=0;
    int hit=0,dt=0,fp=0,solo=0;
    for(int i=0;i<int(a.x.size());i+=B){
        copy_n(a.x.begin()+i,B,x.begin());copy_n(a.d.begin()+i,B,d.begin());
        auto t=chrono::steady_clock::now();
        double p=energy(x)/B;
        bool talk=mode==2?(i>=5*FS&&i<8*FS):((mode==1||mode==3||mode==4)&&det.detect(p,energy(d)/B));
        // After a weak decision, ramp adaptation back in over 10 blocks.
        if(mode==3 && talk)cooldown=10;
        if(mode==4 && quiet && p>=1e-7)cooldown=10;
        quiet=p<1e-7;
        double rate=cooldown?pow((10-cooldown)/10.,2):1.;
        filter.process(x,d,e,talk||p<1e-7,rate);
        if((!talk||mode==4) && cooldown)--cooldown;
        if(res)post.apply(d,e,out,talk||p<1e-7,res==2);else out=e;
        if(mode==1 && !res && name=="MDF" && i>=5*FS && i<8*FS && !talk)
            cerr<<"miss seed="<<seed<<" sample="<<i<<" ms="<<1000*i/FS<<'\n';
        times.push_back(chrono::duration<double,micro>(chrono::steady_clock::now()-t).count());
        for(int j=0;j<B;j++){
            int q=i+j;
            if(!isfinite(out[j]))throw runtime_error("non-finite output");
            int m=q>=10*FS?4:q>=8*FS?(q<8*FS+3200?3:-1):q>=5*FS?2:q>=3*FS?1:q>=FS?0:-1;
            if(m<0)continue;
            bool speech=m==1||m==2;
            double target=speech?a.s[q]:0;
            in[m]+=pow(speech?target:a.d[q],2);
            err[m]+=pow(out[j]-target,2);
            raw[m]+=pow(e[j]-target,2);
            if(m==2){hit+=talk;dt++;}
            if(m==0||m==4){fp+=talk;solo++;}
        }
    }
    sort(times.begin(),times.end());
    cout<<seed<<','<<name<<','<<B<<','<<mode<<','<<res;
    for(int i=0;i<5;i++)cout<<','<<db(in[i]/err[i]);
    cout<<','<<db(in[0]/raw[0])<<','<<double(hit)/dt<<','<<double(fp)/solo
        <<','<<times[times.size()*95/100]<<'\n';
}

void check(){
    for(int B:{128,512}){
        FrequencyFilter f(B);V x(B),m(B),e(B);
        // Inject a known filter across a partition and block boundary.
        for(int j=0;j<f.k;j++){
            for(int i=0;i<B;i++)f.H[j][i]=double(j*B+i+1)/L;
            fft(f.H[j]);
        }
        for(int q=0;q<8;q++){
            fill(x.begin(),x.end(),0);if(!q)x[B-1]=1;
            f.process(x,m,e,true);
            for(int i=0;i<B;i++){
                int h=q*B+i-B+1;
                double expected=h>=0&&h<L?(h+1.)/L:0;
                if(abs(e[i]+expected)>1e-9)throw runtime_error("overlap-save mismatch");
            }
        }
    }
}

// Private file replay. The Python wrapper validates PCM and passes native doubles.
template<class Filter>
void replay(Filter filter,int B,int mode,const string& dir,const string& tag){
    ifstream input(dir+"/pair.bin",ios::binary);
    ofstream output(dir+"/"+tag+".bin",ios::binary);
    if(!input||!output)throw runtime_error("check replay paths");
    V pair(2*B),x(B),d(B),e(B),out(B);
    Detector det;Suppressor post;bool quiet=true;int cooldown=0;
    while(input.read(reinterpret_cast<char*>(pair.data()),2*B*sizeof(double))){
        for(int i=0;i<B;i++){x[i]=pair[2*i];d[i]=pair[2*i+1];}
        double p=energy(x)/B;
        bool talk=mode&&det.detect(p,energy(d)/B);
        if(mode&&quiet&&p>=1e-7)cooldown=10;
        quiet=p<1e-7;
        filter.process(x,d,e,talk||quiet,cooldown?pow((10-cooldown)/10.,2):1.);
        if(cooldown)--cooldown;
        if(mode==2)post.apply(d,e,out,talk||quiet,true);else out=e;
        output.write(reinterpret_cast<char*>(out.data()),B*sizeof(double));
        if(!output)throw runtime_error("write error");
    }
}
int main(int argc,char** argv){
    check();
    if(argc==3 && string(argv[1])=="replay"){
        string dir=argv[2];
        replay(NLMS(),128,0,dir,"nlms");
        replay(FrequencyFilter(512),512,0,dir,"fdaf");
        replay(FrequencyFilter(128),128,0,dir,"mdf");
        replay(FrequencyFilter(128),128,1,dir,"mdf_guard");
        replay(FrequencyFilter(128),128,2,dir,"mdf_guard_res");
        return 0;
    }
    cout<<"seed,algorithm,block,detector,res,far_out_db,near_snr_db,double_snr_db,change_db,late_db,linear_erle_db,recall,false_alarm,p95_us\n";
    int first=argc>1?stoi(argv[1]):41;
    for(int seed=first;seed<first+5;seed++){
        Scene a(seed);
        run(a,seed,"NLMS",NLMS(),128,0,false);
        run(a,seed,"FDAF",FrequencyFilter(512),512,0,false);
        for(int mode:{0,1,2,3,4})for(int res:{0,1,2})
            run(a,seed,"MDF",FrequencyFilter(128),128,mode,res);
        run(a,seed,"MDF256",FrequencyFilter(256),256,0,0);
        for(size_t i=0;i<a.s.size();i++){
            a.d[i]-=.75*a.s[i];a.s[i]*=.25;
        }
        for(int mode:{0,1,2,3,4})
            run(a,seed,"weak",FrequencyFilter(128),128,mode,0);
    }
}

