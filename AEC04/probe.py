"""Run once after AEC03/instrument.py in a disposable source tree."""
import sys
from pathlib import Path
src=Path(sys.argv[1])/'src/audio_processing/aec3'
for name,edits in {
 'residual_echo_estimator.cc':[
 ('/ erle[ch][k];','/ (lab_mode==10 ? 1.f : lab_mode==11 ? 10.f : erle[ch][k]);'),
 ('R2[ch][k] += reverb_power[k];','if(lab_mode!=12 && lab_mode!=15) R2[ch][k] += reverb_power[k];')],
 'suppression_gain.cc':[
 ('G[k] = std::max(std::min(G[k], max_gain[k]), min_gain[k]);','if(lab_mode!=13 && lab_mode!=15) G[k] = std::max(std::min(G[k], max_gain[k]), min_gain[k]);'),
 ('if (enr > p.enr_transparent_[k] && emr > p.emr_transparent_[k])','if (enr > p.enr_transparent_[k] && (lab_mode==14 || emr > p.emr_transparent_[k]))'),
 ('g = std::max(g, p.emr_transparent_[k] / emr);','if(lab_mode==14) g=std::max(g,0.f); else g = std::max(g, p.emr_transparent_[k] / emr);')]
}.items():
 p=src/name
 s=p.read_text()
 for a,b in [('namespace webrtc {','extern int lab_mode;\nnamespace webrtc {')]+edits:
    assert s.count(a)==1,a
    s=s.replace(a,b)
 p.write_text(s)

