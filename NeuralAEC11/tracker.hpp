#pragma once
#include "dsp.hpp"
namespace aec {
struct Telemetry {
    int64_t frame=0;
    double lag=0,conf=0,delay=0,ppm=0,mu=0,coh=0;
    int change=0,nearEnd=0,fast=0,event=0;
};
struct Tracker {
    Shadow shadow;
    FFT<2048> phat;
    array<double,1280> wide{};
    Block lastmic{};
    double delay=-1,rate=0,candidate=0,level=.0025,c0=0,c1=0;
    int64_t candidateAt=-2;
    int boost=0,window=0,sign=0,flips=0;
    struct Point {int64_t t; double lag;};
    array<Point,63> points{};
    int count=0;
    array<double,8> gains{};
    bool supported(double lag,const Block& d){
        FFT<2048>::Vec a{},b{};
        for(int i=0;i<N;i++){a[i]=lastmic[i];a[N+i]=d[i];}
        for(int i=0;i<1280;i++)b[i]=wide[i];
        phat(a);phat(b);
        for(int i=0;i<2048;i++){
            a[i]*=std::conj(b[i]);a[i]/=std::abs(a[i])+1e-9;
        }
        phat(a,true);double best=0;int peak=0;
        for(int j=0;j<=768;j++){
            double v=std::abs(a[(j+1280)%2048].real());
            if(v>best){peak=j;best=v;}
        }
        return std::abs(peak-lag)<3&&best>.095;
    }
    void drift(int64_t t,double lag){
        delay+=.7*(lag-delay);
        int m=0;
        for(int i=0;i<count;i++)if(points[i].t>=t-62)points[m++]=points[i];
        points[m++]={t,lag};count=m;
        if(m>=12){
            double sx=0,sy=0,sxx=0,sxy=0;
            for(int j=0;j<m;j++){
                double x=double(points[j].t-t),y=points[j].lag;
                sx+=x;sy+=y;sxx+=x*x;sxy+=x*y;
            }
            rate=std::clamp((sxy-sx*sy/m)/(sxx-sx*sx/m),-.16,.16);
        }
    }
    Block delayed(double lag){
        Block y;
        int k=int(std::floor(lag));double f=lag-k;
        for(int i=0;i<N;i++){
            int j=i+1024-k;y[i]=wide[j]+f*(wide[j-1]-wide[j]);
        }
        return y;
    }
    Block process(const Input& in,Telemetry& s){
        const Block& x=in.x;const Block& d=in.d;auto t=s.frame;
        Block y=shadow.process(x,d,t);
        s.coh=shadow.coh;s.event=shadow.event;
        for(int i=0;i<1024;i++)wide[i]=wide[i+N];
        std::copy(x.begin(),x.end(),wide.begin()+1024);
        array<double,1023> u{};array<double,1024> prefix{};
        Block v{};
        for(int j=0;j<1023;j++){
            u[j]=wide[257+j]-.9*wide[256+j];
            prefix[j+1]=prefix[j]+u[j]*u[j];
        }
        for(int j=0;j<255;j++)v[j]=d[j+1]-.9*d[j];
        double vv=energy(v),conf=-1,dd=energy(d);
        int peak=0;array<double,769> scores;
        for(int j=0;j<=768;j++){
            int k=768-j;
            double p=std::max(0.,prefix[k+255]-prefix[k]);
            double z=std::abs(dot(u.data()+k,v.data(),255))/std::sqrt(p*vv+1e-12);
            scores[j]=z;
            if(z>conf){conf=z;peak=j;}
        }
        double lag=peak;
        if(peak>0&&peak<768){
            double a=scores[peak-1],b=scores[peak+1];
            double curvature=a-2*conf+b+1e-12;
            if(std::abs(curvature)>1e-11)lag+=std::clamp(.5*(a-b)/curvature,-.5,.5);
        }
        bool ok=conf>.23&&dd>1e-5&&energy(x)>1e-6;
        if(delay>=0)delay=std::clamp(delay+rate,0.,768.);
        if(ok){
            if(delay<0){delay=lag;boost=8;}
            else if(std::abs(lag-delay)>8){
                double old=0;int mid=int(std::nearbyint(delay));
                for(int j=std::max(0,mid-2);j<=std::min(768,mid+2);j++)old=std::max(old,scores[j]);
                if(conf>old+.13&&t-candidateAt==1&&std::abs(lag-candidate)<2&&supported(lag,d)){
                    delay=lag;rate=0;count=0;boost=10;c0=c1=0;s.change=1;
                }
                candidateAt=conf>old+.1?t:-2;candidate=lag;
            }else candidateAt=-2;
            if(std::abs(lag-delay)<4)drift(t,lag);
        }
        lastmic=d;
        double strength=0;
        if(delay>=0){
            Block a=delayed(delay),b,e;
            double aa=energy(a);level=.94*level+.06*aa/N;
            double scale=std::sqrt(level);
            for(int j=0;j<N;j++)b[j]=std::tanh(a[j]/(scale+1e-6))*scale;
            double reg=.002*aa+1e-7,ab=dot(a.data(),b.data()),bb=energy(b)+reg;
            double r=dot(a.data(),d.data()),q=dot(b.data(),d.data());
            double det=(aa+reg)*bb-ab*ab,g0=(bb*r-ab*q)/det,g1=((aa+reg)*q-ab*r)/det;
            for(int j=0;j<N;j++)e[j]=d[j]-(g0*a[j]+g1*b[j]);
            double fit=1-energy(e)/(dd+1e-12);
            strength=fit;s.nearEnd=dd>1e-5&&(fit<.55||conf<.2);
            if(ok&&std::abs(lag-delay)>8&&conf>.35){
                Block trial=delayed(lag);
                double w=dot(trial.data(),d.data())/(energy(trial)+1e-6);
                for(int j=0;j<N;j++)e[j]=d[j]-trial[j]*w;
                if(energy(e)<.55*dd&&energy(e)<energy(y)){
                    y=e;s.fast=1;strength=1-energy(e)/(dd+1e-12);
                }
            }
            if(conf>.4&&fit>.62&&std::abs(lag-delay)<2){
                int polarity=(r>0)-(r<0);
                flips=sign&&polarity!=sign?flips+1:0;
                if(!sign||s.change){sign=polarity;flips=0;}
                if(flips>=2){s.change=1;sign=polarity;flips=0;c0=c1=0;boost=10;}
            }else flips=0;
            if(boost)--boost;
            if(!s.nearEnd&&aa>1e-5){
                s.mu=s.change||boost?.94:.12+.48*conf;
                c0=std::clamp(c0+s.mu*(g0-c0),-6.,6.);
                c1=std::clamp(c1+s.mu*(g1-c1),-6.,6.);
            }
            for(int j=0;j<N;j++)e[j]=d[j]-(c0*a[j]+c1*b[j]);
            if(energy(e)<energy(y)&&fit>.18){y=e;s.fast=1;}
        }
        if(s.change){
            window=16;
            if(strength>.65&&conf>.37)for(auto j=std::max<int64_t>(0,t-2);j<t;j++)gains[j%8]=.22;
        }
        double w=sat((strength-.55)/.33)*sat((conf-.2)/.26);
        gains[t%8]=window&&ok&&!s.nearEnd?1-.9*w:1.;
        if(window)--window;
        s.lag=lag;s.conf=conf;s.delay=delay<0?0:delay;s.ppm=rate*1e6/N;
        return y;
    }
};
} // namespace aec
