<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>路径突变回放 · DSP Lab 05</title>
<style>
body{max-width:960px;margin:4vh auto;padding:0 4vw;background:#091522;color:#e6f3ff;font:16px/1.6 system-ui}small,b,output{color:#6be2cb}select,button{padding:10px;border-radius:8px;background:#19344d;color:white;border:1px solid #46637b;font:inherit;margin:4px}button{cursor:pointer}canvas,input{width:100%;accent-color:#6be2cb}canvas{background:#102338;border-radius:12px;margin-top:14px}p{color:#acc3d7}h1{font-size:clamp(22px,4vw,36px);margin:10px 0}audio{width:100%}output{font-variant-numeric:tabular-nums}
</style>
<small>DSP LAB　 /　 AEC 05　　 16 kHz　 ·　 SYNTHETIC</small>
<h1>8.30 秒，回声换了一条路</h1>
<p>拖动时间轴，观察主峰从第 55 点移到第 110 点。橙线是原版 M0，绿线是所选输出。音频为有色噪声，先调低音量。</p>
<select id="method"><option value="m6">M6 · 快速稀疏候选</option><option value="m0">M0 · 原版</option><option value="m2">M2 · 稀疏投影</option><option value="m3">M3 · 变步长</option><option value="m4">M4 · 清零后台</option><option value="w">WebRTC AEC3 · 完整输出</option></select>
<select id="source"><option value="y">听算法输出</option><option value="d">听麦克风</option><option value="s">听近端目标</option></select>
<button id="jump">跳到变化前 100 ms</button>
<canvas width="960" height="420" id="plot"></canvas>
<input type="range" min="0" max="3999" value="1500" id="seek" aria-label="回放毫秒">
<output id="status"></output>
<audio controls id="sound"></audio>
<p>上图为过去 128 ms 回声与输出误差的功率比（dB）。下图显示当前前台滤波器抽头，省略绝对值 ≤ 0.03 的项。步长倍率是后台的更新参数。切换试听源时图表仍跟随所选算法。</p>
<script>
const data=__DATA__, $=id=>document.getElementById(id),a=$('sound'),c=$('plot').getContext('2d'),seek=$('seek'),m=$('method'),src=$('source')
a.volume=.18
function line(x,y,u,v,col){c.strokeStyle=col;c.beginPath();c.moveTo(x,y);c.lineTo(u,v);c.stroke()}
function draw(){
 const j=Math.min(499,Math.floor(+seek.value/8)),o=data[m.value],r=o.trace[j]
 c.clearRect(0,0,960,420);c.fillStyle='#cde2f2';c.font='18px system-ui'
 for(let i=-10;i<=40;i+=10){let y=188-4*i;line(52,y,940,y,'#314c61');c.fillText(i,12,y+5)}
 for(let i=0;i<5;i++)c.fillText((7+i)+' s',50+214*i,254)
 for(const [q,col] of [[data.m0,'#ffb569'],[o,'#5be1cf']])q.curve.forEach((v,i,b)=>{if(i)line(52+i*1.76,188-4*b[i-1],52+(i+1)*1.76,188-4*v,col)})
 line(338,8,338,230,'#ef8da2');line(52+(j+1)*1.76,8,52+(j+1)*1.76,230,'white')
 c.fillText(r?'前台冲激响应  /  0 – 511 samples':'AEC3 本次仅采集输出',52,295)
 line(52,350,932,350,'#526985')
 if(r)for(const [k,v] of r[2])line(52+k*1.72,350,52+k*1.72,350-70*v,'#6be2cb')
 $('status').textContent=(7+seek.value/1000).toFixed(3)+' s　'+o.curve[j].toFixed(1)+' dB　'+(r?'步长倍率 '+r[0]+['',' · 更新',' · 强更新'][r[1]]:'')
}
function loadTrack(){let t=seek.value/1000,playing=!a.paused;a.src='data:audio/wav;base64,'+(src.value==='y'?data[m.value].audio:data[src.value]);a.currentTime=t;if(playing)a.play();draw()}
function tick(){if(!a.paused){seek.value=Math.min(3999,Math.round(a.currentTime*1000));draw();requestAnimationFrame(tick)}}
a.onplay=tick;a.onseeked=()=>{seek.value=Math.round(a.currentTime*1000);draw()};m.onchange=src.onchange=loadTrack;seek.oninput=()=>{a.currentTime=seek.value/1000;draw()};$('jump').onclick=()=>{seek.value=1200;seek.oninput()};loadTrack()
</script></html>
