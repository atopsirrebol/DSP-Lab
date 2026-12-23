<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AEC 07 · 谁在说话，什么在变化</title>
<style>body{max-width:960px;margin:5vh auto;padding:0 4vw;background:#0e1924;color:#e6eff9;font:16px/1.65 system-ui}small,output{color:#86e8cf}select,button{background:#1b3245;color:white;font:inherit;padding:8px 12px;border-radius:10px;border:1px solid #496078;margin:3px}canvas,input{display:block;width:100%;accent-color:#6ce4c9}canvas{height:440px;background:#132638;border-radius:16px;margin:16px 0}p{color:#afc3d5}h1{font-size:clamp(22px,4vw,34px)}output{font-family:monospace}</style>
<small>DSP LAB　/　AEC 07　　16 kHz · 8 ms</small><h1>双讲和路径变化，可以同时发生</h1>
<select id="case" aria-label="选择合成场景"><option>稳定路径</option><option>仅路径突变</option><option>仅双讲</option><option selected>双讲中换路径</option><option>密集反射与双讲</option></select>
<button id="play">从头播放</button><p>底色为模拟器给出的标签，细线为模型分数，底部横条为带保持的检测状态。拖动游标检查误报和恢复。</p>
<canvas id="chart"></canvas><input type="range" min="0" max="749" value="435" id="frame" aria-label="时间"><output id="output"></output>
<p>平均增益接近 0 时网络在强力压低声音。混合权重为 0 时完全使用传统 Q6。权重最高为 0.9，表示保留一成 Q6。两个分数分别训练，不能相加当成概率。</p>
<script>
const data=__DATA__, $=id=>document.getElementById(id),sel=$('case'),slide=$('frame'),el=$('chart'),btn=$('play')
let id=0
function draw(){
 let a=data[sel.selectedIndex],i=+slide.value,w=el.clientWidth,z=devicePixelRatio||1
 el.width=z*w;el.height=440*z
 let c=el.getContext('2d');c.scale(z,z);c.font='14px system-ui'
 let x=j=>16+(w-32)*j/750
 for(let k=0;k<4;k++){
 let y=83+104*k,col=['#72e5ca','#ffad73','#9dbfff','#d1a0ff'][k],q=[2,3,6,7][k]
 c.fillStyle=col;c.fillText(['近端活动','变化后 512 ms','网络平均增益','混合权重'][k]+'    '+a[i][q].toFixed(3),15,y-59)
 c.beginPath();c.strokeStyle=col;c.lineWidth=1.6
 a.forEach((r,j)=>{if(k<2&&r[k]){c.fillStyle=col+'22';c.fillRect(x(j),y-52,(w-32)/750,52)}
 if(k<2&&r[k+4]){c.fillStyle=col;c.fillRect(x(j),y+3,(w-32)/750+1,4)}
 c.lineTo(x(j),y-51*r[q])});c.stroke()
 }
 c.fillStyle='#d6e7fa';c.fillRect(x(i),8,1,398);for(let j=0;j<=6;j++)c.fillText(j+'s',x(j*125)-8,430)
 $('output').textContent=((i+1)*.008).toFixed(3)+' s　近端 '+a[i][4]+'　变化 '+a[i][5]
}
function stop(){cancelAnimationFrame(id);id=0;btn.textContent='从头播放'}
btn.onclick=()=>{if(id)return stop();let t=performance.now();btn.textContent='暂停';function tick(n){slide.value=Math.floor((n-t)/8);draw();if(+slide.value>=749)stop();else id=requestAnimationFrame(tick)}id=requestAnimationFrame(tick)}
slide.oninput=()=>{stop();draw()};sel.onchange=()=>{stop();draw()};window.onresize=draw;draw()
</script></html>
