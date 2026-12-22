// Compile alongside ../AEC/aec.cpp from the first article.
#define main first_article_main
#include "../AEC/aec.cpp"
#undef main
#include <iomanip>
double magnitude(const NLMS& f){return sqrt(energy(f.h));}
double magnitude(const FrequencyFilter& f){
 double p=0;
 for(auto& h:f.H)for(auto z:h)p+=norm(z);
 return sqrt(p/f.n); // Parseval
}
template<class T>
void publish(T& f,T& shadow){f.H=shadow.H;}
void publish(NLMS& f,NLMS& shadow){f.h=shadow.h;}
template<class T>
void test(string dir,string tag,T f,int B,int mode,ofstream& trace){
 T shadow=f;
 ifstream data(dir+"/pair.bin",ios::binary);
 ofstream output(dir+"/"+tag+".bin",ios::binary);
 V buf(B*2),x(B),d(B),e(B),u(B);
 int interval=2048/B; int frame=0,active=0,hang=0;
 double a=0,b=0,c=0,gain=1;
 Detector det;
 while(data.read((char*)buf.data(),B*2*sizeof(double))){
  for(int i=0;i<B;i++){x[i]=buf[i*2];d[i]=buf[i*2+1];}
  double X=energy(x)/B,D=energy(d)/B;
  bool stop=X<1e-7;
  if(mode==1)stop=X<1e-4;
  if(mode>=2)stop=X<1e-4||D>4*X;
  if(mode==5)stop=det.detect(X,D)||X<1e-7;
  if(mode==3||mode==4||mode==6||mode==7){
   // Both banks see the same history. Only the shadow bank learns.
   f.process(x,d,e,true);
   shadow.process(x,d,u,stop);
   a+=energy(e);b+=energy(u);c+=energy(d);
   active+=!stop;
   if((frame+1)%interval==0){
    if((mode==6||mode==7) && magnitude(shadow)>1.2)publish(shadow,f);
    else if(active*B>=768 && b<.94*a && b<.95*c)publish(f,shadow);
    else if(b>1.5*a)publish(shadow,f);
    a=b=c=0;active=0;
   }
   // No sample limiter. Estimate a residual gain only in echo-dominant blocks.
   if(mode==4){
    double ratio=energy(e)/(energy(d)+1e-12);
    if(stop||ratio>.32)hang=3;
    bool protect=hang>0;
    if(protect)--hang;
    double target=protect?1.:max(.15,min(1.,sqrt(ratio/.32)));
    double next=protect?1.:gain+.45*(target-gain);
    for(int i=0;i<B;i++)e[i]*=gain+(next-gain)*(i+1)/B;
    gain=next;
   }
  }else f.process(x,d,e,stop);
  bool bypass=(mode==7||mode==8) && energy(e)>1.5*energy(d);
  if(bypass)e=d; // bounded damage at the expense of passing echo
  output.write((char*)e.data(),B*sizeof(double));
  trace<<tag<<','<<frame*B<<','<<db(X)<<','<<db(D)<<','<<magnitude(f)<<','<<stop<<','<<bypass<<','<<gain<<'\n';
  ++frame;
 }
 if(!frame||!output)throw runtime_error("input or output file failure");
}
int main(int argc,char** argv){
 if(argc!=2)return 1;
 string dir=argv[1];ofstream tr(dir+"/trace.csv");
 tr<<"model,sample,far_db,mic_db,norm,frozen,bypass,gain\n";
 for(int m:{0,1,2}){
  string suffix=to_string(m);
  test(dir,"nlms"+suffix,NLMS(),128,m,tr);
  test(dir,"fdaf"+suffix,FrequencyFilter(512),512,m,tr);
  test(dir,"mdf"+suffix,FrequencyFilter(128),128,m,tr);
 }
 test(dir,"nlms8",NLMS(),128,8,tr);test(dir,"nlms7",NLMS(),128,7,tr);test(dir,"nlms6",NLMS(),128,6,tr);test(dir,"nlms3",NLMS(),128,3,tr);test(dir,"fdaf3",FrequencyFilter(512),512,3,tr);
 for(int m:{3,4,5})test(dir,"mdf"+to_string(m),FrequencyFilter(128),128,m,tr);
}




