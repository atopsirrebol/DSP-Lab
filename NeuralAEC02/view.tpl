<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Neural AEC 02 · 同一段录音</title>
<style>body{margin:6vh auto;max-width:950px;padding:3%;background:#091924;color:#e5f2fd;font:17px/1.7 system-ui}b,output{color:#54e3c6}small,p{color:#adc4d6}article,button,select{background:#122c3f;color:white;border:1px solid #32566b;border-radius:12px;padding:12px;margin:4px;font:inherit}button{cursor:pointer}button.on{border-color:#54e3c6;color:#54e3c6}svg,input,audio{width:100%;accent-color:#54e3c6}strong{display:block;font-size:22px}section{display:flex;flex-wrap:wrap}section button{flex:1}</style>
<b>DSP LAB　 /　 NEURAL AEC　02</b><h1>同一段录音，回声还剩多少？</h1><p id="tag"></p>
<select aria-label="观察窗"><option>远端 · 总衰减 dB</option><option>近端 · 差值 dBFS</option><option>混合 · 总衰减 dB</option></select><section></section>
<article><b id="legend"></b>　<small>灰色为麦克风，底色为观察窗</small><svg viewBox="0 0 920 270"></svg><input type="range" aria-label="时间" min="0"><output></output><audio controls hidden></audio></article>
<p id="note"></p><small>电平按 100 ms 统计，图底截于 −100 dBFS。没有干净近端标签，混合窗衰减不能代表人声质量。</small>
<script>
const D=DATASET,$=s=>document.querySelector(s),t=$('input'),a=$('audio'),q=$('select'),mic=D.rows[0],n=mic.line.length;
let m=2;t.max=n-1;
$('#tag').textContent=D.label+' · 16 kHz · '+(D.rows.length>5?'含板载处理':'未采集板载通道')+(D.sync.ppm!=null?' · '+D.sync.ppm+' ppm':'');
function draw(){
const r=D.rows[m],i=+t.value,[l,h]=D.zones[q.selectedIndex],X=j=>55+850*j/n,Y=v=>15-2.2*Math.max(-100,v);
let s='<rect x="'+X(l*10)+'" y="15" width="'+850*(h-l)*10/n+'" height="220" fill="#214753"/>';
for(let v=0;v>=-100;v-=20)s+='<path stroke="#476475" d="M55 '+Y(v)+'h850"/><text fill="#bcd" y="'+(Y(v)+5)+'">'+v+'</text>';
for(let k=0;k<n;k+=50)s+='<text fill="#bcd" x="'+X(k)+'" y="260">'+k/10+' s</text>';
for(let z of [mic,r])s+='<polyline fill="none" stroke="'+(z===mic?'#91a9ba':'#54e3c6')+'" stroke-width="2" points="'+z.line.map((v,j)=>X(j)+','+Y(v)).join(' ')+'"/>';
$('svg').innerHTML=s+'<path stroke="#ffbc65" d="M'+X(i)+' 15v220"/>';
$('output').textContent=(i/10).toFixed(1)+' s　Mic '+mic.line[i]+'　输出 '+r.line[i]+' dBFS';
$('#legend').textContent=r.name+'　'+l+'–'+h+' 秒';
}
function pick(){
$('section').replaceChildren(...D.rows.slice(2).map((r,j)=>{let b=document.createElement('button');b.className=j+2===m?'on':'';b.innerHTML=r.name+'<strong>'+r.values[q.selectedIndex].toFixed(2)+'</strong>';b.onclick=()=>{m=j+2;pick()};return b}));
let r=D.rows[m];$('#note').textContent='补偿 '+r.lag+' 点 · 越界 '+r.over+' 点 · '+['远端窗衰减越大，输出越安静。','差值越负，波形越接近麦克风。','同时听近端是否被截断。'][q.selectedIndex]+(r.corr!=null&&r.corr<.5?' 对齐相关性偏低，谨慎解释。':'');
if(r.wav){a.hidden=false;let pos=t.value/10;a.src='data:audio/wav;base64,'+r.wav;a.currentTime=pos}draw()}
a.ontimeupdate=()=>{t.value=Math.floor(a.currentTime*10);draw()};t.oninput=()=>{if(!a.hidden)a.currentTime=t.value/10;draw()};q.onchange=()=>{t.value=D.zones[q.selectedIndex][0]*10;pick()};q.onchange()
</script>