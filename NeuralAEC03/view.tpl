<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>听见记忆 · Neural AEC 03</title>
<style>body{max-width:980px;margin:4vh auto;background:#0a1526;color:#edf4ff;font:16px/1.65 system-ui;padding:3%}h1{font-size:clamp(27px,4vw,43px);margin:.3em 0}b,a,output{color:#55e3c1}p,small{color:#b2c5dd}article,button,select{background:#13253e;color:inherit;border:1px solid #344a65;padding:12px;border-radius:12px;margin:4px 0;font:inherit}button,select{cursor:pointer}button.on{border-color:#55e3c1;color:#55e3c1;background:#163c47}nav{display:flex;gap:6px;flex-wrap:wrap}button{flex:auto;padding:9px}strong{display:block}canvas,svg,input,audio{width:100%;accent-color:#55e3c1}canvas{height:170px}i{color:#ffb56b;font-style:normal}em{color:#99b9ff;font-style:normal}select{max-width:100%}</style>
<b>DSP LAB　/　NEURAL AEC　03</b><h1>网络记住了什么？</h1>
<p>先听输入与近端目标，再对比三种网络。选「归零」听同一组权重在每帧忘掉历史后会怎样。</p>
<select aria-label="试听场景"></select><p id="meta"></p><nav></nav>
<article><small>频谱　顶部 8 kHz · 底部 0 Hz　｜　统一色阶 −95 至 −10 dB　｜　时间 0–6 秒</small>
<canvas width="299" height="256"></canvas>
<b>近端概率</b>　<i>换路概率</i>　<em>平均增益</em>　<small>绿底为双讲计分窗</small>
<svg viewBox="0 0 900 148"></svg>
<input aria-label="播放位置" type="range" min="0" max="5999" step="1" value="0"><output></output>
<audio controls></audio></article>
<p>卡片数字为这一段的双讲 SNR（dB）。每组按 GRU 相对 MLP 的增量挑选两端和中间样例。输入和目标没有网络状态。切换保持播放位置，试听未单独增响。</p>
<small>语音来自 <a href="https://www.openslr.org/31/">Mini LibriSpeech</a>，Vassil Panayotov 等，<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>。已裁剪、混响、重混与滤波。<a href="https://github.com/atopsirrebol/DSP-Lab/tree/main/NeuralAEC03">实验与代码 ↗</a></small>
<script>
const data=DATASET,$=s=>document.querySelector(s),a=$('audio'),sel=$('select'),pos=$('input'),ctx=$('canvas').getContext('2d');
let track=3,raw;
data.forEach(({meta:r},i)=>sel.add(new Option((i<3?'常规':'压力')+' #'+r.seed+' · '+['最大改善','最大退步','中间样例','最大退步','最大改善','中间样例'][i],i)));
function cursor(ms){
pos.value=ms;const t=+pos.value/1000,k=Math.floor(t/.008),r=data[sel.value].tracks[track];
ctx.putImageData(raw,0,0);ctx.fillStyle='white';ctx.fillRect(Math.floor(299*t/6),0,1,256);
$('#line').setAttribute('x1',t*150);$('#line').setAttribute('x2',t*150);
$('output').textContent=t.toFixed(3)+' s　'+(r.lines?'近端 '+r.lines[0][k]+'%　换路 '+r.lines[1][k]+'%　增益 '+r.lines[2][k]+'%':'参考试听')}
function choose(j,first=false){
const resume=!first&&!a.paused,t=first?0:+pos.value/1000;track=j;
const {meta:r,tracks}=data[sel.value],v=tracks[j];
$('#meta').textContent='SER '+r.ser+' dB　衰减参数 '+r.rt+' s　漂移 '+r.ppm+' ppm　初始延迟 '+r.delay/16+' ms　换路 '+(r.switch<0?'无':(r.switch/16000).toFixed(2)+' s');
$('nav').replaceChildren(...tracks.map((z,k)=>{let b=document.createElement('button');b.className=k===j?'on':'';b.innerHTML=['输入','近端目标','MLP','GRU','LSTM','GRU 归零','LSTM 归零'][k]+'<strong>'+(z.snr?Number(z.snr).toFixed(2):'—')+'</strong>';b.onclick=()=>choose(k);return b}));
raw=ctx.createImageData(299,256);let bytes=atob(v.spec);
for(let x=0;x<299;x++)for(let y=0;y<256;y++){
let q=bytes.charCodeAt(x*256+y)/255;
raw.data.set([8+245*q*q,17+226*q,38+140*Math.sin(q*2.8),255],4*((255-y)*299+x))}
let h='';
for(let [l,u] of [[r.start/16000,3],[4.1,r.stop/16000]])h+='<rect fill="#15424b" x="'+150*l+'" width="'+150*(u-l)+'" height="122"/>';
for(let k=0;k<=6;k++)h+='<text x="'+Math.min(880,k*150)+'" y="143" fill="#acc">'+k+'s</text>';
if(v.lines)v.lines.forEach((arr,i)=>h+='<polyline fill="none" stroke="'+['#55e3c1','#ffb56b','#99b9ff'][i]+'" stroke-width="2" points="'+arr.map((z,k)=>1.2*k+','+(119-1.15*z)).join(' ')+'"/>');
$('svg').innerHTML=h+'<line id="line" stroke="white" y2="122"/>';
a.src='data:audio/wav;base64,'+v.audio;a.currentTime=t;cursor(t*1000);if(resume)a.play().catch(()=>{})}
a.ontimeupdate=()=>cursor(Math.min(5999,1000*a.currentTime));pos.oninput=()=>{a.currentTime=pos.value/1000;cursor(pos.value)};
sel.onchange=()=>choose(track,true);choose(3,true)
</script></html>