#include "ring.hpp"
#include "dsp.hpp"
#include <thread>
using namespace aec;
int main(){
    Ring<int,32> q;
    int v;
    if(q.try_pop(v))return 1;
    for(int i=0;i<32;i++)if(!q.try_push(i))return 2;
    if(q.try_push(32))return 3;
    for(int i=0;i<32;i++)if(!q.try_pop(v)||v!=i)return 4;
    std::thread producer([&]{
        for(int i=0;i<1000000;i++)while(!q.try_push(i))std::this_thread::yield();
    });
    bool ok=true;
    for(int i=0;i<1000000;i++){
        while(!q.try_pop(v))std::this_thread::yield();
        if(v!=i)ok=false;
    }
    producer.join();
    if(!ok||q.try_pop(v))return 5;
    FFT<2048> fft;
    FFT<2048>::Vec z{};
    for(int i=0;i<2048;i++)z[i]=std::polar(1.,2*pi*i*17/2048);
    auto original=z;
    fft(z);
    if(std::abs(z[17]-2048.)>1e-9)return 6;
    fft(z,true);
    for(int i=0;i<2048;i++)if(std::abs(z[i]-original[i])>1e-11)return 7;
    double a[]={1,2,3,4,5};
    return dot(a,a,5)==55?0:8;
}