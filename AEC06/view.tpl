<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>追上两只时钟 · AEC 06</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#09141e;color:#e8f0f4;font:15px/1.6 system-ui,"Microsoft YaHei",sans-serif}main{max-width:1100px;margin:auto;padding:24px 4vw}header,.row,.controls,nav{display:flex;align-items:center;flex-wrap:wrap;gap:10px}header{justify-content:space-between;color:#8ddfcf;letter-spacing:2px;font:13px monospace}h1{font-size:clamp(26px,4vw,39px);letter-spacing:-1px;margin:12px 0}h2{font-size:16px;margin:0}p,small,label{color:#a6bcc8}button,select{background:#182b3c;color:#eaf4ff;border:1px solid #365063;border-radius:8px;padding:9px;font:inherit;cursor:pointer;max-width:100%}button:hover,select:focus{border-color:#61dfc8}#play{background:#75dfc9;color:#071822;font-weight:700}section{margin-top:14px;border:1px solid #263c4b;border-radius:14px;background:#0e1d2b;padding:16px}.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:14px 0}.cards div{border-left:2px solid #32576a;padding-left:12px}.cards strong{display:block;font:600 23px/1.5 monospace}.mint{color:#73e2cb}.orange{color:#ffab7d}canvas{display:block;width:100%;height:214px;touch-action:pan-y;cursor:crosshair}.controls input{flex:1;min-width:120px;accent-color:#75dfc9}output{font-family:monospace;font-size:17px}#note{margin:8px 0 0}audio{max-width:100%;height:38px}#legend{font-size:13px}#listen[hidden]{display:none}a{color:#73e2cb}@media(max-width:600px){main{padding:16px 12px}.cards{grid-template-columns:1fr 1fr}section{padding:10px}button,select{font-size:14px}canvas{height:190px}}
</style>
<main><header><span>DSP LAB　/　AEC 06</span><span>16 kHz　·　MONO</span></header>
<h1>追上两只时钟</h1>
<nav><select id="scene" aria-label="实验场景"></select><select id="method" aria-label="对照算法"></select><button id="focus">看关键片段</button></nav>
<p id="note"></p>
<div class="cards"><div><small>A7 总延迟 / ms</small><strong id="delay" class="mint"></strong></div><div><small>拟合斜率 / ppm</small><strong id="ppm"></strong></div><div><small>AEC3 目标 / 块</small><strong id="blocks"></strong></div><div><small>漂移标志 · W0</small><strong id="flag"></strong></div></div>
<section><div class="row"><h2>总延迟 · ms</h2><span class="mint">━ A7</span><span id="against" class="orange"></span><small id="legend"></small></div>
<canvas id="lag" aria-label="总延迟曲线"></canvas>
<div class="row"><h2>64 ms 输入输出衰减 · dB</h2><span class="mint">━ A7 线性</span><span class="orange" id="other"></span><small>双讲时高衰减也可能误压近端</small></div>
<canvas id="energy" aria-label="衰减曲线"></canvas>
<div class="controls"><button id="play">播放轨迹</button><input aria-label="实验时间" id="time" type="range" min="0" max="249" value="130"><output id="clock"></output><select aria-label="回放速度" id="speed"><option value=".25">¼ ×</option><option value="1" selected>1 ×</option><option value="2">2 ×</option></select></div>
</section>
<section id="listen" hidden><h2>独立试听 · 合成双讲 6–11 s</h2><p>有色噪声，建议低音量。试听与上方时间轴独立。</p><div class="row"><select id="track" aria-label="试听"><option value="d">麦克风</option><option value="s">近端目标</option><option value="a1">A1</option><option value="a7">A7</option><option value="a7q6">A7 + Q6</option><option value="w0">W0</option></select><audio id="audio" controls></audio></div></section>
<p>点击或拖动曲线定位。每个点代表一个 64 ms 区间的末尾。灰点为通过强度门限的候选峰，超出纵轴的离群点不显示。估计器在块末更新，下一块生效。W0 目标已扣除余量并量化，不能直接等同于声学总延迟。录音组仅含数值，原样组展示前 16 秒。</p>
<a href="https://github.com/atopsirrebol/DSP-Lab/tree/main/AEC06">阅读推导与实验记录 ↗</a></main>
<script>
const db=__DATA__, $=id=>document.getElementById(id),sc=$('scene'),sel=$('method'),slider=$('time'),audio=$('audio')
const names={jump:'8 秒处 60 → 110 ms',p300:'+300 ppm',n300:'−300 ppm',fixed80:'固定 80 ms',fixed300:'固定 300 ms',p50:'+50 ppm',p500:'+500 ppm',gap:'参考中断 60 ms',jitter:'每半秒随机跳变',original:'原样 · 无附加扰动'}
const methods={a1:'首次锁定',a2:'整点重锁',a3:'逐帧取整',a4:'短窗回归',a5:'小斜率归零',a6:'排除边界',a0:'不对齐',a7q6:'对齐 + Q6',a0q6:'不对齐 + Q6',w0:'AEC3 完整输出',w1:'单位增益',w8:'不执行对齐',w16:'切断漂移标志',w17:'取消迟滞',w18:'取消余量',w19:'强制漂移标志'}
for(let k in db)sc.add(new Option((k.includes('_')?'合成 · ':'录音 · ')+names[k.split('_')[0]],k))
for(let k in methods)sel.add(new Option(k.toUpperCase()+' · '+methods[k],k))
let zoom=false,lo=0,hi=249,playing=false,start=0,raf
function stop(){playing=false;cancelAnimationFrame(raf);$('play').textContent='播放轨迹'}
function scale(){
 stop();let center=sc.value==='fixed80'?222:124
 lo=zoom?center-14:0;hi=zoom?Math.min(249,center+14):249
 slider.min=lo;slider.max=hi;slider.value=center+1;$('focus').textContent=zoom?'全程 16 秒':'看关键片段';draw()
}
function plot(id,one,two,truth,raw){
 let el=$(id),w=el.clientWidth,h=el.clientHeight,z=devicePixelRatio||1
 el.width=w*z;el.height=h*z;let ctx=el.getContext('2d');ctx.scale(z,z)
 const vals=[one,two,truth].filter(Boolean).flatMap(v=>v.slice(lo,hi+1)).filter(v=>v!=null)
 let min=Math.min(...vals),max=Math.max(...vals),pad=Math.max(id==='lag'?.35:3,(max-min)*.1)
 min-=pad;max+=pad
 let X=i=>50+(w-65)*(i-lo)/(hi-lo),Y=v=>12+(h-42)*(max-v)/(max-min)
 function line(x,y,u,v,col){ctx.strokeStyle=col;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,v);ctx.stroke()}
 ctx.font='12px monospace';ctx.fillStyle='#a4bac9'
 for(let j=0;j<5;j++){let v=min+(max-min)*j/4;line(50,Y(v),w-15,Y(v),'#273c4d');ctx.fillText(v.toFixed(max-min<10?1:0),3,Y(v)+4)}
 for(let j=0;j<=4;j++){let i=lo+(hi-lo)*j/4;ctx.fillText(((i+1)*.064).toFixed(zoom?2:1)+'s',X(i)-22,h-6)}
 if(raw){ctx.fillStyle='#92a8c1';raw.forEach((v,i)=>{if(i>=lo&&i<=hi&&v!=null&&v>=min&&v<=max)ctx.fillRect(X(i)-1,Y(v)-2,3,4)})}
 for(let [v,color] of [[two,'#ffa474'],[one,'#66e2c7'],[truth,'#f4edbe']]){
 if(!v)continue;ctx.lineWidth=v===truth?1:2;ctx.setLineDash(v===truth?[4,5]:[])
 for(let i=lo+1;i<=hi;i++)if(v[i]!=null&&v[i-1]!=null)line(X(i-1),Y(v[i-1]),X(i),Y(v[i]),color)}
 ctx.setLineDash([]);ctx.lineWidth=1;let i=+slider.value;line(X(i),10,X(i),h-27,'white')
 ctx.fillStyle='#e3eef5';let t=[one,two].filter(Boolean).map(v=>v[i]==null?'—':v[i].toFixed(2)).join(' / ')
 let x=Math.max(48,w-ctx.measureText(t).width-24);ctx.fillStyle='#09141edf';ctx.fillRect(x-5,0,w-x,19);ctx.fillStyle='white';ctx.fillText(t,x,14)
}
const ms=v=>v?.map(n=>n==null?null:n/16)
function draw(){
 let o=db[sc.value],a=o.curves.a7,b=o.curves[sel.value],i=+slider.value
 $('clock').textContent=((i+1)*.064).toFixed(3)+' s'
 $('delay').textContent=a.lag[i]>0?(a.lag[i]/16).toFixed(2):'—'
 $('ppm').textContent=a.lag[i]>0?a.ppm[i].toFixed(1):'—'
 $('blocks').textContent=o.web[i][0]<0?'—':o.web[i][0];$('flag').textContent=o.web[i][1]?'触发':'未触发'
 $('other').textContent='━ '+sel.value.toUpperCase();$('against').textContent=b.lag?$('other').textContent:''
 $('legend').textContent='∙ 候选峰 '+(o.truth?'┄ 真值':'')+(b.lag?'':'　此项仅对比下图')
 plot('lag',ms(a.lag),ms(b.lag),ms(o.truth),ms(o.raw));plot('energy',a.db,b.db)
}
function listen(){let t=audio.currentTime;audio.pause();audio.src='data:audio/wav;base64,'+db[sc.value].audio[$('track').value];audio.currentTime=Math.min(t,4.99)}
function reset(){
 let name=sc.value.split('_')[0],syn=!!db[sc.value].truth
 sel.value=({fixed80:'a2',jump:'a1',original:'w0',fixed300:'a0',gap:'a2',jitter:'a2'})[name]||'a3'
 $('note').textContent=({fixed80:'放大到 14.34 秒，观察 A2 被零延迟假峰带走。',jump:'在第 8 秒追加 50 ms。观察首次锁定和持续跟踪的分岔。',original:'原录音的相关峰约在 33 点。这里只观察，不给它指定延迟真值。',jitter:'部分跳变间隔比重新收敛所需时间还短。',gap:'8 秒时参考信号缺失 60 ms，麦克风仍然收到回声。',fixed300:'额外延迟已远超 512 点滤波器的覆盖范围。'})[name]||'观察逐点跳动的取整结果与持续调整的分数读指针。'
 audio.pause();audio.removeAttribute('src');audio.load();$('listen').hidden=!syn;if(syn)listen();zoom=false;scale()
}
function frame(now){if(!playing)return;slider.value=lo+Math.floor((now-start)*Number($('speed').value)/64);draw();if(+slider.value>=hi)stop();else raf=requestAnimationFrame(frame)}
$('play').onclick=()=>{if(playing)return stop();playing=true;if(+slider.value>=hi)slider.value=lo;start=performance.now()-(slider.value-lo)*64/Number($('speed').value);$('play').textContent='暂停';raf=requestAnimationFrame(frame)}
for(let el of [$('lag'),$('energy')]){let locate=e=>{stop();slider.value=lo+Math.round((hi-lo)*(e.clientX-el.getBoundingClientRect().left-50)/(el.clientWidth-65));draw()};el.onpointerdown=locate;el.onpointermove=e=>{if(e.buttons)locate(e)}}
slider.oninput=()=>{stop();draw()};$('track').onchange=listen;$('speed').onchange=stop;$('focus').onclick=()=>{zoom=!zoom;scale()};sc.onchange=reset;sel.onchange=draw;window.onresize=draw;audio.volume=.12;reset()
</script></html>
