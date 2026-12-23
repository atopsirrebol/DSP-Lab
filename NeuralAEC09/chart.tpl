<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>前景和背景 · 双滤波器</title><style>
body{background:#0a1724;color:#effaff;font:16px/1.5 system-ui;margin:3% auto;width:min(94%,960px)}small,b{color:#67ead0}h1{font-size:clamp(22px,4vw,36px)}section{background:#112639;padding:18px;border-radius:18px;margin:14px 0}
select,button{border:1px solid #41637b;color:white;background:#173248;padding:9px;border-radius:8px;margin:3px}button[aria-pressed=true]{background:#7de5ce;color:#102334}
.row{display:grid;grid-template-columns:26% 1fr 64px;gap:9px;align-items:center;margin:10px 0;font-size:14px}.bar{height:12px;border-radius:8px;background:#71e2c6}p,footer{color:#b2c8dd;font-size:14px}audio,canvas{display:block;width:100%;margin:12px 0}canvas{height:126px;cursor:crosshair}a{color:#8cf0d7}</style>
<small>DSP LAB　 /　 NEURAL AEC　09</small><h1>什么时候该换掉前景滤波器？</h1>
<section><h2>真实录音 · 逐块状态</h2>
<p>绿色为前景残差，橙色为背景残差，紫色阴影表示暂停更新。曲线显示光标附近约 4 秒，纵轴 −100 到 0 dBFS。仅展示统计量。</p>
<svg id="timeline" viewBox="0 0 860 230" style="width:100%"></svg>
<input id="clock" type="range" min="0" value="210" aria-label="录音时刻" style="width:100%">
<button id="promote">下一次前景替换</button><button id="rollback">下一次背景回滚</button><div id="event"></div>
</section><section><select id="group"><option value="all">全部 80 段</option><option value="test">常规 50 段</option><option value="stress">压力 30 段</option></select>
<select id="metric"><option>双讲 SNR</option><option>远端衰减</option><option>近端 SNR</option></select><div id="bars"></div><p>单位 dB，逐段均值。负值用红色表示，柱长为绝对值。候选延迟只用于检测相干性。</p></section>
<section><select id="sample"></select><p id="note"></p><div id="tracks"></div><canvas width="960" height="150"></canvas><div id="prob"></div><audio controls></audio><p>点击波形跳转。选例为各组完整级联 相对 AEC3 双讲优势最大与最小的样本。按钮显示本段双讲 SNR，音量未单独归一化，试听前请调低音量。</p></section>
<section><h2>3 秒时切换回声路径</h2><select id="condition"><option value="d0_jump1">线性 · 切换</option><option value="d0_jump0">线性 · 不变</option><option value="d1.8_jump1">强失真 · 切换</option><option value="d1.8_jump0">强失真 · 不变</option></select>
<svg viewBox="0 0 850 270" style="width:100%"></svg><input aria-label="相对时间" type="range" min="0" max="11" value="4" style="width:100%"><div id="point"></div><p>远端单讲，12 段均值。每个点是 250 ms 窗口的衰减，横轴为窗口起点相对 3 秒的时间。橙色虚线为计划切换时刻。</p></section><footer>朗读来源 <a href="https://www.openslr.org/31/">Mini LibriSpeech</a> · Vassil Panayotov 等 · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · 经裁剪、合成回声、混合及算法处理。</footer>
<script>
const data=PAYLOAD,$=q=>document.querySelector(q),names={single:'单滤波',short:'64 ms',flat:'等权分区',constant:'固定步长',open:'关闭双讲冻结',dual:'双滤波',fixed:'双滤波 + RES',auto:'双滤波 + 归一化 RES',protect:'强保护',lagged:'多延迟双滤波',lag_res:'多延迟 + RES',lag_auto:'多延迟 + 归一化 RES',trust:'多延迟 + 输出保护',safe_fixed:'输出保护 + RES',safe:'完整级联',aec3:'WebRTC AEC3',mic:'麦克风',target:'近端目标'}
function chart(){let j=$('#metric').selectedIndex,items=Object.entries(data.groups[$('#group').value]),max=Math.max(...items.map(([k,v])=>Math.abs(v[j])))
$('#bars').innerHTML=items.map(([k,v])=>'<div class="row"><span>'+names[k]+'</span><div class="bar" style="width:'+Math.abs(v[j])*100/max+'%;background:'+(v[j]<0?'#fe848c':k==='aec3'?'#ffbf74':'')+'"></div><b>'+v[j].toFixed(2)+'</b></div>').join('')}
$('#group').onchange=$('#metric').onchange=chart;chart()
let sel=$('#sample'),a=$('audio'),c=$('canvas'),ctx=c.getContext('2d'),current='safe',peaks=[]
data.clips.forEach((d,i)=>sel.add(new Option((i<2?'常规':'压力')+' · '+d.id+'　差值 '+d.delta+' dB',i)))
function draw(){ctx.fillStyle='#081723';ctx.fillRect(0,0,960,150);peaks.forEach((v,i)=>{ctx.fillStyle=i<a.currentTime*160?'#ffbf74':'#68e2cb';ctx.fillRect(i,75-v,1,2*v+1)})
}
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
 let group=data.paths[$('#condition').value],j=+$('input:not(#clock)').value,x=i=>54+i*68,y=v=>180-v*2.6
 let svg='',point='<b>'+((j-4)/4)+' s　</b>'
 for(let v=-10;v<=60;v+=10)svg+='<path d="M46 '+y(v)+'h785" stroke="#345266"/><text x="5" y="'+(y(v)+6)+'" fill="#b3c7dc">'+v+'</text>'
 for(let u=0;u<12;u++)svg+='<text x="'+(x(u)-12)+'" y="256" fill="#afcddd">'+((u-4)/4)+'</text>'
 for(let u of [j,4])svg+='<path stroke="'+(u===4?'#ffb877':'white')+'" stroke-dasharray="5 4" d="M'+x(u)+' 5v225"/>'
 Object.entries(group).forEach(([k,v],i)=>{
 let col=['#8bbadf','#c9a7ff','#f8ef8a','#ff88af','#eee','#64e5cc','#ffae74'][i]
 svg+='<polyline fill="none" stroke-width="3" stroke="'+col+'" points="'+v.map((w,u)=>x(u)+','+y(w)).join(' ')+'"/><circle fill="'+col+'" cx="'+x(j)+'" cy="'+y(v[j])+'" r="5"/>'
 point+='<span style="color:'+col+'">'+names[k]+' '+v[j].toFixed(2)+' dB　</span>'})
 $('svg:not(#timeline)').innerHTML=svg;$('#point').innerHTML=point}
$('#condition').onchange=$('input:not(#clock)').oninput=paths;paths()
const slider=$('#clock'),trace=data.trace
slider.max=trace.length-1
function inspect(){
let j=+slider.value,r=trace[j],start=Math.max(0,Math.min(j-125,trace.length-251)),view=trace.slice(start,start+251),x=i=>30+i*3.2,y=v=>10+Math.min(100,-v)*1.9
let svg=view.map((r,i)=>r.held==='1'?'<rect fill="#362e54" x="'+x(i)+'" width="3.3" height="202"/>':'').join('')
for(let [key,col] of [['bg_db','#ffae74'],['fg_db','#64e5cc']])svg+='<polyline fill="none" stroke-width="2" stroke="'+col+'" points="'+view.map((r,i)=>x(i)+','+y(r[key])).join(' ')+'"/>'
svg+='<path stroke="white" d="M'+x(j-start)+' 0v205"/><text fill="white" x="26" y="224">'+view[0].time+' s</text><text fill="white" x="762" y="224">'+view[250].time+' s</text>'
$('#timeline').innerHTML=svg
$('#event').textContent=r.time+' s　'+({promote:'前景替换',rollback:'背景回滚'}[r.event]||(r.held==='1'?'暂停更新':'正常学习'))+'　相干度 '+r.coherence+'　步长 '+r.mu+'　前景 '+r.fg_db+' / 背景 '+r.bg_db+' dBFS'}
slider.oninput=inspect;inspect()
for(let key of ['promote','rollback'])$('#'+key).onclick=()=>{let i=trace.findIndex((r,i)=>i>+slider.value&&r.event===key);slider.value=i<0?trace.findIndex(r=>r.event===key):i;inspect()}
</script></html>