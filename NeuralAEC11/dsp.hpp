#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstdint>
#include <stdexcept>
#if defined(__AVX2__) && !defined(AEC_SCALAR)
#include <immintrin.h>
#elif defined(__aarch64__) && !defined(AEC_SCALAR)
#include <arm_neon.h>
#endif

namespace aec {
using std::array;
using C=std::complex<double>;
constexpr int N=256;
constexpr double pi=3.14159265358979323846;
using Block=array<double,N>;
struct Input { Block x,d; };
inline double dot(const double* a,const double* b,int n=N){
    double s=0; int i=0;
#if defined(__AVX2__) && !defined(AEC_SCALAR)
    auto v=_mm256_setzero_pd();
    for(;i+4<=n;i+=4)
        v=_mm256_add_pd(v,_mm256_mul_pd(_mm256_loadu_pd(a+i),_mm256_loadu_pd(b+i)));
    double tmp[4];_mm256_storeu_pd(tmp,v);
    for(auto x:tmp)s+=x;
#elif defined(__aarch64__) && !defined(AEC_SCALAR)
    auto v=vdupq_n_f64(0);
    for(;i+2<=n;i+=2)v=vaddq_f64(v,vmulq_f64(vld1q_f64(a+i),vld1q_f64(b+i)));
    s=vaddvq_f64(v);
#endif
    for(;i<n;i++)s+=a[i]*b[i];
    return s;
}
inline double energy(const Block& x){return dot(x.data(),x.data());}
inline double sat(double x){return std::clamp(x,0.,1.);}
template<int L> struct FFT {
    static_assert((L&(L-1))==0);
    using Vec=array<C,L>;
    array<C,L/2> roots;
    array<int,L> rev{};
    FFT(){
        for(int j=0;j<L/2;j++)roots[j]=std::polar(1.,-2*pi*j/L);
        for(int j=1;j<L;j++)rev[j]=(rev[j/2]>>1)+(j%2)*(L/2);
    }
    void operator()(Vec& z,bool inverse=false) const {
        for(int i=0;i<L;i++)if(i<rev[i])std::swap(z[i],z[rev[i]]);
        for(int m=1;m<L;m*=2){
            for(int i=0;i<L;i+=2*m)for(int j=0;j<m;j++){
                C w=roots[j*(L/(2*m))];
                C b=z[i+j+m]*(inverse?std::conj(w):w),a=z[i+j];
                z[i+j]=a+b;z[i+j+m]=a-b;
            }
        }
        if(inverse)for(auto& a:z)a/=double(L);
    }
};

struct Shadow {
    using Spectrum=FFT<512>::Vec;
    using Filter=array<array<C,N+1>,16>;
    FFT<512> fft;
    Filter X{},fg{},bg{};
    Block prev{};
    array<double,640> hist{};
    array<array<C,130>,4> cross{};
    array<array<double,130>,4> px{};
    array<double,130> pd{};
    array<double,16> weights{};
    int wins=0,bad=0,event=0;
    double level=.001,ef=0,eb=0,coh=0;
    Shadow(){for(int j=0;j<16;j++)weights[j]=.08+std::exp(-j/3.5);}
    static void mirror(Spectrum& z){
        for(int j=1;j<N;j++)z[512-j]=std::conj(z[j]);
    }
    Block error(const Filter& h,const Block& d){
        Spectrum z{};
        for(int p=0;p<16;p++)for(int j=0;j<=N;j++)z[j]+=X[p][j]*h[p][j];
        mirror(z);fft(z,true);
        Block r;
        for(int i=0;i<N;i++)r[i]=d[i]-z[N+i].real();
        return r;
    }
    Block process(const Block& x,const Block& d,int64_t age){
        Spectrum z{},D{};
        for(int j=0;j<N;j++){z[j]=prev[j];z[N+j]=x[j];D[j]=d[j];hist[384+j]=x[j];}
        prev=x;fft(z);fft(D);
        for(int p=15;p>0;p--)X[p]=X[p-1];
        std::copy_n(z.begin(),N+1,X[0].begin());
        Block b=error(bg,d),f=error(fg,d),out=f;
        const double xp=energy(x)/N,dp=energy(d)/N,fp=energy(f)/N,bp=energy(b)/N;
        level=.96*level+.04*xp;coh=0;
        for(int j=3;j<130;j++)pd[j]=.9*pd[j]+.1*std::norm(D[j]);
        for(int p=0;p<4;p++){
            Spectrum A{};
            for(int j=0;j<N;j++)A[j]=hist[384-p*128+j];
            fft(A);double sum=0;
            for(int j=3;j<130;j++){
                px[p][j]=.9*px[p][j]+.1*std::norm(A[j]);
                cross[p][j]=.9*cross[p][j]+.1*std::conj(A[j])*D[j];
                sum+=sat(std::norm(cross[p][j])/(px[p][j]*pd[j]+1e-10));
            }
            coh=std::max(coh,sum/127);
        }
        for(int j=0;j<384;j++)hist[j]=hist[j+N];
        bool hold=xp<std::max(1e-8,.0005*level)||(age>12&&coh<.16&&dp>2e-6&&fp>.16*dp);
        ef=.8*ef+.2*fp;eb=.8*eb+.2*bp;
        wins=eb<.88*ef&&!hold?wins+1:0;
        bad=eb>2*ef+1e-8?bad+1:0;event=0;
        if(!std::isfinite(bp)||bp>25*dp+.001||bad>=3){
            bg=fg;bad=0;eb=ef;event=-1;hold=true;
        }else if(wins>=3){
            fg=bg;ef=eb;wins=0;event=1;
            for(int i=0;i<N;i++)out[i]=f[i]+(b[i]-f[i])*(i/255.);
        }
        if(!hold){
            const double mu=.18+.72*sat((coh-.09)/.3);
            Spectrum E{};
            for(int i=0;i<N;i++)E[N+i]=b[i];
            fft(E);
            for(int j=0;j<=N;j++){
                double den=N*std::max(level*.003,1e-7);
                for(int p=0;p<16;p++)den+=weights[p]*std::norm(X[p][j]);
                E[j]/=den;
            }
            for(int p=0;p<16;p++){
                for(int j=0;j<=N;j++)z[j]=weights[p]*std::conj(X[p][j])*E[j];
                mirror(z);fft(z,true);
                for(int i=0;i<N;i++){z[i]=z[i].real();z[N+i]=0.;}
                fft(z);
                for(int j=0;j<=N;j++)bg[p][j]+=mu*z[j];
            }
        }
        Block pred;
        for(int j=0;j<N;j++)pred[j]=d[j]-out[j];
        double alpha=sat(dot(pred.data(),d.data())/(energy(pred)+.005*energy(d)+1e-9));
        for(int j=0;j<N;j++)out[j]=d[j]-alpha*pred[j];
        return out;
    }
};
} // namespace aec