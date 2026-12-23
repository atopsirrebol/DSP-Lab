<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Neural AEC 04 · 相位试听室</title>
<style>body{max-width:1000px;margin:4vh auto;padding:3%;background:#0a1728;color:#eaf3ff;font:16px/1.65 system-ui}b,a,output{color:#57e3ca}p,small{color:#aec6db}select,button,article{background:#122840;border:1px solid #284562;color:inherit;border-radius:12px;padding:12px;font:inherit}button{cursor:pointer;flex:1;min-width:94px;padding:8px}nav{display:flex;flex-wrap:wrap;gap:6px;margin:18px 0}.on{background:#16424a;color:#68ffe2;border-color:#68ffe2}strong{display:block}canvas,input,audio{width:100%;accent-color:#57e3ca}canvas{height:154px;display:block;margin:8px 0}#phase{height:106px}i{color:#ffb266;font-style:normal}h1{font-size:clamp(24px,4vw,42px);margin:12px 0}select{max-width:100%}</style>
<b>DSP LAB　/　NEURAL AEC　04</b><h1>保持模长，只把相位转回去</h1>
<p>在「复数」和「仅模长」之间切换，听同一组权重输出的差异。卡片为本段双讲 SNR，单位 dB。</p>
<select aria-label="场景"></select><p id="desc"></p><nav></nav>
<article><b id="legend"></b>　<small>上 8 kHz · 下 0 Hz　幅度色阶 −95 至 −10 dB</small>
<canvas id="spec" width="299" height="256"></canvas>
<b>固定参照 · 复数模型的掩码相角</b>　<small>青为负，<i>橙为正</i>，暗色接近零</small>
<canvas id="phase" width="750" height="127"></canvas>
<input type="range" min="0" max="5999" step="1" aria-label="时间"><output></output><audio controls></audio></article>
<p>下图始终显示复数模型预测的旋转量，点选图中时频位置可读取近似相角。低能量频点的角度可能很大，但听感影响很小。上图随音轨更新。每组按相位贡献选最大、最小和中间样例。</p>
<small>来源 <a href="https://www.openslr.org/31/">Mini LibriSpeech</a> · Vassil Panayotov 等 · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · 经裁剪、重混和算法处理。<a href="https://github.com/atopsirrebol/DSP-Lab/tree/main/NeuralAEC04">实验代码与全组分数</a></small>
<script>
const D=DATASET,$=s=>document.querySelector(s),q=$('select'),a=$('audio'),p=$('input'),c=$('#spec'),h=$('#phase');
let j=5,bin=16,phase,images=[];
D.forEach((v,k)=>q.add(new Option((k<3?'常规':'压力')+' #'+v.meta.seed+' · '+['最大','最小','中间'][k%3]+' Δ '+v.delta+' dB',k)));
function paint(canvas,bytes,angle){
const w=canvas.width,n=canvas.height,ctx=canvas.getContext('2d'),img=ctx.createImageData(w,n);
for(let t=0;t<w;t++)for(let k=0;k<n;k++){
const x=bytes.charCodeAt(t*n+k),z=x/255,v=Math.min(1,Math.abs(x-128)/40);
img.data.set(angle?(x>128?[12+240*v,22+140*v,41+20*v,255]:[12+40*v,22+202*v,41+167*v,255]):[8+240*z*z,18+210*z,42+140*Math.sin(z*2.7),255],4*((n-1-k)*w+t))}
return img}
function cursor(ms){
p.value=ms;
for(const [k,b] of [c,h].entries()){const ctx=b.getContext('2d');ctx.putImageData(images[k],0,0);ctx.fillStyle='white';ctx.fillRect(Math.floor(p.value/6000*b.width),0,1,b.height)}
const t=Math.floor(+p.value/8),v=phase.charCodeAt(t*127+bin-1);
$('output').textContent=(p.value/1000).toFixed(3)+' s　'+bin*62.5+' Hz　掩码相角 ≈ '+((v-128)/80*180/Math.PI).toFixed(1)+'°'}
function draw(i,fresh=false){
let resume=!fresh&&!a.paused,ms=fresh?0:+p.value;j=i;
const v=D[q.value],m=v.meta,r=v.tracks[i],names=['输入','近端','AEC3','旧 Full','实数','复数','仅模长','复卷积'];
$('#desc').textContent='SER '+m.ser+' dB　漂移 '+m.ppm+' ppm　初始延时 '+m.delay/16+' ms　Δ = 复数 − 仅模长';
$('nav').replaceChildren(...v.tracks.map((z,k)=>{let b=document.createElement('button');b.className=i===k?'on':'';b.innerHTML=names[k]+'<strong>'+(z.snr==null?'—':z.snr.toFixed(2))+'</strong>';b.onclick=()=>draw(k);return b}));
$('#legend').textContent=names[i]+' · 频谱';
phase=atob(v.phase);images=[paint(c,atob(r.spec),false),paint(h,phase,true)];
a.src='data:audio/wav;base64,'+r.wav;a.currentTime=ms/1000;cursor(ms);if(resume)a.play().catch(()=>{})}
function seek(ms){cursor(ms);a.currentTime=p.value/1000}
h.onclick=e=>{bin=Math.max(1,127-Math.floor(127*e.offsetY/h.clientHeight));seek(e.offsetX/h.clientWidth*6000)}
p.oninput=()=>seek(+p.value);a.ontimeupdate=()=>cursor(1000*a.currentTime);q.onchange=()=>draw(j,true);draw(j,true)
</script></html>