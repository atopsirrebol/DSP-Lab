Add-Type -AssemblyName System.Speech
$v=New-Object System.Speech.Synthesis.SpeechSynthesizer
$v.SelectVoice('Microsoft Huihui Desktop')
$v.SetOutputToWaveFile((Join-Path $PWD 'voice.wav'))
$v.Speak('你好，这里是语音实验室。今天我们使用四支麦克风，记录扬声器播放的声音。请留意房间里的反射。声音遇到墙壁，会从不同方向返回。现在播放第二句话，测试系统会不会把自己的回答当成新的指令。最后，我们对比三种回声消除方法。')
$v.Dispose()
