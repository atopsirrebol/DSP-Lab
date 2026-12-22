"""Apply once after the AEC02 build patch. Use a disposable vendor checkout."""
from pathlib import Path
import sys
base=Path(sys.argv[1])
src=base/'src/audio_processing/aec3'
def patch(path,edits):
    s=path.read_text(encoding='utf8')
    for a,b in edits:
        assert s.count(a)==1,(path,a)
        s=s.replace(a,b)
    path.write_text(s,encoding='utf8')
patch(base/'runner.cc',[
 ('int main(', 'int lab_mode=0;\nint main('),
 ('if(argc!=3)return 1;', 'if(argc!=4)return 1; lab_mode=std::stoi(argv[3]);'),
])
patch(src/'echo_remover.cc',[
 ('namespace webrtc {','extern int lab_mode;\nnamespace webrtc {'),
 ('const auto& Y_fft = aec_state_.UseLinearFilterOutput() ? E : Y;', '''const auto& Y_fft = (lab_mode==4 || (lab_mode!=5 && aec_state_.UseLinearFilterOutput())) ? E : Y;'''),
 ('// Suppressor nearend estimate.', '''if(lab_mode==6){for(auto& v:R2)for(auto& p:v)p*=.25f;for(auto& v:R2_unbounded)for(auto& p:v)p*=.25f;}
    if(lab_mode==3){
      for(auto& v:R2)v.fill(0.f);
      for(auto& v:R2_unbounded)v.fill(0.f);
    }
    // Suppressor nearend estimate.'''),
 ('suppression_filter_.ApplyGain(','''if(lab_mode==1 || lab_mode==4 || lab_mode==5 || lab_mode==9)G.fill(1.f);
    if(lab_mode==7){
      float total=0; for(float v:G)total+=v*v;
      G.fill(std::sqrt(total/G.size()));
    }
    suppression_filter_.ApplyGain(''')])
patch(src/'suppression_filter.cc',[
 ('namespace webrtc {','extern int lab_mode;\nnamespace webrtc {'),
 ('VectorMath(optimization_).Sqrt(noise_gain);','VectorMath(optimization_).Sqrt(noise_gain);\n  if(lab_mode==2)noise_gain.fill(0.f);')])
patch(src/'block_processor.cc',[
 ('namespace webrtc {','extern int lab_mode;\nnamespace webrtc {'),
 ('render_buffer_->AlignFromDelay(estimated_delay_->delay);','(lab_mode!=8 && lab_mode!=9) && render_buffer_->AlignFromDelay(estimated_delay_->delay);')])
