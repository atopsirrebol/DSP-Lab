<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DSP Lab · 08 回声路径诊断</title>
<style>
body{background:#091720;color:#edf8fa;font:16px/1.65 system-ui,sans-serif;margin:4% auto;width:min(95%,1000px)}h1{font-size:clamp(24px,4vw,38px);margin:8px 0}h2{font-size:21px}small,b{color:#7fe4c5}section{background:#102632;border:1px solid #233e49;border-radius:16px;padding:1.3em;margin:20px 0}p,footer{color:#adc3cd;font-size:14px}select,button{font:inherit;color:white;border:1px solid #426273;background:#163847;border-radius:9px;padding:6px;margin:3px}input{accent-color:#73dabe;width:100%}svg{width:100%;display:block;margin-top:10px}.row{display:grid;grid-template-columns:31% 1fr 72px;align-items:center;gap:8px;margin:9px 0;font-size:14px}.row i{background:#70dabc;height:12px;border-radius:5px}.row b{text-align:right}a{color:#77dec6}
</style>
<small>DSP LAB　/　NEURAL AEC　08</small><h1>22.50 dB 的差距，究竟在哪？</h1>
<p>同一段双路录音 · 16 kHz · 页面只含汇总指标和诊断曲线。所有控件切换已测数据，不在浏览器内重新训练。</p>
<section><h2>01　先选一段，再比较衰减</h2>
<select id="window"><option value="held">10–16 s · 留出段</option><option value="validation">8–10 s · 验证段</option><option value="legacy">3–16 s · 上期口径</option></select>
<select id="scale"><option>0.2</option><option>0.35</option><option>0.5</option></select>
<select id="res"><option value="old">旧权重</option><option value="mix">长路径增强</option><option value="control">等步数续训</option></select>
<div id="bars"></div><div id="counts"></div><p>绿色为无需预先标定的链路，橙色为用 0–8 s 拟合的固定路径。3–16 s 包含拟合区间。固定路径仅适合房间和设备位置稳定的情况。</p></section>
<section><h2>02　直达峰和尾部是两回事</h2><div id="fit"></div><svg id="energy" viewBox="0 0 900 180"></svg>
<input id="length" type="range" aria-label="路径长度" min="0" max="4" value="3"><div id="path"></div>
<p>每根柱表示 1 ms 内的系数能量，纵轴为相对最强分组的 dB。拖动滑块选择实际拟合的线性 FIR 长度。只取 64 ms 时，加入二次、三次分支会发生什么？</p><div id="nl"></div></section>
<section><h2>03　峰值在跳，时钟也在漂吗？</h2>
<svg id="lag" viewBox="0 0 900 220"></svg><input aria-label="时间" id="time" type="range" min="0" max="94" value="10"><div id="cursor"></div>
<p>橙色为普通相关，绿色为 GCC-PHAT。每窗 1 秒，步长 0.5 秒，纵轴截到 80 样点。播放很弱时不能据此估计设备时钟。前 33 个窗的亚采样峰斜率折算为 −0.024 ppm，仅作诊断。</p></section>
<section><h2>04　远端安静了，近端还在吗？</h2>
<select id="ser"><option value="all">全部 20 段半合成</option><option>-10</option><option>-5</option><option>0</option><option>5</option><option>10</option></select>
<select id="measure"><option value="dt">双讲 SNR</option><option value="far">目标为零时的衰减</option></select><div id="remix"></div><p>选择信回比（dB）观察取舍。每组 4 条近端语音，底层都是同一段真实回声，不能代表 20 台设备。</p></section>
<footer>DSP Lab · <a href="https://github.com/atopsirrebol/DSP-Lab/tree/main/NeuralAEC08">方法与复现</a></footer>
<script>
const D=PAYLOAD,$=id=>document.getElementById(id),fmt=x=>(+x).toFixed(2),mean=a=>a.reduce((s,x)=>s+Number(x),0)/a.length
function bars(id,entries){
 let max=Math.max(...entries.map(a=>Math.abs(a[1])),1)
 $(id).innerHTML=entries.map(([k,v,cal])=>'<div class="row"><span>'+k+'</span><i style="width:'+100*Math.abs(v)/max+'%;background:'+(cal?'#f9b974':'#70dabc')+'"></i><b>'+fmt(v)+' dB</b></div>').join('')
}
function render(){
 let w=$('window').value,real=k=>D.real.find(r=>r.method===k)[w],row=D.blind.find(r=>r.mode==='Recovery'&&r.scale===$('scale').value&&r.res===$('res').value)
 bars('bars',[['手记 07',real('v7')],['新恢复策略',row[w]],['WebRTC AEC3',real('aec3')],['固定 FIR',real('room'),1],['FIR + 增强 RES',real('room_res'),1]])
 $('counts').textContent='新策略全段重置 '+row.resets+' 次，近端变化 '+fmt(row.diff_dbfs)+' dBFS。AEC3 衰减减去新策略为 '+fmt(real('aec3')-row[w])+' dB。'
 let fit=D.fit[+$('length').value],n=fit.taps/16,m=Math.max(...D.energy.map(r=>+r.energy_pct))
 $('energy').innerHTML=D.energy.map((r,j)=>{let h=Math.max(1,155+2*10*Math.log10(r.energy_pct/m));return '<rect fill="'+(j<n?'#75ddbf':'#426273')+'" width="3" x="'+3.5*j+'" height="'+h+'" y="'+(155-h)+'"/>'}).join('')+'<text x="4" y="177" fill="white">0 ms</text><text x="815" y="177" fill="white">256 ms</text>'
 $('path').textContent=n+' ms · '+fit.taps+' 抽头 · 留出衰减 '+fmt(fit.held)+' dB'
 bars('nl',D.fit.filter(r=>r.taps==='1024').map(r=>[r.order+' 阶',r.held]))
 let j=+$('time').value,r=D.delay[j],x=i=>24+i*9.1,y=v=>190-2.2*Math.min(80,+v)
 $('lag').innerHTML=[['corr_lag','#f9b974'],['phat_lag','#70dabc']].map(([k,c])=>'<polyline stroke="'+c+'" stroke-width="2.5" fill="none" points="'+D.delay.map((v,i)=>x(i)+','+y(v[k])).join(' ')+'"/>').join('')+'<path stroke="white" d="M'+x(j)+' 5v190"/><text x="12" y="215" fill="white">0.5 s</text><text x="825" y="215" fill="white">47.5 s</text>'
 $('cursor').textContent=r.time+' s · 参考 '+fmt(r.x_db)+' dBFS · 普通相关 '+r.corr_lag+' 点 · PHAT '+fmt(r.fractional)+' 点'
 let s=$('ser').value
 bars('remix',Object.entries({fir:'FIR',old:'FIR + 旧模型',control:'FIR + 续训',mix:'FIR + 增强',preserve:'增强 + 保护'}).map(([k,title])=>[title,mean(D.remix.filter(r=>r.method===k&&r.id!=='archive'&&(s==='all'||r.ser===s)).map(r=>r[$('measure').value]))]))
}
document.oninput=render;render()
</script></html>