<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>16 · 留下谁的声音？</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f4ef;color:#132e35;font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif}main,header>div{max-width:1080px;padding:24px;margin:auto}header{color:#f6fffb;background:#10343b}header>div{padding-block:34px}small,nav{font: bold 13px/1.6 monospace;letter-spacing:1px}h1{font-size:clamp(32px,5vw,60px);letter-spacing:-2px;margin:18px 0 4px}h2{font-size:25px;margin:0 0 12px}header p{color:#cee0dd}section{background:white;padding:clamp(16px,3vw,32px);margin:0 0 22px;border-radius:14px;border:1px solid #dce4df}button,a{cursor:pointer;color:inherit}button{padding:9px 15px;background:#eef3f1;border:0;border-radius:8px;font:inherit;margin:3px}button.active,button:hover{background:#12675f;color:white}button:disabled{opacity:.42;cursor:default}button:focus-visible{outline:3px solid #fa9}strong,small{color:#147166}header small{color:#9ee0cb}.line,.grid{display:flex;flex-wrap:wrap;align-items:center;gap:14px;justify-content:space-between}.grid>*{flex:1;min-width:180px}.stat{border-left:3px solid;padding-left:14px}.stat b{display:block;font:600 27px/1.6 monospace}svg{width:100%;display:block}#legend label{margin-right:16px;font-weight:bold}p{margin:10px 0;color:#466066}table{width:100%;text-align:right;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{padding:10px 5px;border-bottom:1px solid #dce4df}th:first-child,td:first-child{text-align:left}.scroll{overflow:auto}#cue{text-align:center;background:#10343b;color:#ffe4a3;border-radius:12px;padding:24px;font-size:22px;margin:15px 0}#cue.read{background:#075443;color:#baffca}#cue b{display:block;font-size:clamp(25px,4vw,44px)}input[type=range]{width:100%;accent-color:#12756c}#stop{color:#a42d23;background:#ffe6dc}#tips{color:#8f431c}summary{cursor:pointer;font-weight:bold} @media(max-width:650px){main{padding:10px}body{font-size:14px}.grid>*{min-width:125px}.stat b{font-size:20px}button{padding:7px}table{min-width:430px}}
</style>
<header><div><nav class=line><small>DSP LAB　 /　 NEURAL AEC　 16</small><a href="#lab">倒计时采集 ↓</a></nav><h1>留下谁的声音？</h1><p>同一张桌子，同一段回声。把音箱压得更低，是否也会让说话的人变轻？</p><small>RK3588　·　XVF3800　·　线性四麦　·　33 mm　·　16 kHz</small></div></header>
<main><section><div class=line><h2 id=heading>Fixed-02 · 实录回放分析</h2><button id=reset>恢复 Fixed-02</button></div><div id=tabs></div><p id=meta></p><div id=stats class=grid></div><div id=chart></div><div id=legend></div><input type=range min=0 max=119 value=55 id=cursor aria-label="时间"><div id=readout></div><p>色带为 3–9 秒计分区。曲线每 100 ms 一个 RMS 点，单位 dBFS。带播放的片段在 1、11 秒有同步标记。拖动查看瞬时电平。</p>
<label><input type=checkbox id=cal checked> XMOS 按近端中位增益折算</label><p id=gain></p><details><summary>为什么不能把 XMOS 放进同一张排行榜？</summary><p>首路是板载完整处理输出。近端对齐后按 0.5 秒分窗，用四麦均值高于 −80 dBFS 的窗口估计电平差。开关仅改变显示尺度，不改变设备。静音和回声时处理增益可能不同，折算后的低电平不能当作线性回声消除量。曲线保留各自时间轴。</p></details></section>
<section><small>01　/　远端单讲</small><h2>三档播放，谁压低了输出？</h2><div class=scroll id=far></div><p>数值为四麦等权均值输入电平减输出电平，正值代表变轻。包括底噪处理，不能直接作 ERLE。最后一列为板载输出原始电平。</p></section>
<section><small>02　/　可控双讲</small><h2>把人声和回声分开看</h2><p>将单独人声与 +6 dB 纯回声的四麦实录逐路相加，调节人声相对回声的输入比。这里是离线合成，不是第六段真人双讲。</p><div id=ratios></div><div class=scroll id=mix></div><p id=explain></p><p>人声投影接近 0 dB 表示原人声的同相分量保留更多。回声投影越负，原回声的同相残留越少。第三列分数越高，输出与目标的整体误差越小。投影不含所有非线性残余，XMOS 无法离线重放此混合。</p></section>
<section id=lab><small>03　/　LOCAL LAB</small><h2>固定桌面 · 六段自动采集</h2><p>底噪 → 回声 0 / +3 / +6 dB → 单独朗读 → 双讲。每段准备 7 秒，录制 12 秒。只在绿色提示出现时朗读，文字消失立即停。双讲时音箱响也继续读。</p>
<div id=cue aria-live=polite>待机 · 当前没有启动录音</div><button id=demo>静音演练</button><button id=go disabled>开始实录并评测</button><button id=stop disabled>停止</button><p id=tips>实录需连接本机服务。演练不访问音箱或麦克风。</p>
<label><input type=checkbox id=ok> 已固定设备、核实低音量与周围录音许可，允许本地采集</label><p>请保持此页在前台。关闭页面不能保证远端马上停止，请先点停止并等待确认。</p></section>
<section><h2>阅读路线</h2><p><a href="https://github.com/fjiang9/NKF-AEC">NKF-AEC</a> 用学习到的卡尔曼增益更新滤波器。<a href="https://webrtc.googlesource.com/src/+/refs/heads/main/modules/audio_processing/aec3/echo_remover.cc">WebRTC AEC3</a> 结合线性抵消与残余抑制。XMOS 是板载端到端参照。三者的处理边界不同。</p><a href="https://github.com/atopsirrebol/DSP-Lab/tree/main/NeuralAEC16">实验说明、限制与复现代码 ↗</a></section></main>
<script>
const original=__DATA__, $=id=>document.getElementById(id),names=['底噪','回声 0','回声 +3','回声 +6','单独人声','真人双讲'],keys=['raw','nkf','aec3','xmos'],labels=['四麦均值','NKF-AEC','AEC3','XMOS'],colors=['#677584','#007965','#374bc7','#c05219'];
let data=original,index=3,ratio=1,hidden=new Set()
function tabs(id,list,active,fn){$(id).replaceChildren(...list.map((s,i)=>{let b=document.createElement('button');b.textContent=s;b.className=i===active?'active':'';b.onclick=()=>fn(i);return b}))}
function table(id,h,rows){$(id).innerHTML='<table>'+[h,...rows].map((row,i)=>'<tr>'+row.map(x=>i?'<td>'+x+'</td>':'<th>'+x+'</th>').join('')+'</tr>').join('')+'</table>'}
function val(k,y){return y-(k==='xmos'&&$('cal').checked?data.gain:0)}
function draw(){
 const r=data.rows[index],l=r.levels
 tabs('tabs',names,index,i=>{index=i;draw()})
 $('meta').textContent=(r.trusted?'同步通过 '+r.trusted.length+'/4 麦 · 中位时延 '+(r.lag/16).toFixed(2)+' ms':'无远端播放')+'　|　四麦电平 '+r.mics.join(' / ')+' dBFS'
 $('stats').innerHTML=keys.map((k,i)=>'<div class=stat style="color:'+colors[i]+'">'+labels[i]+'<b>'+val(k,l[k]).toFixed(2)+'</b></div>').join('')
 let a='<svg viewBox="0 0 870 296" role="img" aria-label="四条电平时间曲线"><rect x="250" width="400" y="12" height="252" fill="#eff6ef"/>'
 for(let v=0;v<=120;v+=20)a+='<text x="4" y="'+(18+2*v)+'">'+(-v)+'</text><path stroke="#dce4df" d="M50 '+(13+2*v)+'h800"/>'
 for(let i=0;i<=12;i+=2)a+='<text x="'+(42+i*800/12)+'" y="287">'+i+'s</text>'
 keys.forEach((k,i)=>{if(!hidden.has(k))a+='<polyline fill="none" stroke-width="2" stroke="'+colors[i]+'" points="'+r.series[k].map((v,j)=>[50+800*(j+.5)/120,13-2*Math.max(-126,val(k,v))]).join(' ')+'"/>'})
 $('chart').innerHTML=a+'<path id=mark stroke="#12343b" stroke-dasharray="4 3"/></svg>'
 const t=+$('cursor').value;$('mark').setAttribute('d','M'+(50+800*(t+.5)/120)+' 12v252')
 $('readout').textContent=(t/10).toFixed(1)+' s　'+keys.map((k,i)=>hidden.has(k)?'':labels[i]+' '+val(k,r.series[k][t]).toFixed(1)).join('　')
 $('gain').textContent='XMOS 相对时移 '+data.delay+' 样本（'+data.delay/16+' ms），相关系数 '+data.correlation+'。'+data.gains.length+' 个有效窗，中位差 '+data.gain+' dB，范围 '+Math.min(...data.gains)+' 到 '+Math.max(...data.gains)+' dB。'
 table('far',['相对增益','NKF 降低 / dB','AEC3 降低 / dB','XMOS / dBFS'],data.rows.slice(1,4).map(({gain,levels:v})=>[gain+' dB',(v.raw-v.nkf).toFixed(2),(v.raw-v.aec3).toFixed(2),v.xmos]))
 tabs('ratios',data.mix.map(m=>'SER '+m.ser+' dB'),ratio,i=>{ratio=i;draw()})
 let m=data.mix[ratio].score
 table('mix',['算法','人声投影 dB','回声投影 dB','目标误差比 dB'],keys.slice(0,3).map((k,i)=>[labels[i],...m[k]]))
 $('explain').textContent='当前输入比下，NKF 的人声投影为 '+m.nkf[0]+' dB，AEC3 为 '+m.aec3[0]+' dB。请同时比较两者的回声投影。'
}
$('legend').innerHTML=labels.map((x,i)=>'<label style="color:'+colors[i]+'"><input type=checkbox checked value='+keys[i]+'>'+x+'</label>').join('')
$('legend').onchange=e=>{let a=e.target;e.target.checked?hidden.delete(a.value):hidden.add(a.value);draw()}
$('cal').onchange=$('cursor').oninput=draw
$('reset').onclick=()=>{data=original;$('heading').textContent='Fixed-02 · 实录回放分析';draw()}
draw()
const local=location.origin==='http://127.0.0.1:8616'
let timer,busy=false,tick=0,loaded=false
function controls(){ $('go').disabled=!local||busy||!$('ok').checked;$('stop').disabled=!busy;$('demo').disabled=busy }
$('ok').onchange=controls
function display(s){
 let t=s.seconds,i=s.i,read=s.phase==='record'&&i>=4&&t>=2&&t<9.5
 busy=!!s.busy;controls();$('cue').classList.toggle('read',read)
 let msg={ready:'请安静 · 准备 '+t,link:'请安静 · 连接设备',record:read?'请朗读 · '+Math.ceil(9.5-t)+' 秒':'请安静 · '+Math.ceil(12-t)+' 秒',evaluate:'录音结束 · 正在离线评测',done:'已完成',stopped:'已停止',error:'未完成，请检查连接、同步和服务日志',idle:'待机'}[s.phase]
 $('cue').innerHTML=(s.demo?'静音演练　':'')+(busy?(i+1)+'/6　'+names[i]:'')+'<b>'+msg+'</b>'+(read?'你好，小助手，请调低音量。<br>等一下，我还没说完。':'')
 if(s.result&&!loaded){loaded=true;data=s.result;$('heading').textContent='本次采集 · 本地结果';draw();$('tips').textContent='结果已保存至本地新批次。向上查看。'}
}
async function call(action){
 clearTimeout(timer)
 try{
  if(action){let r=await fetch('/'+action,{method:'POST',headers:{'X-Lab':'16'}});if(!r.ok)throw Error(action);loaded=false}
  let r=await (await fetch('/state')).json();display(r)
  if(r.busy)timer=setTimeout(()=>call(),180)
 }catch(e){$('cue').classList.remove('read');$('cue').textContent='服务不可用或操作被拒绝，请停止朗读并核对本机服务。';$('stop').disabled=false}
}
function simulate(){let i=Math.floor(tick/76),u=tick%76;display(i===6?{phase:'done',demo:true}:{phase:u<28?'ready':'record',seconds:u<28?7-Math.floor(u/4):(u-28)/4,i,demo:true,busy:true});tick++;if(i<6)timer=setTimeout(simulate,250)}
$('demo').onclick=()=>{if(local)return call('demo');tick=0;simulate()}
$('go').onclick=()=>{if(local&&$('ok').checked&&confirm('将通过香橙派播放并录音六段。确认开始？'))call('start')}
$('stop').onclick=()=>{clearTimeout(timer);if(local)call('stop');else display({phase:'stopped'})}
if(local){$('tips').textContent='本地模式 · 实录需配置私有设备文件。';call()}
</script></html>
