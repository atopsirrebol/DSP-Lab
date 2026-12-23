#include "engine.hpp"
#include <fstream>
#include <iostream>
#include <memory>
#include <vector>
#include <string>
#include <thread>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#include <psapi.h>
#endif
using namespace aec;
using Clock=std::chrono::steady_clock;
long rss(){
#ifdef _WIN32
 PROCESS_MEMORY_COUNTERS p{};
 if(GetProcessMemoryInfo(GetCurrentProcess(),&p,sizeof p))return p.WorkingSetSize/1024;
#else
 std::ifstream f("/proc/self/status");std::string s;long k;
 while(f>>s){if(s=="VmRSS:"&&f>>k)return k;std::getline(f,s);}
#endif
 return -1;
}
struct Row{double total,track,ort,peak,late;long mem;};
int main(int argc,char** argv){
 if(argc<4)return 2;
 std::ifstream f(argv[2],std::ios::binary);
 std::vector<array<double,2>> a;array<double,2> pair;
 while(f.read((char*)pair.data(),sizeof pair))a.push_back(pair);
 if(a.empty())return 3;
 bool one=std::string(argv[argc-1])=="one";
 if(one)--argc;
 auto engine=std::make_unique<Engine>(std::filesystem::u8path(argv[1]),one);
 size_t k=0;
 std::vector<Row> log(std::stoi(argv[3]));
#ifdef _WIN32
 struct Timer{
    HANDLE h=nullptr;
    ~Timer(){if(h)CloseHandle(h);}
 } timer;
 if(argc>5){
    timer.h=CreateWaitableTimerExW(nullptr,nullptr,2,TIMER_ALL_ACCESS);
    if(!timer.h)return 6;
 }
#endif
 auto start=Clock::now();
 for(size_t i=0;i<log.size();i++){
    Input in;Output o;
    for(int j=0;j<N;j++){in.x[j]=a[k][0];in.d[j]=a[k][1];k=(k+1)%a.size();}
    auto due=start+std::chrono::milliseconds(16*i);
#ifdef _WIN32
    if(timer.h){
        LARGE_INTEGER rel;
        rel.QuadPart=-std::chrono::duration_cast<std::chrono::nanoseconds>(due-Clock::now()).count()/100;
        if(rel.QuadPart<0){
            if(!SetWaitableTimer(timer.h,&rel,0,nullptr,nullptr,FALSE))return 7;
            if(WaitForSingleObject(timer.h,1000)!=WAIT_OBJECT_0)return 8;
        }
    }else
#endif
    if(argc>4)std::this_thread::sleep_until(due);
    auto t=Clock::now();
    bool ready=engine->push(in,o);
    if(ready!=(i>=size_t(one))||(ready&&o.stats.frame!=int64_t(i)-one))return 4;
    auto end=Clock::now();
    double peak=0;
    for(float x:o.pcm){if(!std::isfinite(x)||std::abs(x)>1)return 5;peak=std::max(peak,std::abs(double(x)));}
    log[i]={std::chrono::duration<double,std::micro>(end-t).count(),engine->trackerUs,engine->ortUs,peak,
        argc>4?std::chrono::duration<double,std::micro>(end-due).count():0,i%625?0:rss()};
 }
 if(one){
    Output tail;
    if(!engine->flush(tail)||tail.stats.frame!=int64_t(log.size()-1))return 9;
    for(float x:tail.pcm){
        if(!std::isfinite(x)||std::abs(x)>1)return 5;
        log.back().peak=std::max(log.back().peak,std::abs(double(x)));
    }
 }
 std::cerr<<std::chrono::duration<double>(Clock::now()-start).count()<<" seconds\n";
 std::cout<<"total,tracker,ort,peak,response,rss_kib\n";
 for(auto& r:log)std::cout<<r.total<<','<<r.track<<','<<r.ort<<','<<r.peak<<','<<r.late<<','<<r.mem<<'\n';
}
