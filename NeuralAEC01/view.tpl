<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>双讲实验室 · Neural AEC 01</title>
<style>body{background:#081722;color:#eef7ff;font:16px/1.65 system-ui;margin:5vw auto;padding:0 5%;max-width:990px}b,a,output{color:#52edd0}h1{font-size:clamp(26px,4vw,44px);margin:8px 0}p,small{color:#b1c7d7}select,button,article{color:inherit;background:#102938;border:1px solid #28495b;border-radius:12px;padding:12px;margin:4px;font:inherit}button{cursor:pointer;text-align:left;flex:1}button.active{border-color:#52edd0;background:#143e45}section{display:flex;flex-wrap:wrap}strong{display:block;font-size:24px}article{padding:3%}svg,input{width:100%;accent-color:#52edd0}i{color:#ffb966;font-style:normal}em{color:#b8a1ff;font-style:normal}</style>
<b>DSP LAB　 /　 NEURAL AEC　 01</b><h1>回声变强时，谁还听得见近端？</h1>
<p>切换条件看组均值，选择一段录音看逐帧响应。80 段公开语音合成实验 · 全部离线可用</p>
<select id="group" aria-label="环境"><option value="test">常规声场</option><option value="stress">压力声场</option></select>
<select id="ser" aria-label="信回比"><option value="">全部 SER</option></select>
<select id="clip" aria-label="场景"></select>
<p id="info"></p><section id="cards"></section>
<article><b>近端概率</b>　<i>路径变化概率</i>　<em>平均增益</em>　<small>绿底为双讲计分窗，虚线为换路点</small>
<svg viewBox="0 0 900 240" id="chart"></svg>
<input aria-label="时间" id="time" type="range" min="0" max="149" value="60"><output id="out"></output></article>
<p>留意 3–4 秒，播放参考暂停了。如果近端还有声音，增益接近零会造成误伤。每点平均 40 ms，状态输出未经概率校准。选中模型只改变曲线，卡片大字为单段双讲 SNR，小字为筛选组平均值。</p>
<article>旧例回归 · 弱信号双讲 SNR<br>旧版 21.96 → 完整增强 0.30 → 混合回放 16.27 dB<br><small>这条旧合成样例独立于上方 80 段。混合训练缓解了退步，仍有差距。</small></article>
<a href="https://github.com/atopsirrebol/DSP-Lab/tree/main/NeuralAEC01">实验方法与逐条数据 ↗</a>
<script>
const data=DATASET,$=s=>document.getElementById(s),g=$('group'),s=$('ser'),c=$('clip'),t=$('time');
let rows,m=2;
for(let n=-10;n<=10;n+=5)s.add(new Option('SER '+n+' dB',n));
function filter(){
rows=data.filter(r=>r.group===g.value&&(!s.value||s.value===r.ser));
c.replaceChildren(...rows.map((r,j)=>new Option('#'+r.seed+' · Δ '+(r.scores[2]-r.scores[0]).toFixed(2)+' dB',j)));draw()}
function draw(){
const r=rows[+c.value],a=r.lines[m],k=+t.value;
$('info').textContent=rows.length+' 段 · 列表 Δ 为完整增强相对旧版的变化 ｜ 当前 SER '+r.ser+' dB · 初始延迟 '+(+r.delay/16).toFixed(2)+' ms · '+r.ppm+' ppm · 衰减参数 '+r.rt+' s · drive '+r.drive;
$('cards').replaceChildren(...['AEC07','简单路径','完整增强','混合回放'].map((n,j)=>{
let b=document.createElement('button');b.className=j===m?'active':'';
b.innerHTML=n+'<strong>'+r.scores[j].toFixed(2)+' dB</strong><small>均值 '+(rows.reduce((v,q)=>v+q.scores[j],0)/rows.length).toFixed(2)+' dB</small>';b.onclick=()=>{m=j;draw()};return b}));
const X=u=>40+u*140,Y=v=>210-1.9*v;
let h='';
for(let [l,u] of [[r.start/16000,3],[4.1,r.stop/16000]])h+='<rect x="'+X(l)+'" y="20" width="'+140*(u-l)+'" height="190" fill="#204845"/>';
for(let v of [0,50,100])h+='<path stroke="#426073" d="M40 '+Y(v)+'h840"/><text fill="#bdd" y="'+Y(v)+'">'+v+'</text>';
for(let i=0;i<=6;i++)h+='<text fill="#bdd" x="'+X(i)+'" y="233">'+i+'s</text>';
if(+r.switch>=0)h+='<path stroke="orange" stroke-dasharray="5 4" d="M'+X(r.switch/16000)+' 20v190"/>';
a.forEach((v,j)=>h+='<polyline fill="none" stroke="'+['#52edd0','#ffb966','#b8a1ff'][j]+'" stroke-width="2.3" points="'+v.map((z,i)=>X(.04*i+.02)+','+Y(z)).join(' ')+'"/>');
$('chart').innerHTML=h+'<path stroke="white" d="M'+X(.04*k+.02)+' 20v190"/>';
$('out').textContent=(.04*k+.02).toFixed(2)+' s　近端 '+a[0][k]+'%　换路 '+a[1][k]+'%　增益 '+a[2][k]+'%'}
g.onchange=s.onchange=filter;c.onchange=draw;t.oninput=draw;filter()
</script></html>