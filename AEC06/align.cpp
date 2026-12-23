// C++14, causal mono 16 kHz. Update the alignment only after processing the block.
#define main first_article
#include "../AEC/aec.cpp"
#undef main
#include <deque>
#include <iomanip>
constexpr int B=128,W=2048,R=5120,F=8192,Hop=1024,Guard=64;
struct Peak {double lag,confidence;};
struct Tracker {
    Spec X=Spec(F),D=Spec(F);
    V ringX=V(F),ringD=V(F);
    int end=0;
    void push(double x,double d){
        ringX[end]=x;ringD[end]=d;end=(end+1)%F;
    }
    Peak find(){
        double px=0,pd=0;
        for(int i=0;i<F;i++){
            int j=(end+i)%F;
            X[i]=ringX[j];D[i]=i>=F-W?ringD[j]:0.;
            px+=norm(X[i]);pd+=norm(D[i]);
        }
        if(px/F<1e-6||pd/W<1e-7)return {-1,0};
        fft(X);fft(D);
        for(int i=0;i<F;i++){
            C z=D[i]*conj(X[i]);
            D[i]=z/(abs(z)+.001*sqrt(px*pd));
        }
        fft(D,true);
        int k=0;
        for(int i=1;i<=R;i++)if(abs(D[i].real())>abs(D[k].real()))k=i;
        double a=D[(k+F-1)%F].real(),b=D[k].real(),c=D[k+1].real();
        double off=(b==0?0:.5*(a-c)/(a-2*b+c));
        if(!isfinite(off))off=0;
        return {k+max(-.5,min(.5,off)),abs(b)};
    }
};
struct Servo {
    deque<pair<double,double>> obs;
    double locked=-999,anchor=0,lag=0,slope=0,pending=-1;
    bool ready=false;
    double at(double n)const{return lag+slope*min(n-anchor,16000.);}
    bool update(int n,Peak p,int mode){
        if(mode>=6 && (p.lag<2||p.lag>R-2))return false;
        if(mode==0||p.confidence<.075||(ready&&mode==1))return false;
        double val=p.lag;
        bool jump=!ready||abs(val-at(n))>12;
        if(jump){
            if(pending<0||abs(pending-val)>4){pending=val;return false;}
            locked=-999;obs.clear();ready=true;slope=0;
        }
        pending=-1;
        if(mode<=2 && !jump)return false;
        anchor=n;
        lag=round(val);
        if(mode<4)return jump;
        obs.push_back({n-W/2,val});
        while(obs.size()>(mode==7?56:24)||n-obs.front().first>(mode==7?5:2)*FS)obs.pop_front();
        double mt=0,mv=0,xx=0,xy=0;
        for(auto u:obs){mt+=u.first;mv+=u.second;}
        mt/=obs.size();mv/=obs.size();
        for(auto u:obs){xx+=pow(u.first-mt,2);xy+=(u.first-mt)*(u.second-mv);}
        slope=obs.size()<6?0:max(-.0007,min(.0007,xy/(xx+1e-12)));
        lag=mv+slope*(n-mt);
        if(mode==7 && abs(slope)<.000035 && abs(mv-locked)<3){slope=0;lag=locked;}
        else if(mode>=5 && abs(slope)<.000035){slope=0;lag=round(mv);locked=lag;}
        return jump;
    }
};
struct Banks {
    FrequencyFilter f{B},shadow{B};
    V tmp=V(B);
    int frame=0,active=0;
    double a=0,b=0,c=0;
    void process(const V& x,const V& d,V& y){
        bool stop=energy(x)/B<1e-4||energy(d)>4*energy(x);
        f.process(x,d,y,true);shadow.process(x,d,tmp,stop);
        a+=energy(y);b+=energy(tmp);c+=energy(d);active+=!stop;
        if(++frame%16==0){
            if(active>=6&&b<.94*a&&b<.95*c)f.H=shadow.H;
            else if(b>1.5*a)shadow.H=f.H;
            a=b=c=0;active=0;
        }
    }
};
int main(int argc,char** argv){
    if(argc!=2)return 1;
    string dir=argv[1];
    ifstream input(dir+"/pair.bin",ios::binary);
    ofstream log(dir+"/trace.csv");
    log<<"sample,raw,confidence,mode,lag,ppm,shift,relock\n"<<setprecision(10);
    Tracker track;Servo ctl[8];Banks bank[8];
    ofstream out[8];
    for(int i=0;i<8;i++)out[i].open(dir+"/a"+to_string(i)+".bin",ios::binary);
    V buf(2*B),ring(F),d(B),x(B),y(B);
    int n=0;
    while(input.read((char*)buf.data(),2*B*sizeof(double))){
        for(int j=0;j<B;j++){
            ring[(n+j)%F]=buf[2*j];d[j]=buf[2*j+1];track.push(buf[2*j],d[j]);
        }
        for(int m=0;m<8;m++){
            for(int j=0;j<B;j++){
                double shift=max(0.,min(double(R),ctl[m].at(n+j)-Guard));
                double t=n+j-shift;int k=int(floor(t));double u=t-k;
                x[j]=(1-u)*ring[(k+F)%F]+u*ring[(k+1+F)%F];
            }
            bank[m].process(x,d,y);
            out[m].write((char*)y.data(),B*sizeof(double));
        }
        n+=B;
        if(n>=W && n%Hop==0){
            Peak p=track.find();
            for(int m=0;m<8;m++){
                bool reset=ctl[m].update(n,p,m);
                double v=ctl[m].at(n);
                log<<n<<','<<p.lag<<','<<p.confidence<<','<<m<<','<<v<<','<<ctl[m].slope*1e6<<','<<min(double(R),max(0.,v-Guard))<<','<<reset<<'\n';
            }
        }
    }
    for(auto& f:out)if(!f)return 3;
    return n&&input.eof()&&log?0:2;
}
