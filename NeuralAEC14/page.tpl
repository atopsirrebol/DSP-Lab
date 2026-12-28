<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>声音回来了，助手会停下吗？ · Neural AEC 14</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#eaf4fa;background:#081722;font:16px/1.65 system-ui}main{max-width:1100px;margin:auto;padding:36px 4%}b,a,output{color:#67dfc6}small,p{color:#a9c0d1}h1{font-size:clamp(28px,4vw,46px);margin:8px 0}h2{font-size:20px;margin:0 0 10px}section,article{background:#102636;border:1px solid #294152;border-radius:16px;padding:18px;margin:14px 0}nav,#cards{display:flex;gap:10px;flex-wrap:wrap;align-items:center}article{flex:1;min-width:175px;margin-bottom:0}strong{display:block;font:600 26px/1.7 monospace}button,select{font:inherit;border:1px solid #43647c;background:#173448;color:white;border-radius:8px;padding:6px 12px;cursor:pointer}button:hover{border-color:#67dfc6}canvas{width:100%;height:302px;cursor:crosshair}input{width:100%;accent-color:#67dfc6}#events{color:#ffd189}label{display:flex;gap:8px;align-items:center}#flow{padding:14px;background:#081722;border-radius:8px}small{display:block}a{margin-right:14px}
</style><main>
<b>DSP LAB　/　NEURAL AEC　13 → 14</b>
<h1>声音回来了，助手会停下吗？</h1>
<p>Orange Pi 5 Plus　·　XVF3800 线性四麦　·　16 kHz　·　两次 34 秒实录<br>仅展示电平和事件。音箱是唯一计划声源，本页不能衡量真人双讲保留率。</p>
<nav><select id="scene" aria-label="录音"><option value="speech">中文合成语音</option><option value="quiet">低电平噪声</option></select>
<label>能量门限<select id="th"><option>0.012</option><option>0.006</option><option>0.002</option><option selected>0.001</option></select></label>
<label>纵轴<select id="mode"><option>原始 dBFS</option><option>相对各自静音段 dB</option></select></label></nav>
<div id="cards"></div>
<section><h2>01　从播放到拾音</h2><small id="sync"></small>
<canvas aria-label="四条电平曲线和检测点"></canvas>
<input type="range" min="0" max="1598" id="pos" value="1001" aria-label="时间"><nav><button id="play">播放轨迹</button><output id="clock"></output><button id="jump">下个触发点</button></nav>
<p id="numbers"></p><div id="events"></div>
<small>阴影为检测窗，金点为 XMOS 触发。20 ms 一帧，连续 180 ms 确认，静音 600 ms 复位。切换纵轴只改显示，不重算事件。</small><small style="color:#ffbf71">注意　两轮 4–11 秒自研输出量化为 PCM16 后全部为零。零触发不能证明保留了人声。</small></section>
<section><h2>02　改变自研算法的参考电平</h2>
<p id="scale"></p><small>只将送入软件的参考乘以 32，真实音箱音量保持不变。输出更低也可能压掉人声。</small></section>
<section><h2>03　打断后，哪句话留下了？</h2><p>独立的板端合成回放实验。拖动观察播放队列与识别状态。时间取自输入帧计数，不代表端到端延迟。</p><input id="step" type="range" min="0" max="9880" step="20" value="7180" aria-label="对话回放时间"><div id="flow"></div>
<small>模拟输入 → Vosk 中文识别 → 本地指令 → 预合成回答。没有通过音箱二次放音。</small></section>
<a href="https://github.com/atopsirrebol/DSP-Lab/tree/main/NeuralAEC14">实验记录与源码</a><a href="https://github.com/Seeed-Solution/openvoicestream">OpenVoiceStream</a>
</main><script>
const D=DATA14, $=id=>document.getElementById(id), cv=document.querySelector('canvas'), c=cv.getContext('2d')
const keys=['raw','neural','aec3','xmos'], names=['原麦波束','自研 Neural','WebRTC AEC3','XMOS 系统'], colors=['#9aabbc','#61e2c0','#ab9aff','#ffbf71']
let evt=[],timer
function draw(){
 const s=$('scene').value,d=D[s],r=d.rows,t=$('th').value,rel=$('mode').selectedIndex,i=+$('pos').value
 const W=cv.clientWidth,H=302,w=W-58,X=a=>48+a*w/32,Y=v=>rel?16+(36-v)*252/72:16+(-20-v)*252/120
 cv.width=W*2;cv.height=H*2;c.scale(2,2);c.font='12px system-ui'
 c.fillStyle='#17364a';for(const [a,b] of [[4,11],[19,27]])c.fillRect(X(a),16,X(b)-X(a),252)
 $('sync').textContent='首标记采样点 '+d.peaks.join(' / ')+'　·　截取同步脚本 0–32 秒　·　CH0 估计偏移 '+d.lag+' 点（弱相关）'
 for(const v of rel?[36,18,0,-18,-36]:[-20,-50,-80,-110,-140]){
 c.fillStyle='#a9bdca';c.fillText(v,4,Y(v)+4);c.fillStyle='#345063';c.fillRect(48,Y(v),w,1)}
 for(let a=0;a<=32;a+=4){c.fillStyle='#bcd0dd';c.fillText(a,X(a)-6,289)}
 c.save();c.beginPath();c.rect(48,16,w,252);c.clip()
 let vals=[]
 keys.forEach((k,j)=>{let z=r[k],base=rel?z.gap:0;c.strokeStyle=colors[j];c.beginPath()
 z.levels.forEach((v,a)=>c.lineTo(X(a*.02),Y(v-base)));c.stroke()
 vals.push('<span style="color:'+colors[j]+'">'+names[j]+' '+(z.levels[i]-base).toFixed(1)+'</span>')})
 evt=D.gates[s+'-xmos'][t];evt.forEach(a=>{c.fillStyle=colors[3];c.beginPath();c.arc(X(a),24,5,0,7);c.fill()})
 c.fillStyle='#fff';c.fillRect(X(i*.02),16,1,252);c.restore()
 $('cards').innerHTML=keys.slice(1).map((k,j)=>'<article style="border-top:3px solid '+colors[j+1]+'">'+names[j+1]+'<strong>'+D.gates[s+'-'+k][t].length+' 次</strong><small>首段 '+r[k].far+' dBFS<br>静音段 '+r[k].gap+' dBFS</small></article>').join('')
 $('clock').textContent=(i*.02).toFixed(2)+' s';$('numbers').innerHTML=vals.join('　')
 $('events').textContent=evt.length?'XMOS 确认时刻　'+evt.join(' s　')+' s':'三个输出在检测窗内均未触发'
 $('jump').disabled=!evt.length
 $('scale').textContent='原始参考仅有 '+(100*d.active).toFixed(2)+'% 的全程块超过固定能量门限。首段自研输出由 '+r.neural.far+' 变为 '+r.scaled.far+' dBFS，第二段由 '+r.neural.second+' 变为 '+r.scaled.second+' dBFS。'
}
$('pos').max=D.speech.rows.raw.levels.length-1
for(let id of ['scene','mode','th','pos'])$(id).oninput=draw
cv.onclick=e=>{$('pos').value=Math.round((e.offsetX-48)*1600/(cv.clientWidth-58));draw()}
$('play').onclick=()=>{if(timer){clearInterval(timer);timer=null;$('play').textContent='播放轨迹';return}
$('play').textContent='暂停';timer=setInterval(()=>{let p=$('pos');p.value=(+p.value+2)%(+p.max+1);draw()},40)}
$('jump').onclick=()=>{$('pos').value=Math.round(50*(evt.find(v=>v>+$('pos').value*.02+.001)??evt[0]));draw()}
$('step').oninput=()=>{let n=+$('step').value;$('flow').textContent=(n/1000).toFixed(2)+' s　'+(n<5960?'听取「你好，请介绍一下麦克风阵列」':n<7180?'回答进入播放队列，采集继续':n<9880?'BARGED_IN　停止旧回答，保留新输入':'识别「请停下来」，保持静音')}
$('step').oninput();window.onresize=draw;draw()
</script>
