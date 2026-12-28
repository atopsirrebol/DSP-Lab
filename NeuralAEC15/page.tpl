<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Neural AEC 15 · 被舍入的声音</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#071a23;color:#edf7fb;font:16px/1.6 system-ui}main{max-width:1060px;margin:auto;padding:38px 4%}h1{font-size:clamp(30px,5vw,50px);margin:8px 0}h2{font-size:20px}section{padding:18px;background:#102c37;border:1px solid #254756;border-radius:16px;margin-top:20px}small,p{color:#b4cbd3}b,a,output{color:#72ebc3}label{display:inline-block;margin:5px}select,button{padding:9px;background:#163f50;color:white;border:1px solid #41616e;border-radius:8px;font:inherit}input{width:100%;accent-color:#72ebc3}canvas{width:100%;height:250px}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}td,th{padding:8px;text-align:right;border-bottom:1px solid #254756}td:first-child,th:first-child{text-align:left}tr.active{color:#72ebc3;background:#154245}tr[data-k]{cursor:pointer}.scroll{overflow:auto}#stat{font-size:21px;margin:14px 0}em{color:#ffc890;font-style:normal}#bars div{height:12px;background:#72ebc3;border-radius:6px}#bars p{margin-bottom:3px}
</style><main><b>DSP LAB　/　15　 ·　 XVF3800　● ─ ● ─ ● ─ ●　33 mm</b>
<h1>消掉回声，还是消掉了声音？</h1>
<p>线性四麦 · 16 kHz · 每帧 256 点。先看转成 16 位整数之前的信号，再比较写入文件后的零采样比例。</p>
<section><h2>01　实录处理链</h2>
<label>素材 <select id="src"><option value="voice">音箱 · 中文语音</option><option value="noise">音箱 · 噪声</option></select></label>
<label>片段 <select id="win"></select></label>
<label>导出前增益 <select id="gain"><option value="zero">×1</option><option value="z16">×16</option></select></label>
<div id="stat"></div><canvas></canvas><input type="range" id="cursor" min="0" value="100" aria-label="时间"><output id="read"></output>
<p>金线为原麦波束，绿线为所选输出，虚线为当前增益对应的半个量化步长。曲线为 50 ms RMS，表格按逐点舍入计算。点击行切换。</p>
<div class="scroll"><table><thead><tr><th>处理环节</th><th>dBFS</th><th>零采样 %</th><th>整段越界点</th></tr></thead><tbody></tbody></table></div>
<small>硬件输出带有独立增益。×16 只用于软件链的量化实验，不能照搬到音箱或 XMOS。越界点不为零时不应直接应用该增益。</small></section>
<section><h2>02　可计算误差的双讲对照</h2><select id="mix"><option value="double">较强双讲</option><option value="weak">较弱双讲</option><option value="near">单独近端</option></select><div id="bars"></div><p>历史人声叠加到四路真实回声，正前方等量注入。条形为目标与误差功率比，越高越好。纯软件混合不经过 XMOS。该实验与真人现场测量分开。</p></section>
<section><h2>03　现场打断</h2><p>无人说话对照 · 50 秒，800000 帧。两个检测窗口均未误停，播放序列与计划一致。</p><div id="cuts"></div></section><p><a href="https://github.com/atopsirrebol/DSP-Lab/tree/main/NeuralAEC15">查看实验代码和方法</a></p></main>
<script>
const D=DATA15,$=id=>document.getElementById(id),cv=document.querySelector('canvas'),ctx=cv.getContext('2d'),names={raw:'原麦波束',base:'原滤波器',old:'原神经输出',linear:'缩放后滤波器',scaled:'缩放后神经输出',floor:'固定残差混合',safe:'新版本',aec3:'WebRTC AEC3',xmos:'XMOS 系统'},wn={far:'远端',near:'近端',double:'双讲',gap:'空档',second:'第二段'}
let key='safe',d
function scene(){d=D[$('src').value];$('win').innerHTML=Object.entries(d.windows).map(([k,v])=>'<option value="'+k+'">'+wn[k]+' '+v.join('–')+' s</option>').join('');$('cursor').max=d.rows.raw.level.length-1;change()}
function change(){$('cursor').value=d.windows[$('win').value][0]*20;draw()}
function draw(){
 const gain=$('gain').value,w=$('win').value,r=d.rows,span=d.windows[w],v=r[key][w],W=cv.clientWidth,Y=a=>12+(-15-a)*1.55,X=i=>45+(W-60)*i/r.raw.level.length
 $('stat').innerHTML=names[key]+'　<b>'+v.db+' dBFS</b>　量化后 <em>'+v[gain]+'% 为零</em>'
 cv.width=W*2;cv.height=500;ctx.scale(2,2);ctx.fillStyle='#1c4051';ctx.fillRect(X(span[0]*20),12,X(span[1]*20)-X(span[0]*20),210)
 for(let a of [-20,-50,-80,-110,-140]){ctx.fillStyle='#c4d7dd';ctx.fillText(a,6,Y(a));ctx.fillStyle='#315364';ctx.fillRect(44,Y(a),W-59,1)}
 ctx.strokeStyle='#eee';ctx.setLineDash([5,6]);ctx.beginPath();let y=Y(gain=='zero'?-96.33:-120.41);ctx.moveTo(45,y);ctx.lineTo(W-15,y);ctx.stroke();ctx.setLineDash([])
 for(let k of ['raw',key]){ctx.beginPath();ctx.strokeStyle=k=='raw'?'#ffc890':'#72ebc3';r[k].level.forEach((z,i)=>ctx.lineTo(X(i),Y(z)));ctx.stroke()}
 let i=+$('cursor').value;ctx.fillStyle='#fff';ctx.fillRect(X(i),10,1,215)
 for(let s=0;s<r.raw.level.length/20;s+=5)ctx.fillText(s+'s',X(s*20)-5,242)
 $('read').textContent=(i/20).toFixed(2)+' 秒　原麦 '+r.raw.level[i]+'　所选 '+r[key].level[i]+' dBFS'
 document.querySelector('tbody').innerHTML=Object.keys(names).map(k=>'<tr data-k="'+k+'" class="'+(key==k?'active':'')+'"><td>'+names[k]+'</td><td>'+r[k][w].db+'</td><td>'+r[k][w][gain]+'</td><td>'+(gain=='z16'?r[k].clip16:'—')+'</td></tr>').join('')
}
document.querySelector('tbody').onclick=e=>{key=e.target.closest('tr').dataset.k;draw()}
function mix(){let k=$('mix').value;$('bars').innerHTML=Object.entries(D.mix).map(([m,v])=>'<p>'+names[m]+'　'+v[k][0]+' dB　·　幅度偏差 '+v[k][2]+' dB</p><div style="width:'+Math.max(.5,Math.min(100,v[k][0]*2))+'%"></div>').join('')}
$('src').onchange=scene;$('win').onchange=change;$('gain').onchange=$('cursor').oninput=window.onresize=draw;$('mix').onchange=mix
if(D.live){$('src').add(new Option('现场 · 真人','live'));$('cuts').innerHTML=D.live.meta.events.map(e=>'<p>起点 '+(e.first/16000).toFixed(3)+' s → 软件确认 '+(e.decision/16000).toFixed(3)+' s → 预计停声 <b>'+e.estimate_ms+' ms</b></p>').join('')+'<small>实测原麦起点到判定为 60 ms。停声按已送帧位置及同步标记推算，未用独立测量麦克风验证。</small>'}else $('cuts').textContent='本轮没有开口和切断事件，真人打断延迟不可计算。'
if(D.live&&!D.live.meta.events.length)$('cuts').textContent='本轮没有满足连续门限的打断事件。';scene();mix()
</script>
