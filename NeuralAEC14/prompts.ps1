Add-Type -AssemblyName System.Speech
$v=New-Object System.Speech.Synthesis.SpeechSynthesizer
$v.SelectVoice('Microsoft Huihui Desktop')
$fmt=New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000,[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,[System.Speech.AudioFormat.AudioChannel]::Mono)
$lines=@{
 hello='你好，请介绍一下麦克风阵列。'
 stop='请停下来。'
 next='请再说一遍。'
 intro='你好，这里是本地语音实验室。我正在使用四个麦克风采集声音。在我说话的时候，你可以随时打断我，说请停下来，或者请再说一遍。'
 retry='我没有听清楚，请说你好，或者说请再说一遍。'
}
foreach($item in $lines.GetEnumerator()){
 $v.SetOutputToWaveFile((Join-Path $PWD ($item.Key+'.wav')),$fmt)
 $v.Speak($item.Value)
 $v.SetOutputToNull()
}
$v.Dispose()
