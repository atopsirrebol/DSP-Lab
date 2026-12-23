<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>路径突变实验室</title>
<style>body{background:#091824;color:#effaff;font:16px/1.6 system-ui;margin:5% auto;width:min(94%,940px)}small,b{color:#71e6cf}button,select{background:#19344a;color:white;border:1px solid #486278;border-radius:9px;padding:9px;margin:4px}svg{width:100%}input{width:95%;accent-color:#71e6cf}p{color:#acc4da}</style>
<small>DSP LAB　/　NEURAL AEC 05</small><h1>回声路径变了，谁先跟上？</h1>
<select id="drive"><option value="d0">线性播放</option><option value="d1.8">强非线性</option></select>
<select id="mode"><option value="1">路径切换</option><option value="0">路径不变</option><option value="2">切换损失（不变 − 切换）</option></select>
<p id="keys"></p><svg viewBox="0 0 900 390"></svg><input type="range" min="0" max="11" value="4" aria-label="时间窗"><div id="values"></div>
<p>横轴为相对 3 秒切换点的时间。每点取 250 ms 窗口，12 段远端单讲等权平均。衰减越高，输出能量越低。切换损失越大，路径改变的影响越明显。点击方法名可隐藏曲线。</p>
<script>
const data=GROUPS,$=s=>document.querySelector(s),names=Object.keys(data.d0_jump0),colors=['#c2baff','#f79589','#58eed3','#8cbbff','#ffd580','#effaff'],hidden=new Set()
names.forEach((k,i)=>{let b=document.createElement('button');b.textContent=k;b.style.color=colors[i];b.onclick=()=>{if(hidden.has(k))hidden.delete(k);else hidden.add(k);b.style.opacity=hidden.has(k)?.35:1;render()};$('#keys').append(b)})
function render(){
let g=$('#drive').value+'_jump',m=$('#mode').value,j=+$('input').value,x=i=>65+i*72,y=a=>330-(a+15)*4
let svg='',val='<b>'+((j-4)/4).toFixed(2)+' 至 '+((j-3)/4).toFixed(2)+' s</b>　'
for(let a=-10;a<=60;a+=10)svg+='<path stroke="#274052" d="M60 '+y(a)+'h815"/><text fill="#a3bfd4" x="10" y="'+y(a)+'">'+a+'</text>'
for(let i=0;i<12;i++)svg+='<text x="'+(x(i)-12)+'" y="365" fill="#a3bfd4">'+((i-4)/4)+'</text>'
for(let i of [4,j])svg+='<path stroke="'+(i===4?'#ffbc68':'white')+'" stroke-dasharray="5 5" d="M'+x(i)+' 12v323"/>'
names.forEach((k,i)=>{if(hidden.has(k))return
let a=m==='2'?data[g+0][k].map((v,l)=>v-data[g+1][k][l]):data[g+m][k]
svg+='<polyline fill="none" stroke-width="3" stroke="'+colors[i]+'" points="'+a.map((v,l)=>x(l)+','+y(v)).join(' ')+'"/><circle fill="'+colors[i]+'" cx="'+x(j)+'" cy="'+y(a[j])+'" r="5"/>'
val+='<span style="color:'+colors[i]+'">'+k+' '+a[j].toFixed(2)+' dB　</span>'})
$('svg').innerHTML=svg;$('#values').innerHTML=val}
document.oninput=render;render()
</script></html>