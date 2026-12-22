#include "api/echo_canceller3_config.h"
#include "api/echo_canceller3_factory.h"
#include "api/echo_control.h"
#include "api/environment.h"
#include "audio_processing/audio_buffer.h"
#include <fstream>
#include <iostream>
int main(int argc,char** argv){
 if(argc!=3)return 1;
 std::ifstream in(argv[1],std::ios::binary);
 std::ofstream out(argv[2],std::ios::binary);
 if(!in||!out)return 2;
 webrtc::Environment env;
 webrtc::EchoCanceller3Config config;
 webrtc::EchoCanceller3Factory factory(config);
 auto a=factory.Create(env,16000,1,1);
 webrtc::AudioBuffer x(16000,1,16000,1,16000,1),d(16000,1,16000,1,16000,1);
 double pair[320],y[160]; int frames=0;
 while(in.read(reinterpret_cast<char*>(pair),sizeof pair)){
  for(int i=0;i<160;i++){
   x.channels()[0][i]=float(pair[2*i]*32768);
   d.channels()[0][i]=float(pair[2*i+1]*32768);
  }
  a->AnalyzeRender(&x);a->AnalyzeCapture(&d);a->ProcessCapture(&d,false);
  for(int i=0;i<160;i++)y[i]=d.channels_const()[0][i]/32768.;
  out.write(reinterpret_cast<char*>(y),sizeof y);++frames;
 }
 std::cerr<<frames<<" frames\n";
 return frames&&out?0:3;
}
