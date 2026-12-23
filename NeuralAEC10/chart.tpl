<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>首个 250 ms · Neural AEC 10</title>
<style>
body{background:#081522;color:#edf7ff;font:16px/1.65 system-ui;margin:3% auto;width:min(95%,960px)}section{background:#112539;padding:20px;border-radius:18px;margin:18px 0}small,b,a{color:#63e1ca}h1{font-size:clamp(24px,4vw,40px);margin:6px 0}h2{font-size:20px;margin:0 0 10px}button,select{background:#17354e;border:1px solid #3d627c;border-radius:8px;color:white;padding:9px;margin:3px;font-size:15px}button[aria-pressed=true]{background:#70dfc9;color:#0b1b25}input{accent-color:#63e1ca;width:100%}audio,svg{display:block;width:100%;margin:10px auto}p,footer{font-size:14px;color:#b7cddd}.row{display:grid;grid-template-columns:28% 1fr 76px;gap:8px;align-items:center;margin:10px 0;font-size:14px}.row i{height:12px;border-radius:5px}.row b{text-align:right}.badge{display:inline-block;padding-right:20px;font-size:15px}
</style><small>DSP LAB　 /　 NEURAL AEC　10</small><h1>回声路径变了，前 250 ms 发生了什么？</h1>
<section><h2>01　从 50 ms 小窗看恢复</h2><select id="condition"><option value="d0_jump1">线性 · 路径切换</option><option value="d1.8_jump1">强失真 · 路径切换</option><option value="d0_jump0">线性 · 路径不变</option><option value="d1.8_jump0">强失真 · 路径不变</option></select><div id="bars"></div>
<p>上方为整段 250 ms 能量比，逐条转 dB 后平均。下方为每 50 ms 的衰减，横轴是相对 3 秒标记的毫秒数，浅色区为首 250 ms。全部为 12 段远端单讲。</p>
<svg viewBox="0 0 900 310"></svg><input id="time" type="range" aria-label="相对时间" min="0" max="39" value="10"><div id="point"></div></section>
<section><h2>02　双讲会触发切换吗？</h2><select id="scene"><option value="dt">仅双讲</option><option value="both">双讲与路径同时变化</option><option value="same_delay">更换响应，直达延迟不变</option><option value="offset">切换位置偏离块边界</option></select><div id="detect"></div><div id="compare"></div></section>
<section><h2>03　时钟漂移</h2><select id="ppm"><option>-400</option><option>0</option><option>400</option></select> ppm<div id="drift"></div><p>以 6 条麦克风信号分别模拟采样率偏差。统计 2–6 秒远端衰减。用持续门控与关补偿对比可单独观察跟踪收益。</p></section>
<section><h2>04　同一段声音，切换算法听</h2><select id="clip"></select><button id="jump">回到 2.75 秒</button><div id="tracks"></div><audio controls></audio><p>3 秒切换路径。每组选取手记 10 相对 AEC3 首窗差值低、中、高的样本。切换音轨保留播放位置。未单独归一化，请先调低音量。</p></section>
<footer>可听部分仅含 <a href="https://www.openslr.org/31/">Mini LibriSpeech</a> 派生语音 · Vassil Panayotov 等 · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · 裁剪、混响、非线性模拟及算法处理。</footer>
<script>
const D=PAYLOAD,$=id=>document.getElementById(id),names={mic:'麦克风',v9:'手记 09',buffered:'手记 10',aec3:'AEC3',full:'持续门控',no_gain:'无额外增益',fixed:'固定学习率',locked:'关跳变检测',no_clock:'关漂移补偿'},colors={v9:'#92aecd',buffered:'#63e1ca',aec3:'#ffb577',full:'#ccabff'},main=['v9','buffered','aec3']
function bars(id,keys,vals){let max=Math.max(1,...vals.map(Math.abs));$(id).innerHTML=keys.map((k,i)=>'<div class="row"><span>'+names[k]+'</span><i style="background:'+(colors[k]||'#799ab4')+';width:'+Math.abs(vals[i])*100/max+'%"></i><b>'+vals[i].toFixed(2)+' dB</b></div>').join('')}
function chart(){
 let g=$('condition').value,data=D.curves[g],ix=+$('time').value,keys=['v9','locked','fixed','no_gain','full','buffered','aec3'].filter(k=>data[k])
 bars('bars',keys,keys.map(k=>D.stats[g][k]))
 let x=i=>54+20.6*i,y=v=>258-v*3.05,svg='<rect x="'+x(10)+'" width="103" height="280" fill="#204055"/>',txt='<b class="badge">'+(ix-10)*50+' 至 '+(ix-9)*50+' ms</b>'
 for(let v=0;v<=80;v+=20)svg+='<path stroke="#355068" d="M48 '+y(v)+'h840"/><text fill="#b8cddb" x="14" y="'+y(v)+'">'+v+'</text>'
 for(let i=0;i<40;i+=5)svg+='<text x="'+(x(i)-12)+'" y="303" fill="#b8cddb">'+(i-10)*50+'</text>'
 for(let k of [...main,'full']){
 let v=data[k];svg+='<polyline stroke="'+colors[k]+'" stroke-width="3" fill="none" points="'+v.map((u,i)=>x(i)+','+y(u)).join(' ')+'"/><circle fill="'+colors[k]+'" cx="'+x(ix)+'" cy="'+y(v[ix])+'" r="5"/>'
 txt+='<span class="badge" style="color:'+colors[k]+'">'+names[k]+' '+v[ix].toFixed(2)+' dB</span>'}
 document.querySelector('svg').innerHTML=svg+'<path stroke="white" stroke-dasharray="5 6" d="M'+x(ix)+' 0v280"/>';$('point').innerHTML=txt
}
function tests(){let k=$('scene').value,r=D.tests[k];$('detect').textContent='3 秒标记后 250 ms 内触发 '+r[0]+' / 12 段。下方为'+(['dt','both'].includes(k)?'双讲 SNR':'远端衰减')+'，偏移组的衰减按实际切换点计算。';bars('compare',main,r.slice(1));bars('drift',['no_clock','full','buffered','aec3'],D.drift[$('ppm').value])}
$('time').oninput=$('condition').onchange=chart;$('ppm').onchange=$('scene').onchange=tests;chart();tests()
const player=document.querySelector('audio'),sel=$('clip');let current='buffered'
D.clips.forEach((c,i)=>sel.add(new Option((i<3?'线性':'强失真')+' · '+c.id+' · 差值 '+c.delta+' dB',i)))
function play(k,reset=false){let pos=reset?2.75:player.currentTime,go=!reset&&!player.paused;current=k;let d=D.clips[sel.selectedIndex]
 $('tracks').replaceChildren()
 for(let key in d.audio){let b=document.createElement('button');b.textContent=names[key];b.setAttribute('aria-pressed',key===k);b.onclick=()=>play(key);$('tracks').append(b)}
 player.src='data:audio/wav;base64,'+d.audio[k];player.currentTime=pos;if(go)player.play().catch(()=>{})}
$('jump').onclick=()=>player.currentTime=2.75;sel.onchange=()=>play(current,true);play(current,true)
</script></html>