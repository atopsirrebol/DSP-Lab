<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>手机录音引导</title>
<style>body{background:#0c1c2a;color:white;font:20px/1.8 system-ui;max-width:780px;margin:8vh auto;padding:4%}b,h1{color:#57e1cd}audio,progress{width:100%;accent-color:#57e1cd}small{color:#abc}</style>
<b>DSP LAB　 /　 NEURAL AEC　02</b><h1 id="hint">先在手机上开始录音</h1>
电脑扬声器低音量播放一次，手机距音箱约半米。全程不要暂停或拖动。<p>
<audio controls id="a" src="data:audio/wav;base64,WAVE"></audio><progress id="bar" max="32"></progress>
<p>0–12 秒　保持安静，等待提示<br>12–18 秒　朗读下方文字<br>18–28 秒　继续朗读，同时有回声<br>28–32 秒　保持安静，等结束提示</p>
<small>今天我把手机放在桌上，窗外有人在说话。现在扬声器也开始播放，我会继续用正常的音量读完这段话，观察两个人同时说话时，自己的声音有没有被保留下来。</small>
<script>let a=document.querySelector('audio');a.ontimeupdate=()=>{let t=a.currentTime;document.querySelector('progress').value=t;document.querySelector('h1').textContent=t.toFixed(1)+' s　'+(t<12?'保持安静':t<18?'开始朗读':t<28?'继续朗读':t<32?'保持安静':'等两秒后结束录音')}</script>