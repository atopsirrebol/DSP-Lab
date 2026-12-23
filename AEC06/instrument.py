"""Extend the disposable AEC04 build once. Do not patch your system WebRTC."""
import sys
from pathlib import Path
root=Path(sys.argv[1])
src=root/'src/audio_processing/aec3'
def patch(p,changes):
    s=p.read_text(encoding='utf8')
    for old,new in changes:
        if s.count(old)!=1:raise RuntimeError((p,old))
        s=s.replace(old,new)
    p.write_text(s,encoding='utf8')
patch(root/'runner.cc',[('webrtc::EchoCanceller3Factory factory(config);','''if(lab_mode==17) config.delay.hysteresis_limit_blocks=0;
 if(lab_mode==18) config.delay.delay_headroom_samples=0;
 if(lab_mode==19) config.echo_removal_control.has_clock_drift=true;
 webrtc::EchoCanceller3Factory factory(config);''')])
patch(src/'block_processor.cc',[
 ('extern int lab_mode;', '#include <cstdio>\nextern int lab_mode;'),
 ('echo_path_variability.clock_drift = delay_controller_->HasClockdrift();','''const bool drift=delay_controller_->HasClockdrift();
    echo_path_variability.clock_drift = lab_mode!=16 && drift;
    std::printf("%zu,%d,%d,%d\\n",capture_call_counter_,
      estimated_delay_ ? static_cast<int>(estimated_delay_->delay) : -1,
      int(drift),int(echo_path_variability.delay_change != EchoPathVariability::DelayAdjustment::kNone));''')])
