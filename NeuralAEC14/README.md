# Neural AEC 手记 14 · 声音回来了，助手会停下吗？

[下载单文件交互实验](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC14/index.html) · [硬件接线与时钟同步](../NeuralAEC13/README.md) · [双工适配](duplex.py) · [本地中文回放](local14.py) · [评测](bench.py)

![两轮真实录音的输出电平，每 120 ms 取一次峰值](cover.svg)

把能量门限从 0.012 降到 0.001，在中文录音的 20.02 和 21.70 秒，板载处理通道触发了两次。另两条处理链没有触发。能说自研算法更好吗？先数一下它还有多少非零采样。首段 7 秒，112000 个浮点数转成 PCM16 后，竟然全部归零。

这个实验把三个问题拆开看。

|问题|采用的输入|实际验证范围|
|---|---|---|
|播放能否被四麦同步采回|音箱播放合成中文和噪声|Orange Pi 5 Plus 原生 ALSA，两个 34 秒的完整六通道文件|
|不同输出会怎样影响打断|真实录音重放给同一套检测器|电脑离线计算两条软件链，CH0 取设备实录。板端运行上游 EnergyVAD 和 vad_gated，检测候选起点|
|新话语会不会被旧回答吞掉|合成中文命令、上游队列、状态机|板端 Vosk 识别和本地指令回放、上游应用测试、34 个上游回归用例。没有实测真人打断、声学停声时间或完整 SLV + LLM 服务|

## 1　从听到声音到取消回答

[Seeed 项目介绍](https://sensecraft.seeed.cc/ai-lab/zh/projects/rk-conversational-voice-ai)与[上游源码快照 e0f41da](https://github.com/Seeed-Solution/openvoicestream/tree/e0f41da7141846fe0c1b21c6531797234676b61d)对应的系统分为设备代理、语音服务和对话模型。设备通过持续 WebSocket 上传语音，服务端返回识别事件；对话文本增量送往语音服务，合成 PCM 进入本地播放缓冲。设备可以在接收回复时继续上送音频。

沿着一次打断读源码，最有用的是检查下面四件事。

1. [采集与播放队列](https://github.com/Seeed-Solution/openvoicestream/blob/e0f41da7141846fe0c1b21c6531797234676b61d/agent/ovs_agent/audio_io.py)。收到最后一个 TTS 包时，播放缓冲可能仍有数据。is_playing 同时考虑生成状态和缓冲。正在说话时若丢弃全部麦克风帧，服务器永远听不到打断命令。
2. [客户端语音起点](https://github.com/Seeed-Solution/openvoicestream/blob/e0f41da7141846fe0c1b21c6531797234676b61d/agent/ovs_agent/app_base.py#L3080-L3155)。_update_vad 检查连续语音、SPEAKING 状态、播放是否活跃、开关及最短播放时间。门限通过只是候选。识别部分结果也可能引发打断。两个异步分支不能重复取消同一轮。
3. [取消路径](https://github.com/Seeed-Solution/openvoicestream/blob/e0f41da7141846fe0c1b21c6531797234676b61d/agent/ovs_agent/app_base.py#L2828-L2862)。记录已播放位置，按轮次取消旧任务，清队列并拒收迟到的 TTS。keep_asr=True 保留正在识别的新句子，否则“停一下，换个例子”可能只剩“换个例子”。板端 [app_test.py](app_test.py) 使用真实 MultiModeApp，替换 SLV 传输，观察到 BARGED_IN、abort(keep_asr=True)、truncate_active_response(0)。这里的 0 来自未向声卡提交音频的测试。
4. [预卷与静音收尾](https://github.com/Seeed-Solution/openvoicestream/blob/e0f41da7141846fe0c1b21c6531797234676b61d/agent/ovs_agent/audio/vad_gate.py)。独立的 vad_gated 在确认起点后先回放缓存，再发送后续语音。20 ms 帧、180 ms 起点需要 9 个连续正帧，400 ms 缓冲共 20 帧，其中包含这 9 帧。600 ms 连续静音结束。这个可复用分段器与完整应用内的 _update_vad 分开测试。

实际声学停声时间还包括采集缓冲、调度、取消和声卡已排队的音频。清空 Python 队列不能撤回已送到 DAC 的数据。应同时记录外部近端起点和扬声器输出的实际消失时刻，才能报告该延迟。

## 2　两轮实录，三个输出

[上一章](../NeuralAEC13/README.md)记录了硬件链路、两次 USB 中断和随后完成的两轮录音。没有将中断片段拼接或补零。采集 16 kHz、六入两出，去掉前后留白后脚本长 32 秒。脚本 1 和 30 秒处有同步标记。两轮都没有安排近端说话人，13–17 秒作为空档。第二个播放段也按远端处理，不能套用旧仿真的双讲标签。

两个软件算法用同一份实录 CH2–5 和实际发送的单声道参考。手记 13 的 Engine 使用共享参考、逐麦自适应滤波、测向、延时求和及 ONNX 残余抑制。AEC3 沿用 [AEC02](../AEC02/README.md) 的 4 个独立单麦实例、128 点补偿和同一条测向轨迹。两条波束均补 4 点。原麦波束为相同角度的未消除输入。硬件列使用 [Flex 配置](https://github.com/Seeed-Solution/openvoicestream/blob/e0f41da7141846fe0c1b21c6531797234676b61d/agent/ovs_agent/audio/profiles.py) 的默认处理通道 0，含板载整机处理，未单独绕开增益和降噪。物理麦序与通道处理参数没有用外部校准源复核。

|录音 / 方法|首段 4–11 s|空档 13–17 s|第二段 19–27 s|首段减空档|
|---|---:|---:|---:|---:|
|中文 · 原麦波束|−86.28|−90.46|−85.87|+4.18|
|中文 · 自研 Neural|−117.92|−116.83|−114.54|−1.09|
|中文 · AEC3|−92.71|−90.46|−91.98|−2.25|
|中文 · XMOS|−55.70|−54.66|−60.09|−1.04|
|噪声 · 原麦波束|−81.97|−89.77|−82.00|+7.80|
|噪声 · 自研 Neural|−118.82|−112.42|−112.76|−6.40|
|噪声 · AEC3|−92.15|−89.77|−92.41|−2.38|
|噪声 · XMOS|−60.97|−56.47|−61.16|−4.50|

前三列为 10 log10(mean(y²) + 10⁻¹⁶)，单位 dBFS。末列为 dB，负值表示播放期间电平低于空档，可能受到动态增益影响。CH0 在空档与原麦互相关最大绝对峰的有符号系数仅为 −0.270 和 −0.316，对应 870 和 873 点，算作粗对齐，不解释成精确算法延迟。三路没有做统一近端增益标定，不据此排名纯 AEC 的 ERLE。

### 一个容易忽略的失效模式

手记 13 的自适应更新首先检查每块参考均方是否超过 2×10⁻⁶。低电平中文全程仅 2.05% 的块超过此值，噪声为 10.85%。这还没有扣除双讲保护冻结。把算法输入的参考乘 32，保持音箱和麦克风录音不变，中文首段由 −117.92 变为 −121.70 dBFS，第二段却由 −114.54 变为 −113.22 dBFS。这项改动还会影响非线性基函数和神经特征，未作为默认修复。

量化采用 round(32768 y) 后饱和到 int16。中文首段零采样比例依次为自研 100%、AEC3 50.15%、XMOS 1.63%。直接比较门限会把强衰减误当成优秀的检测器。下一步应固定近端声压，校准增益，联合统计插话漏检率、残留和近端损失。

## 3　门限与误触发

在每个播放窗独立重置上游分段器，20 ms 帧，连续 180 ms 确认，600 ms 静音复位。每种输出总观察时长只有 30 秒。播放窗内存在未知环境声音，因此下表称为候选触发，不当作真实用户打断次数。

|线性 RMS 门限|自研|AEC3|XMOS|
|---|---:|---:|---:|
|0.012 / 0.006 / 0.002 分别测试|0|0|0|
|0.001|0|0|中文 20.02、21.70 秒，噪声 9.78、26.66 秒|

[事件表](gates.json)取确认帧结束时间。图表用每帧 RMS，整段读数直接从样本计算，不能平均分贝值。点击“下个触发点”，再切换为相对空档，观察固定门限为何偏向高增益设备。

## 4　复现与运行

所有运行命令均在指定目录执行。不要把现场 WAV 放入公开仓库。两个实测文件及派生音频只保留在本地。公开的 [中文轨迹](speech.json) 和 [噪声轨迹](quiet.json) 可独立重建交互页。

### 电脑端

在本目录运行 python build.py 和 python cover.py 即可重新生成页面与封面。复跑音频分析需要 numpy、soundfile、onnxruntime、相邻章节及 AEC3 可执行文件。Windows 上在空目录执行本章 voice.ps1，使用已安装的 Microsoft Huihui Desktop 生成 voice.wav，然后运行本章 prepare.py。噪声实验在另一个空目录生成 voice.wav 后运行 prepare.py --noise。两个目录分别命名为 speech、quiet。

将对应 play.wav 和手记 13 的 flex.py 放入板端不同空目录。先调低音箱物理音量，明确同意播放后才执行 python3 preview.py --preview。试听是一秒淡入淡出。确认舒适、现场允许录音后，按手记 13 的 flex.py --check 和 flex.py --confirm-play-record 操作。PCM 峰值限制在 63/32768，实际声压仍取决于功放。只把完整 six.wav 与它自己的 play.wav 配对。

~~~sh
python bench.py /private/speech /path/to/aec3_test speech.json
python bench.py /private/quiet /path/to/aec3_test quiet.json
python pcm.py /private /private/pcm
~~~

本次用的实验版 runner 还要求在两条 bench 命令末尾加参数 0，表示默认 AEC3 配置。派生浮点 WAV 保存到各自的 derived 目录。将 pcm 目录的六个 WAV 复制到板端运行 gates.py 的目录，执行 python gates.py > gates.json，再用该文件构建页面。

### Orange Pi 5 Plus

固定源码版本，Linux ARM64、Python 3.12，独立虚拟环境。板上没有 PortAudio，本章通过 libasound.so.2 直接指定 hw:L16K6Ch,0。音频进程需要读写该 PCM 的权限。常规回放测试不要求音频权限。

~~~sh
git clone https://github.com/Seeed-Solution/openvoicestream.git
cd openvoicestream
git checkout e0f41da7141846fe0c1b21c6531797234676b61d
cd agent
python3 -m venv ../env
. ../env/bin/activate
pip install pytest pytest-asyncio numpy websockets sounddevice openai pyyaml aiohttp httpx voxedge==0.0.15a5
python -m pytest -q tests/test_bargein_mic_forward.py tests/test_bargein_keeps_asr_utterance.py tests/test_bargein_discard_latch.py tests/test_barge_during_tool.py
~~~

实测 34 passed。把 duplex.py、local14.py、app_test.py、gates.py 复制到 agent 目录。Windows 空目录 prompts 中执行 prompts.ps1，把 prompts 整个目录放到 agent 下。离线 ASR 使用 [Vosk 官方中文小模型](https://alphacephei.com/vosk/models/vosk-model-small-cn-0.22.zip) 和 Linux ARM64 的 libvosk。将模型解压到 agent/vosk-model-small-cn-0.22。

~~~sh
pip download --no-deps vosk==0.3.45
python -m zipfile -e vosk-0.3.45-py3-none-manylinux2014_aarch64.whl .
python duplex.py
python app_test.py
python local14.py
~~~

三项验证均不打开声卡。第一项注入 25 帧，保留 25 帧，旧回复的迟到包被拦截，下一轮可正常恢复。第二项调用上游状态机。第三项在板端识别预合成的“你好，请介绍一下麦克风阵列”，回答期间注入“请停下来”。输入时间轴 5.96 秒入队，7.18 秒触发取消，9.88 秒识别停止。测试使用逻辑帧时钟，识别等待不计入帧时间。

**现场入口需另行启动**。其中一个进程独占声卡即可。

- python local14.py --live 使用 CH0、本地 Vosk、预合成中文回答。支持问候、介绍、再说一遍与停止。用 100 ms 起点检测，异步解码，轮次编号淘汰过期回复。只处理有限指令，未接通开放域对话。播放使用同一块 Flex，连续输出静音或语音，录音线程在播放时仍持续工作。
- python duplex.py --live-local 调用 MultiModeApp。需要预先运行本地 SLV 的 ws://localhost:8621/v2v/stream 和兼容 OpenAI 的 http://localhost:8000/v1 模型服务，按实际模型修改 Config。这里使用 180 ms 起点、500 ms 播放保护，模型服务及完整端到端对话尚未实测。
- 上游测试与此处的本地回放都没有检验真人双讲。设备断连请停机检查，不要自动重播。再次测试时先确认独立声源与隐私授权，分别测量讲话开始至声学停声、首字保留和误触发。
