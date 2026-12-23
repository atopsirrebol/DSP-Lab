#include "engine.hpp"
#include "../NeuralAEC11/ring.hpp"
#include <memory>
#include <thread>
#include <cstdio>
#include <chrono>
#include <iostream>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#define NOMINMAX
#include <windows.h>
#endif
using namespace aec;
using Clock=std::chrono::steady_clock;
struct Signal {
#if defined(_WIN32) && !defined(AEC_POLL)
    HANDLE h=CreateEventW(nullptr,FALSE,FALSE,nullptr);
    Signal(){if(!h)throw std::runtime_error("CreateEvent");}
    ~Signal(){CloseHandle(h);}
    void notify(){SetEvent(h);}
    void wait(){WaitForSingleObject(h,10);}
#else
    void notify(){}
    void wait(){std::this_thread::sleep_for(std::chrono::microseconds(100));}
#endif
};
template<class T,int L> struct Channel:Ring<T,L>{
    Signal readable,writable;
};
struct Queues {
    Channel<Input,4> input;
    Channel<Output,4> output;
    std::atomic<bool> eof{false},finished{false},failed{false};
};
template<class Q,class T>
bool receive(Q& q,T& item,std::atomic<bool>& done,std::atomic<bool>& failed){
    while(!failed.load()){
        if(q.try_pop(item)){q.writable.notify();return true;}
        if(done.load())return q.try_pop(item);
        q.readable.wait();
    }
    return false;
}
template<class Q,class T>
void send(Q& q,const T& item,std::atomic<bool>& failed){
    while(!failed.load()&&!q.try_push(item))q.writable.wait();
    q.readable.notify();
}
void process(Queues& q,Engine& engine){
    Input in;Output out;
    array<double,8> cost{};
    int64_t n=0;
    try{
        while(receive(q.input,in,q.eof,q.failed)){
            const auto t=Clock::now();
            bool ready=engine.push(in,out);
            cost[n++%8]=std::chrono::duration<double,std::micro>(Clock::now()-t).count();
            if(ready){out.us=cost[out.stats.frame%8];send(q.output,out,q.failed);}
        }
        if(!q.failed&&engine.flush(out)){auto& o=out;
            o.us=cost[o.stats.frame%8];send(q.output,o,q.failed);
        }
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';q.failed=true;}
    q.finished=true;q.output.readable.notify();
}
void writer(Queues& q){
    Output o;
    while(receive(q.output,o,q.finished,q.failed)){
        const auto& s=o.stats;
        // Little-endian float32: metadata, 32 bands and PCM. No ABI struct padding.
        array<float,304> packet={float(s.frame),float(o.us),float(o.ref),float(o.mic),float(o.output),
            float(s.delay),float(s.ppm),float(s.conf),float(s.mu),float(s.nearEnd),float(s.change),
            float(s.fast),float(o.prob),float(s.coh),float(s.event),float(s.lag)};
        std::copy(o.spectrum.begin(),o.spectrum.end(),packet.begin()+16);
        std::copy(o.pcm.begin(),o.pcm.end(),packet.begin()+48);
        if(std::fwrite(packet.data(),sizeof(float),packet.size(),stdout)!=packet.size()||std::fflush(stdout)){
            q.failed=true;break;
        }
    }
}
int main(int argc,char** argv){
    if(argc!=2&&argc!=3){std::cerr<<"usage: aec12 res.onnx [one] < interleaved.f64 > packets.f32\n";return 2;}
#ifdef _WIN32
    _setmode(_fileno(stdin),_O_BINARY);_setmode(_fileno(stdout),_O_BINARY);
#endif
    try{
        auto engine=std::make_unique<Engine>(std::filesystem::u8path(argv[1]),argc==3);
        auto q=std::make_unique<Queues>();
        std::thread dsp(process,std::ref(*q),std::ref(*engine));
        std::thread sink;
        try{sink=std::thread(writer,std::ref(*q));}
        catch(...){q->failed=true;dsp.join();throw;}
        array<double,512> raw{};
        while(!q->failed){
            auto bytes=std::fread(raw.data(),1,sizeof(raw),stdin);
            if(!bytes)break;
            if(bytes%(2*sizeof(double))){q->failed=true;break;}
            std::fill(raw.begin()+bytes/sizeof(double),raw.end(),0.);
            Input in;
            for(int i=0;i<N;i++){in.x[i]=raw[2*i];in.d[i]=raw[2*i+1];}
            send(q->input,in,q->failed);
        }
        if(std::ferror(stdin))q->failed=true;

        q->eof=true;q->input.readable.notify();dsp.join();sink.join();
        return q->failed?1:0;
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
