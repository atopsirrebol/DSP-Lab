# Neural AEC 手记 02｜怎样录下一次可以重放的回声实验？

[下载交互图，保存后在浏览器打开](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC02/index.html) · [设备检查](probe.py) · [录音与同步](record.py) · [评测](bench.py)

做完[第一篇](../NeuralAEC01/README.md)，我想知道，只凭一条手机录音能不能评估回声消除？答案取决于有没有留下当时播放的声音。只要电脑保存了送往扬声器的数字信号，手机就能成为独立的录音端。想比较板载处理，还要把播放送进同一块板。

## 先把旧录音放回同一条时间轴

沿用 [AEC02](../AEC02/README.md) 的约 48 秒配对录音和观察窗。固定 Neural Full 权重，重新运行三个 C++ 分支。**本表只用旧录音，下面的 Flex 采集自检单独报告。**

|输出|远端 3–16 s 衰减 dB|近端 19–23 s 差值 dBFS|混合 26–44 s 衰减 dB|
|---|---:|---:|---:|
|MDF + Q6|41.12|−93.03|3.11|
|Neural Full|29.12|−54.90|3.43|
|WebRTC AEC3|48.35|−92.97|5.42|
|XVF3800 整机处理|待采|待采|待采|

远端的 48.35 dB 比 Q6 高 7.23 dB。计算的是 10 log₁₀(输入功率 / 输出功率)，包含底噪变化。没有独立回声真值，不能直接叫 ERLE。近端比较 20 log₁₀ RMS(y−d)，越负表示波形改动越小。Q6 与 AEC3 只差 0.06 dB。混合窗里，关掉声音同样可以获得很大的衰减，所以这列不评冠军。

三路输出均补偿 128 点，未发现绝对值达到 1 的样点。Q6 与网络按已知帧延迟补偿，AEC3 在近端窗搜索 ±20 ms 互相关峰。板载输出也走这一搜索，若相关低、峰在边界或有明显增益变化，应先核对延迟和电平。板载链可能同时有波束形成、降噪与 AGC，整机结果不能单独归功于 AEC。

## 连接 Flex 线性四麦

1. 断电检查排线锁扣，收音孔留空。主板底边中间 USB-C 用数据线直连主机，右侧 XIAO 接口留空。
2. 自带功放的音箱独立供电，音箱 AUX IN 用 3.5 mm 线接主板耳机输出，先调低音量。JST 是另一种扬声器接口，绿色端子是外部供电，本方案都不用。参见 [Flex 官方说明](https://wiki.seeedstudio.com/respeaker_flex_introduction/)。
3. 播放和录音选同一块 Flex。电脑内置扬声器绕过板卡，板载 AEC 可能拿不到正确的播放参考。不要开麦克风监听。
4. 用 probe.py 查 16 kHz、六入两出。无 USB 设备先排查数据线和端口。仅两路时先核实音频后端。[Flex 固件仓库](https://github.com/respeaker/reSpeaker_Flex/tree/587b607b91fe914ffe1617a744444179e57558e5/xmos_firmwares) 里 l 表示 33 mm 线性四麦，c 表示环形。本次使用 respeaker_flex_usb_l16k6ch_v1.0.4.bin。采集脚本不会刷固件。
5. 按官方 Flex 路由，第 1、2 路为处理输出，第 3–6 路为四支原麦。Python 从 0 计数，所以用索引 2–5。分别靠近四个收音孔轻声说话，核对物理顺序。原麦电平通常偏低，保存时不做逐路归一化。

### Windows 实机记录

主板亮灯但系统没有枚举 USB。断电后按住主板 BOOT 重新上电，识别到 Safe Mode 2886:801C。核对镜像与官方仓库的 Git 对象后，仅对 alt 1 Upgrade 写入 933888 字节，复位后显示 reSpeaker Flex XVF3800 L16K6Ch。dfu-util 0.11 提示镜像缺少有效的 DFU 后缀，写入状态正常。不要把厂商示例里的设备编号直接套在自己的电脑上。

同一台电脑上，WASAPI 只列两路输入，DirectSound、MME 和 WDM-KS 均可打开六路。实测 DirectSound 四秒收到 64000 × 6 个样本，原麦峰值仅约 1 个 PCM16 量化单位。WDM-KS 三秒原麦峰值约 4 个单位。低音量试播未确认有效声学回路，这些数据不能用来给板载 AEC 打分。应先检查音箱播放、输入电平和近讲响应。

保留 six.wav 全六路，单麦取数组的一列。播放参考取 play.wav 送出前的 PCM，左右声道复制同一信号。禁止把另一支麦当作播放参考。软件只吃原始单麦和参考，板载一路直接参加评测。

## 手机和阵列共用的 32 秒脚本

|播放时间|人做什么|计分窗|
|---|---|---|
|0–12 s|安静，含起始扫频和远端声音|4–11 s|
|12–18 s|正常朗读，播放暂停发声|13–17 s|
|18–28 s|继续读，扬声器也在响|19–27 s|
|28–32 s|安静，留出结束扫频|不计分|

手机放在距音箱约半米处，先开录音机再播引导页，结束多录两秒。优先无损 WAV，也能导入 M4A。关闭可选的语音增强、静音跳过和自动剪辑。即使文件是单声道，手机仍可能做过阵列处理，记录机型与模式。对同一布置至少重复三次，单次比较只作排查。

### 为什么要放两次扫频？

第 1 秒上扫，第 30 秒下扫。在麦克风录音里相关峰落在 i 和 j，录音相对播放的采样速度 r = (j−i)/(29×16000)。偏差 ppm = (r−1)×10⁶。若快 200 ppm，29 秒会差约 93 个点，只对齐开头会让后段越来越偏。

按 i + (n−16000−128)r 插值，让主回声比参考晚约 8 ms，给滤波器留出因果余量。这个离线校正用到了结尾，不能代替实时跟踪，也不能修复跳帧。板载流复用原麦时间轴。sync.json 保存峰值位置、相关度、漂移和近满量程计数。相关度低于 0.22 或偏差超过 1500 ppm 会拒绝，门限是工程初值。

[自检](check.py)用合成复制通道注入 −150、0、+200 ppm，测到 −148.71、0、+200.43 ppm，纯静音被拒绝。该测试只检查软件同步。

## 复现

从本目录运行，数据保存在仓库外。按 [AEC02](../AEC02/README.md) 构建标准 WebRTC runner。若用本地三参数消融 runner，bench.py 追加 --lab 选择模式 0。

~~~powershell
python -m pip install numpy soundfile sounddevice imageio-ffmpeg
python -B check.py
python -B probe.py
python -B record.py devices
$r="../../capture01"
python -B record.py prepare $r --file ../../voice.wav
~~~

用自己的语音文件作远端，省略 --file 则用调幅噪声自检。接下来二选一。手机路线在电脑打开会话目录内的 guide.html，录完再导入。USB 路线不打开网页，脚本自行播放并显示 SPEAK / QUIET。下方的 8、9 是设备号示例，2、0 为待核实的零基通道索引。

~~~powershell
python -B record.py import $r --file ../../phone.m4a
# 或另建会话，确认路由后使用
python -B record.py usb $r --devices 8 9 --mic 2 --board 0
~~~

每次换录音都新建目录。导入已有六路文件也可用 import 加 --mic 和 --board，必须配套原播放文件。pair.bin 是交错 float64 参考与单麦。用同一对输入跑三个分支。

~~~powershell
g++ -O3 -std=c++14 ../AEC07/hybrid.cpp -o "$r/model.exe"
g++ -O3 -std=c++14 ../AEC04/tail.cpp -o "$r/q6.exe"
python -B bench.py $r "$r/model.exe" "$r/q6.exe" ../AEC02/vendor/build/aec3_test.exe --listen
~~~

结果在 results/index.html 和 scores.json。--listen 会将录音嵌入这两个文件，仅供本地试听。默认只导出统计及 100 ms 电平轨迹。旧录音使用 --archive 和原始 pair.bin，音频不随仓库发布。