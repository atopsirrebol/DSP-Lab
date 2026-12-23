// Far-only PCM16 stimulus -> selected speaker. Never monitor the mic on the speaker.
// stdout is binary interleaved double reference + mic for aec12.
#include <algorithm>
#include <cstdio>
#include <cstdint>
#include <fstream>
#include <stdexcept>
#include <iostream>
#include <vector>
#include <string>
#include <chrono>
#include <thread>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#include <mmdeviceapi.h>
#include <audioclient.h>
#include <wrl/client.h>
#include <io.h>
#include <fcntl.h>
using Microsoft::WRL::ComPtr;
void check(HRESULT h){
    if(FAILED(h)){
        std::cerr<<"HRESULT 0x"<<std::hex<<unsigned(h)<<"\n";
        throw std::runtime_error("WASAPI");
    }
}
struct Endpoint {
    ComPtr<IAudioClient> client;
    HANDLE ready=CreateEventW(nullptr,FALSE,FALSE,nullptr);
    UINT32 size=0;
    void open(IMMDeviceEnumerator* devices,EDataFlow flow,int channels){
        if(!ready)throw std::runtime_error("event");
        ComPtr<IMMDevice> dev;
        check(devices->GetDefaultAudioEndpoint(flow,eConsole,&dev));
        check(dev->Activate(__uuidof(IAudioClient),CLSCTX_ALL,nullptr,(void**)client.GetAddressOf()));
        WAVEFORMATEX fmt{WAVE_FORMAT_PCM,WORD(channels),16000,DWORD(32000*channels),WORD(2*channels),16,0};
        DWORD flags=AUDCLNT_STREAMFLAGS_EVENTCALLBACK;
        if(channels<=2)flags|=AUDCLNT_STREAMFLAGS_AUTOCONVERTPCM|AUDCLNT_STREAMFLAGS_SRC_DEFAULT_QUALITY;
        check(client->Initialize(AUDCLNT_SHAREMODE_SHARED,flags,400000,0,&fmt,nullptr));
        check(client->SetEventHandle(ready));
        check(client->GetBufferSize(&size));
    }
    ~Endpoint(){if(client)client->Stop();if(ready)CloseHandle(ready);}
};
#else
#include <alsa/asoundlib.h>
struct Endpoint {
    snd_pcm_t* pcm=nullptr;
    void open(const char* name,snd_pcm_stream_t flow,int channels){
        check(snd_pcm_open(&pcm,name,flow,SND_PCM_NONBLOCK));
        check(snd_pcm_set_params(pcm,SND_PCM_FORMAT_S16_LE,SND_PCM_ACCESS_RW_INTERLEAVED,channels,16000,0,40000));
    }
    static void check(long n){if(n<0)throw std::runtime_error(snd_strerror(int(n)));}
    ~Endpoint(){if(pcm)snd_pcm_close(pcm);}
};
#endif
int main(int argc,char** argv)try{
    if(argc<4)throw std::runtime_error("duplex stimulus.s16|probe channels micIndex [capturePCM playbackPCM]");
    int ch=std::stoi(argv[2]),mic=std::stoi(argv[3]);
    if(ch<1||ch>16||mic<0||mic>=ch)throw std::runtime_error("channel");
    bool probe=std::string(argv[1])=="probe";
    std::vector<int16_t> ref(1600,0);
    if(!probe){
        std::ifstream f(argv[1],std::ios::binary);
        int16_t x;
        while(f.read((char*)&x,2))ref.push_back(int16_t(x*.125));
        if(ref.size()==1600||f.gcount())throw std::runtime_error("expected raw mono 16 kHz s16le");
        ref.resize(ref.size()+8000);
    }
    size_t sent=0,received=0;
    double packet[512]{};
    auto capture=[&](int16_t x){
        if(received>=ref.size())return;
        auto j=2*(received%256);
        packet[j]=ref[received]/32768.;packet[j+1]=x/32768.;
        ++received;
        if(received%256==0||received==ref.size()){
            if(fwrite(packet,sizeof(double),j+2,stdout)!=j+2||fflush(stdout))throw std::runtime_error("pipe");
        }
    };
    Endpoint in,out;
#ifdef _WIN32
    _setmode(_fileno(stdout),_O_BINARY);
    check(CoInitializeEx(nullptr,COINIT_MULTITHREADED));
    ComPtr<IMMDeviceEnumerator> devices;
    check(CoCreateInstance(__uuidof(MMDeviceEnumerator),nullptr,CLSCTX_ALL,IID_PPV_ARGS(&devices)));
    in.open(devices.Get(),eCapture,ch);out.open(devices.Get(),eRender,1);
    std::cerr<<"WASAPI buffers (frames) "<<in.size<<" / "<<out.size<<"\n";
    if(probe)return 0;
    ComPtr<IAudioCaptureClient> reader;
    ComPtr<IAudioRenderClient> writer;
    check(in.client->GetService(IID_PPV_ARGS(&reader)));
    check(out.client->GetService(IID_PPV_ARGS(&writer)));
    auto fill=[&](){
        UINT32 pad;check(out.client->GetCurrentPadding(&pad));
        if(!pad&&sent&&sent<ref.size())throw std::runtime_error("render underrun");
        UINT32 n=out.size-pad;
        if(!n)return;
        BYTE* bytes;check(writer->GetBuffer(n,&bytes));
        for(UINT32 i=0;i<n;i++)reinterpret_cast<int16_t*>(bytes)[i]=sent<ref.size()?ref[sent++]:0;
        check(writer->ReleaseBuffer(n,0));
    };
    fill();check(in.client->Start());check(out.client->Start());
    HANDLE events[]={in.ready,out.ready};
    while(received<ref.size()){
        if(WaitForMultipleObjects(2,events,FALSE,1000)>=WAIT_OBJECT_0+2)throw std::runtime_error("audio stall");
        fill();
        UINT32 n;check(reader->GetNextPacketSize(&n));
        while(n){
            BYTE* bytes;DWORD flags;
            check(reader->GetBuffer(&bytes,&n,&flags,nullptr,nullptr));
            if(received&&(flags&AUDCLNT_BUFFERFLAGS_DATA_DISCONTINUITY))throw std::runtime_error("capture gap");
            for(UINT32 i=0;i<n;i++)capture(flags&AUDCLNT_BUFFERFLAGS_SILENT?0:reinterpret_cast<int16_t*>(bytes)[i*ch+mic]);
            check(reader->ReleaseBuffer(n));check(reader->GetNextPacketSize(&n));
        }
    }
#else
    in.open(argc>4?argv[4]:"default",SND_PCM_STREAM_CAPTURE,ch);
    out.open(argc>5?argv[5]:"default",SND_PCM_STREAM_PLAYBACK,1);
    if(probe)return 0;
    std::vector<int16_t> buf(256*ch);
    Endpoint::check(snd_pcm_start(in.pcm));
    auto last=std::chrono::steady_clock::now();
    while(received<ref.size()){
        if(sent<ref.size()){
            auto w=snd_pcm_writei(out.pcm,ref.data()+sent,std::min<size_t>(1024,ref.size()-sent));
            if(w!=-EAGAIN){Endpoint::check(w);sent+=w;}
        }
        auto n=snd_pcm_readi(in.pcm,buf.data(),256);
        if(n!=-EAGAIN)Endpoint::check(n);
        if(n>0){
            for(long i=0;i<n;i++)capture(buf[i*ch+mic]);
            last=std::chrono::steady_clock::now();
        }else std::this_thread::sleep_for(std::chrono::milliseconds(1));
        if(std::chrono::steady_clock::now()-last>std::chrono::seconds(1))throw std::runtime_error("capture stall");
    }
#endif
    if(sent+4000<ref.size())throw std::runtime_error("render incomplete");
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
