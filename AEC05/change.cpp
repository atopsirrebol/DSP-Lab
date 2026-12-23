#define main article1
#include "../AEC/aec.cpp"
#undef main
constexpr int B=128;
V taps(const FrequencyFilter& f){
    V h;
    for(auto section:f.H){
        fft(section,true);
        for(int j=0;j<B;j++)h.push_back(section[j].real());
    }
    return h;
}
void install(FrequencyFilter& f,const V& h){
    int i=0;
    for(auto& section:f.H){
        fill(section.begin(),section.end(),C(0));
        for(int j=0;j<B;j++)section[j]=h[i++];
        fft(section);
    }
}
// Threshold only the candidate. Never prune the active bank in place.
void propose(FrequencyFilter& probe,const FrequencyFilter& shadow,bool sparse){
    if(!sparse){probe.H=shadow.H;return;}
    V h=taps(shadow),v=h;
    for(auto& x:v)x=abs(x);
    nth_element(v.begin(),v.begin()+L/2,v.end());
    double threshold=max(.012,5.5*1.4826*v[L/2]);
    for(auto& x:h)if(abs(x)<threshold)x=0;
    install(probe,h);
}
void run(string dir,int mode){
    ifstream in(dir+"/pair.bin",ios::binary);
    string prefix=dir+"/m"+to_string(mode);
    ofstream out(prefix+".bin",ios::binary),log(prefix+".csv");
    FrequencyFilter front(B),shadow(B),probe(B);
    NLMS nlms;
    V buf(2*B),x(B),d(B),e(B),u(B),z(B);
    double a=0,b=0,c=0,p=0,rate=1;
    int active=0,frame=0,boost=0;
    log<<"block,rate,event,peak,taps\n";
    while(in.read((char*)buf.data(),2*B*sizeof(double))){
        for(int j=0;j<B;j++){x[j]=buf[2*j];d[j]=buf[2*j+1];}
        double X=energy(x)/B,D=energy(d)/B;
        bool stop=X<1e-4 || D>4*X;
        front.process(x,d,e,true);
        double used=stop?0:rate;
        shadow.process(x,d,u,stop,rate);
        probe.process(x,d,z,true);
        a+=energy(e);b+=energy(u);c+=energy(d);p+=energy(z);
        active+=!stop;
        V h=taps(front);
        int event=0;
        if(mode==5){
            used=stop?0:min(1.,max(.05,energy(e)/(energy(d)+1e-10)));
            nlms.process(x,d,e,stop,used);
            h=nlms.h;
        }
        if(++frame%(mode==6?8:16)==0){
            if(mode==0){
                if(active>=6 && b<.94*a && b<.95*c){front.H=shadow.H;event=1;}
                else if(b>1.5*a)shadow.H=front.H;
            }else if(mode!=5){
                // Probe coefficients were frozen BEFORE this 128 ms validation window.
                bool change=active>=(mode==6?3:6) && p<.94*a && p<.95*c;
                if(change){
                    front.H=probe.H;event=1;
                    if(p<.74*a){event=2;boost=2;}
                    if(mode==4 && event==2)install(shadow,V(L));
                }else if(b>1.5*a)shadow.H=front.H;
                propose(probe,shadow,mode>=2);
                if(mode>=3){
                    rate=mode==6?1.55:boost?1.7:(a<.02*c?.5:1.);
                    if(boost)--boost;
                }
            }
            a=b=c=p=0;active=0;
        }
        out.write((char*)e.data(),B*sizeof(double));
        log<<frame<<','<<used<<','<<event<<','<<(max_element(h.begin(),h.end(),[](double x,double y){return abs(x)<abs(y);})-h.begin())<<',';
        for(int j=0;j<L;j++)if(abs(h[j])>.03)log<<j<<':'<<h[j]<<' ';
        log<<'\n';
    }
    if(!frame||!in.eof()||!out||!log)throw runtime_error("I/O");
}
int main(int argc,char** argv){
    if(argc!=2)return 1;
    for(int i=0;i<7;i++)run(argv[1],i);
    return 0;
}
