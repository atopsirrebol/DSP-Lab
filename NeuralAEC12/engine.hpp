#pragma once
#include "../NeuralAEC11/tracker.hpp"
#include <chrono>
#include <onnxruntime_cxx_api.h>
#include <filesystem>
namespace aec {
class Res {
    Ort::Env env{ORT_LOGGING_LEVEL_ERROR,"gaze"};
    Ort::SessionOptions options;
    Ort::Session session{nullptr};
    Ort::MemoryInfo memory=Ort::MemoryInfo::CreateCpu(OrtArenaAllocator,OrtMemTypeDefault);
    array<float,48> state{},next{};
    array<Ort::Value,2> inputs{Ort::Value(nullptr),Ort::Value(nullptr)};
    array<Ort::Value,2> outputs{Ort::Value(nullptr),Ort::Value(nullptr)};
    template<size_t L> Ort::Value tensor(array<float,L>& data){
        int64_t dims[]={1,1,L};
        return Ort::Value::CreateTensor<float>(memory,data.data(),L,dims,3);
    }
public:
    array<float,128> features{};
    array<float,33> gains{};
    explicit Res(const std::filesystem::path& model){
        options.SetIntraOpNumThreads(1);options.SetInterOpNumThreads(1);
        session=Ort::Session(env,model.c_str(),options);
        inputs[0]=tensor(features);inputs[1]=tensor(state);
        outputs[0]=tensor(gains);outputs[1]=tensor(next);
        run();state.fill(0);
    }
    Res(const Res&)=delete;
    void run(){
        const char* in[]={"frame","state"};const char* out[]={"gain","next"};
        session.Run(Ort::RunOptions{nullptr},in,inputs.data(),2,out,outputs.data(),2);
        state=next;
    }
};
struct Output {
    Telemetry stats{};
    array<float,N> pcm{};
    array<float,32> spectrum{};
    double mic=0,output=0,ref=0,prob=0,us=0;
};
class Engine {
    using Clock=std::chrono::steady_clock;
    static double us(Clock::time_point a){return std::chrono::duration<double,std::micro>(Clock::now()-a).count();}
    Res res;
    Tracker tracker;
    FFT<1024> fft;
    array<FFT<1024>::Vec,3> z{};
    array<array<float,2048>,3> buf{};
    array<float,1024> win{},acc{},den{};
    array<Output,8> meta{};
    int64_t n=0,sent=0;
    double rms=.0036,last=1;
    bool done=false;
    void analyse(){
        // Pack two real transforms into one complex FFT. Left pad only.
        for(int i=0;i<1024;i++){
            int k=((n*N+1024+i)%2048);
            z[0][i]=C(buf[0][k]*win[i],buf[1][k]*win[i]);
            z[2][i]=buf[2][k]*win[i];
        }
        fft(z[0]);fft(z[2]);
        for(int j=0;j<=512;j++){
            C a=z[0][j],b=std::conj(z[0][(1024-j)%1024]);
            z[0][j]=(a+b)*.5;z[1][j]=(a-b)*C(0,-.5);
        }
        auto& p=res.features;
        double mean=0;
        for(int c=0;c<4;c++)for(int b=0;b<32;b++){
            double value=0;
            for(int j=16*b;j<16*b+16;j++){
                auto v=c==3?z[1][j]-z[2][j]:z[c][j];value+=std::norm(v);
            }
            p[c*32+b]=float(value/16);
            if(!c)mean+=value/16;
        }
        rms=.92*rms+.08*mean/(32*windowPower);
        double gain=std::clamp(.06/std::sqrt(rms+1e-8),.25,2.);
        for(auto& v:p)v=.25f*std::log10(float(v*gain*gain)+1e-6f);
        auto start=Clock::now();res.run();ortUs=us(start);
        auto& y=z[2];auto& g=res.gains;
        for(int j=0;j<=512;j++){
            float a=g[std::min(31,j/16)];
            y[j]*=a+.75f*g[32]*g[32]*(1-a);
            if(j>0&&j<512)y[1024-j]=std::conj(y[j]);
        }
        {
            auto& o=meta[(n-1)%8];o.prob=g[32];
            for(int b=0;b<32;b++){
                double total=0;
                for(int i=0;i<16;i++)total+=std::norm(y[b*16+i]);
                o.spectrum[b]=float(10*std::log10(total/(16*windowPower)+1e-13));
            }
        }
        fft(y,true);
        for(int i=0;i<N;i++){
            float current=float(y[768+i].real());
            if(!look){acc[i]=current;den[i]=1;continue;}
            // Retain only two rightmost WOLA contributions.
            acc[i]=pending[i]+float(y[512+i].real())*win[512+i];
            den[i]=win[768+i]*win[768+i]+win[512+i]*win[512+i];
            pending[i]=current*win[768+i];
        }
    }
    Output emit(){
        Output o=meta[sent%8];
        double target=tracker.gains[sent%8];
        for(int i=0;i<N;i++){
            double y=acc[i]/den[i];
            if(std::abs(y)>.94)y=std::copysign(.94+.05*std::tanh((std::abs(y)-.94)/.05),y);
            y*=i<32?last+(target-last)*i/31.:target;
            if(!std::isfinite(y))throw std::runtime_error("nonfinite output");
            o.pcm[i]=float(y);o.output+=y*y/N;
        }
        last=target;++sent;
        return o;
    }
    array<float,N> pending{};
    double windowPower=0;
    bool look;
public:
    double trackerUs=0,ortUs=0;
    explicit Engine(const std::filesystem::path& model,bool oneHop=false):res(model),look(oneHop){
        for(int j=0;j<1024;j++){
            win[j]=look?float(.5-.5*std::cos(2*pi*j/1024)):
                   (j<768?float(.5-.5*std::cos(pi*j/768)):1.f);
            windowPower+=win[j]*win[j];
        }
    }
    bool push(const Input& in,Output& output){
        if(done)throw std::logic_error("already flushed");
        for(int i=0;i<N;i++)if(!std::isfinite(in.x[i])||!std::isfinite(in.d[i]))
            throw std::invalid_argument("nonfinite input");
        auto& info=meta[n%8];info=Output{};info.stats.frame=n;
        info.ref=energy(in.x)/N;info.mic=energy(in.d)/N;
        auto t=Clock::now();auto e=tracker.process(in,info.stats);trackerUs=us(t);
        for(int j=0;j<N;j++){
            auto k=(n*N+j)%2048;
            buf[0][k]=float(in.x[j]);buf[1][k]=float(in.d[j]);buf[2][k]=float(e[j]);
        }
        ++n;
        analyse();
        if(look&&n==1)return false;
        output=emit();return true;
    }
    bool flush(Output& o){
        if(done)throw std::logic_error("already flushed");
        done=true;
        if(!look||!n)return false;
        for(int j=0;j<N;j++)for(auto& row:buf)row[(n*N+j)%2048]=0;
        ++n;analyse();o=emit();return true;
    }
};
}
