<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NKF + RES · 双讲保护</title><style>
body{background:#0a1724;color:#effaff;font:16px/1.5 system-ui;margin:3% auto;width:min(94%,960px)}small,b{color:#67ead0}h1{font-size:clamp(22px,4vw,36px)}section{background:#112639;padding:18px;border-radius:18px;margin:14px 0}
select,button{border:1px solid #41637b;color:white;background:#173248;padding:9px;border-radius:8px;margin:3px}button[aria-pressed=true]{background:#7de5ce;color:#102334}
.row{display:grid;grid-template-columns:26% 1fr 64px;gap:9px;align-items:center;margin:10px 0;font-size:14px}.bar{height:12px;border-radius:8px;background:#71e2c6}p,footer{color:#b2c8dd;font-size:14px}audio,canvas{display:block;width:100%;margin:12px 0}canvas{height:126px;cursor:crosshair}a{color:#8cf0d7}</style>
<small>DSP LAB　 /　 NEURAL AEC　07</small><h1>压住残余回声，如何保住人声？</h1>
<section><select id="group"><option value="all">全部 80 段</option><option value="test">常规 50 段</option><option value="stress">压力 30 段</option></select>
<select id="metric"><option>双讲 SNR</option><option>远端衰减</option><option>近端 SNR</option></select><div id="bars"></div><p>单位 dB，逐段均值。从 NKF 开始，依次加入残余抑制、语音保护和异常恢复。</p></section>
<section><select id="sample"></select><p id="note"></p><div id="tracks"></div><canvas width="960" height="150"></canvas><div id="prob"></div><audio controls></audio><p>点击波形跳转。选例为各组完整级联 相对 AEC3 双讲优势最大与最小的样本。按钮显示本段双讲 SNR，音量未单独归一化，试听前请调低音量。</p></section>
<section><h2>3 秒时切换回声路径</h2><select id="condition"><option value="d0_jump1">线性 · 切换</option><option value="d0_jump0">线性 · 不变</option><option value="d1.8_jump1">强失真 · 切换</option><option value="d1.8_jump0">强失真 · 不变</option></select>
<svg viewBox="0 0 850 270" style="width:100%"></svg><input aria-label="相对时间" type="range" min="0" max="11" value="4" style="width:100%"><div id="point"></div><p>远端单讲，12 段均值。每个点是 250 ms 窗口的衰减，横轴为窗口起点相对 3 秒的时间。橙色虚线为计划切换时刻。</p></section><footer>朗读来源 <a href="https://www.openslr.org/31/">Mini LibriSpeech</a> · Vassil Panayotov 等 · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · 经裁剪、合成回声、混合及算法处理。</footer>
<script>
const data=PAYLOAD,$=q=>document.querySelector(q),names={nkf:'NKF',res:'+ RES',protect:'+ 语音保护',cascade:'完整级联',official:'官方 NKF',scratch:'从零训练',fine:'微调',aec3:'WebRTC AEC3',aligned:'加时延对齐',prior:'先验输出',nodh:'去掉 Δh',reset:'清零 GRU',mic:'麦克风',target:'近端目标'}
function chart(){let j=$('#metric').selectedIndex,items=Object.entries(data.groups[$('#group').value]),max=Math.max(...items.map(([k,v])=>Math.abs(v[j])))
$('#bars').innerHTML=items.map(([k,v])=>'<div class="row"><span>'+names[k]+'</span><div class="bar" style="width:'+Math.abs(v[j])*100/max+'%;background:'+(v[j]<0?'#fe848c':k==='aec3'?'#ffbf74':'')+'"></div><b>'+v[j].toFixed(2)+'</b></div>').join('')}
$('#group').onchange=$('#metric').onchange=chart;chart()
let sel=$('#sample'),a=$('audio'),c=$('canvas'),ctx=c.getContext('2d'),current='cascade',peaks=[]
data.clips.forEach((d,i)=>sel.add(new Option((i<2?'常规':'压力')+' · '+d.id+'　差值 '+d.delta+' dB',i)))
function draw(){let prob=data.clips[sel.selectedIndex].prob
$('#prob').textContent='未重置分支 · 绿色曲线为近端活动分数　'+(100*prob[Math.min(375,Math.round(a.currentTime/.016))]).toFixed(1)+'%'
ctx.fillStyle='#081723';ctx.fillRect(0,0,960,150);peaks.forEach((v,i)=>{ctx.fillStyle=i<a.currentTime*160?'#ffbf74':'#68e2cb';ctx.fillRect(i,75-v,1,2*v+1)})
ctx.beginPath();prob.forEach((v,j)=>ctx.lineTo(j*960/375,145-v*138));ctx.lineWidth=2;ctx.strokeStyle='#abff64';ctx.stroke()}
function play(k,reset=false){
 let d=data.clips[sel.selectedIndex],time=reset?0:a.currentTime,go=!a.paused&&!reset;current=k
 $('#note').textContent='信回比 '+d.ser+' dB　 /　 '+names[k]+'　 /　 6 秒'
 $('#tracks').replaceChildren()
 for(let key in d.audio){let b=document.createElement('button');b.textContent=names[key]+(key in d.scores?' '+d.scores[key]:'');b.setAttribute('aria-pressed',key===k);b.onclick=()=>play(key);$('#tracks').append(b)}
 let wave=d.audio[k],pcm=new Int16Array(Uint8Array.from(atob(wave),x=>x.charCodeAt(0)).buffer,44)
 peaks=Array.from({length:960},(_,i)=>Math.min(74,Math.max(...pcm.slice(i*100,i*100+100).map(x=>Math.abs(x/2)))/220))
 a.src='data:audio/wav;base64,'+wave;a.currentTime=time;draw();if(go)a.play().catch(()=>{})
}
a.ontimeupdate=draw;c.onclick=e=>{a.currentTime=6*e.offsetX/c.clientWidth;draw()};sel.onchange=()=>play(current,true);play(current,true)
function paths(){
 let group=data.paths[$('#condition').value],j=+$('input').value,x=i=>54+i*68,y=v=>210-v*3.2
 let svg='',point='<b>'+((j-4)/4)+' s　</b>'
 for(let v=0;v<=60;v+=10)svg+='<path d="M46 '+y(v)+'h785" stroke="#345266"/><text x="5" y="'+(y(v)+6)+'" fill="#b3c7dc">'+v+'</text>'
 for(let u=0;u<12;u++)svg+='<text x="'+(x(u)-12)+'" y="256" fill="#afcddd">'+((u-4)/4)+'</text>'
 for(let u of [j,4])svg+='<path stroke="'+(u===4?'#ffb877':'white')+'" stroke-dasharray="5 4" d="M'+x(u)+' 5v225"/>'
 Object.entries(group).forEach(([k,v],i)=>{
 let col=['#64e5cc','#c9a7ff','#f8ef8a','#ffae74'][i]
 svg+='<polyline fill="none" stroke-width="3" stroke="'+col+'" points="'+v.map((w,u)=>x(u)+','+y(w)).join(' ')+'"/><circle fill="'+col+'" cx="'+x(j)+'" cy="'+y(v[j])+'" r="5"/>'
 point+='<span style="color:'+col+'">'+names[k]+' '+v[j].toFixed(2)+' dB　</span>'})
 $('svg').innerHTML=svg;$('#point').innerHTML=point}
$('#condition').onchange=$('input').oninput=paths;paths()
</script></html>