<!DOCTYPE html><html lang="zh-CN"><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>双讲时，消失的是谁？ · DSP Lab 17</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f4ed;color:#142f36;font:16px/1.65 system-ui,sans-serif}main,header>div{max-width:1080px;margin:auto;padding:32px 22px}header{background:#0d343b;color:#fff}header p{color:#c1ddda}h1{font-size:clamp(30px,5vw,54px);margin:26px 0 5px}h2{margin:3px 0;font-size:25px}p{margin:10px 0 16px}small,nav{letter-spacing:1px;font-weight:bold;color:#177369}nav{display:flex;justify-content:space-between;color:#84e1c7}section{border:1px solid #dfe4db;border-radius:16px;background:white;padding:clamp(14px,3vw,28px);margin-bottom:22px}button{background:#edf3ef;border:0;border-radius:7px;padding:8px 13px;margin:3px;font:inherit;color:inherit;cursor:pointer}button.on,button:hover{background:#155950;color:white}a{color:inherit}.overflow{overflow:auto}table{width:100%;min-width:490px;border-collapse:collapse;text-align:right;font-variant-numeric:tabular-nums}th,td{padding:8px 4px;border-bottom:1px solid #e6ede8}td:first-child,th:first-child{text-align:left;font-weight:650}th{font-size:14px;color:#566}svg{width:100%}input{accent-color:#0e7268}input[type=range]{width:100%}.note{padding:14px;background:#edf6f2;border-left:4px solid #0c7867;margin:14px 0}label{display:inline-block;margin-right:16px;cursor:pointer}.bar{height:18px;display:flex;overflow:hidden;border-radius:4px;margin:5px 0 12px}.bar i{display:block}summary{cursor:pointer;font-weight:bold}.tag{display:inline-block;border-radius:5px;color:white;padding:2px 7px;font-size:14px}#tip{font-variant-numeric:tabular-nums} @media(max-width:600px){main{padding:12px}body{font-size:14px}button{padding:8px}h2{font-size:21px}nav{letter-spacing:0}}
</style>
<header><div><nav>DSP LAB　 /　 NEURAL AEC　 17 <a href="#study">学习路线 ↓</a></nav><h1>双讲时，消失的是谁？</h1><p>Fixed-02　/　线性四麦 × RK3588　/　单次实录与四档可控混合</p>先看真人说话时的输出，再拆开同一段混合信号，看看人声、回声和失真各占多少。</div></header>
<main><section><small>01　现场录音　·　12 秒</small><h2>输出变轻了，能说明什么？</h2>
<div id=scene></div><p id=lines></p><div id=chart></div><input id=t type=range min=0 max=119 value=53 aria-label="观测时间"><div id=tip></div>
<label><input id=cal type=checkbox checked> XMOS 减去 44.18 dB 人声增益</label>
<p>图中浅色带为 3–9 秒。每点 100 ms，曲线保留各自时间轴。XMOS 增益随时段变化，折算仅用于显示。</p>
<div class=overflow id=real></div><div id=insight class=note></div>
<details><summary>错位对照如何读？</summary>用 +6 dB 纯回声的四麦均值作模板，按同步标记对齐其他片段。对齐后的绝对相关与循环错位 0.25 到 5.75 秒、间隔 25 ms 的绝对相关第 95 百分位比较。相关低可能是人声掩盖或相位变化，不能推出无回声。XMOS 补偿单独人声估计的 872 样本偏移，表中电平仍按原窗口。模板与自身相关为 1。</details></section>
<section><small>02　可控混合　·　实录重组</small><h2>调节近端人声和回声的比例</h2><p>固定音箱 +6 dB 的回声，把单独人声按比例叠加到四麦。SER 越高，人声相对越强。此处可计算已知目标误差，板载硬件没有离线结果。</p>
<div id=ser></div><p><label><input type=checkbox id=ab checked> 展开源码消融</label></p><div id=mix class=overflow></div>
<p>人声投影越接近 0 dB 越好，回声投影越负表示同相残留越小。目标误差比越大越好，包含音量损失和失真。</p>
<h2>误差从哪里来？</h2><p><span class=tag style="background:#ba501d">人声增益偏差</span> <span class=tag style="background:#415ca0">回声投影</span> <span class=tag style="background:#117568">正交余项</span></p><div id=bars></div>
<p>条形显示各算法自身误差的构成，三项正功率重新归一化。带符号交叉项另列。余项可能同时包含失真、噪声及未被模板解释的回声。</p><div id=delta class=note></div>
<details><summary>三个开关改变了什么？</summary><p>NKF 先验只把当前帧的回声估计换成更新前的预测。AEC3 的 G=1 把抑制滤波器前的增益数组置一；R²×¼ 在残余估计后把两份功率谱乘 0.25。每次只改一个开关。</p></details></section>
<section id=study><small>03　学习路径　·　六个模块</small><h2>从回声路径到硬件验证</h2><div id=chapters></div><div id=chapter class=note></div><p><a href="https://github.com/atopsirrebol/DSP-Lab/blob/main/AEC-GUIDE.md">查看完整知识点、实验与待补项目 ↗</a>　<a href="https://github.com/atopsirrebol/DSP-Lab/tree/main/NeuralAEC17">数学推导与复现代码 ↗</a></p></section></main>
<script>
const d=__DATA__,g=id=>document.getElementById(id)
const names={raw:'四麦均值',nkf:'NKF-AEC',prior:'NKF 先验',aec3:'AEC3',unity:'AEC3 G=1',quarter:'AEC3 R²×¼',xmos:'XMOS'}
const scenes={ambient:'底噪',echo0:'回声 0',echo3:'回声 +3',echo6:'回声 +6',near:'单独人声',double:'真人双讲'}
const color={raw:'#677683',nkf:'#007969',aec3:'#4358bf',xmos:'#bf4f14'},K=Object.keys(color)
let scene='double',ser=0,off=new Set()
function choices(id,items,active,fn){g(id).replaceChildren(...items.map(([k,v])=>{let b=document.createElement('button');b.textContent=v;b.className=k===active?'on':'';b.onclick=()=>fn(k);return b}))}
function table(id,head,rows){g(id).innerHTML='<table>'+[head,...rows].map((r,i)=>'<tr>'+r.map(x=>i?'<td>'+x+'</td>':'<th>'+x+'</th>').join('')+'</tr>').join('')+'</table>'}
function render(){
const r=d.real[scene],show=K.filter(k=>!off.has(k)),v=(k,a)=>a-(k==='xmos'&&g('cal').checked?44.18:0),i=+g('t').value
choices('scene',Object.entries(scenes),scene,k=>{scene=k;render()})
let a='<svg viewBox="0 0 870 308" role="img" aria-label="输出电平 dBFS"><rect x="250" y="18" width="400" height="254" fill="#eaf5ef"/>'
for(let n=0;n<=120;n+=20)a+='<text x="3" y="'+(23+n*2)+'">'+(-n)+'</text><path stroke="#d7e3e0" d="M50 '+(18+n*2)+'h800"/>'
for(let n=0;n<=12;n+=2)a+='<text x="'+(42+800*n/12)+'" y="299">'+n+'s</text>'
for(const k of show)a+='<polyline fill="none" stroke="'+color[k]+'" stroke-width="2" points="'+r[k].trace.map((p,j)=>[50+800*(j+.5)/120,18-2*Math.max(-127,v(k,p))]).join(' ')+'"/>'
g('chart').innerHTML=a+'<path d="M'+(50+800*(i+.5)/120)+' 18v254" stroke="#163442" stroke-dasharray="4 3"/></svg>'
g('tip').textContent=(i/10).toFixed(1)+' s　'+show.map(k=>names[k]+' '+v(k,r[k].trace[i]).toFixed(1)).join('　')+' dBFS'
table('real',['处理链','电平 dBFS','绝对相关','错位 P95'],K.map(k=>[names[k],v(k,r[k].level).toFixed(2),...r[k].match.slice(0,2).map(x=>Math.abs(x).toFixed(4))]))
g('insight').textContent=scene==='double'?'原始双讲能检出模板相关。三路处理输出的相关均低于各自错位 P95。没有独立近端真值，无法据此给三者的人声损失排序。':scene==='near'?'同一个人两次说话也无法逐样点对齐。不要从真人双讲直接减去此段。':'以 +6 dB 回声作相关模板。相关强弱与输出响度是两个量，需分开观察。'
}
g('lines').innerHTML=K.map(k=>'<label style="color:'+color[k]+'"><input type=checkbox checked value="'+k+'">'+names[k]+'</label>').join('')
g('lines').onchange=e=>{let c=e.target;c.checked?off.delete(c.value):off.add(c.value);render()}
g('cal').onchange=g('t').oninput=render
function compare(){
 choices('ser',[-6,0,6,18].map(n=>[n,'SER '+n+' dB']),ser,n=>{ser=n;compare()})
 const m=d.mix[ser],ks=g('ab').checked?['raw','nkf','prior','aec3','unity','quarter']:['raw','nkf','aec3']
 table('mix',['处理链','人声 dB','回声 dB','目标误差比 dB'],ks.map(k=>[names[k],...m[k].slice(0,3).map(x=>x.toFixed(2))]))
 g('bars').innerHTML=ks.map(k=>{let p=m[k].slice(3,6),sum=p.reduce((a,b)=>a+b);return names[k]+'　'+p.map(n=>(100*n/sum).toFixed(1)+'%').join(' / ')+'　交叉项 '+m[k][6]+'%<div class=bar>'+p.map((n,i)=>'<i style="width:'+100*n/sum+'%;background:'+['#ba501d','#415ca0','#117568'][i]+'"></i>').join('')+'</div>'}).join('')
 g('delta').textContent='此档下，AEC3 的回声投影比 NKF 低 '+(m.nkf[1]-m.aec3[1]).toFixed(2)+' dB，人声投影也低 '+(m.nkf[0]-m.aec3[0]).toFixed(2)+' dB。'
}
const lessons=[['数学基础','从卷积构造数据矩阵，比较最小二乘、梯度下降与维纳解。','NeuralAEC17/foundations.py'],['自适应滤波','先跑 LMS、NLMS、RLS 和 Kalman，再看 FDAF、MDF 的分区代价。','AEC'],['工程问题','区分漂移、路径突变、双讲和非线性失真。','AEC07'],['工业实现','跟踪 AEC3 的残余估计与抑制增益，核对 XMOS 通道路由。','AEC03'],['神经网络','比较学习增益与学习掩码。DTLN-AEC 仍待本地复现。','NeuralAEC06'],['硬件验证','从四麦录音到消融与实时预算，区分计算耗时和端到端延迟。','NeuralAEC16']]
function learn(i){choices('chapters',lessons.map((r,j)=>[j,r[0]]),i,learn);g('chapter').innerHTML=lessons[i][1]+' <a href="https://github.com/atopsirrebol/DSP-Lab/tree/main/'+lessons[i][2]+'">查看实验 ↗</a>'}
g('ab').onchange=compare;render();compare();learn(0)
</script></html>
