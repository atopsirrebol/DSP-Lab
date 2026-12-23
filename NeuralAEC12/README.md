# Neural AEC 手记 12 · 等几块，再发声？

[下载交互页，保存后打开](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC12/index.html) · [引擎](engine.hpp) · [声卡接口](duplex.cpp) · [结果](compare.csv) · [稳定性](stability.csv) · [上一篇](../NeuralAEC11/README.md)

上一回，典型的一块只算了 0.25 ms，第一块语音却要等到第四块才出来。这次我给程序喂入恰好 256 个采样点，保持管道打开，直接问它能不能吐出第一块。默认模式可以。再让它等一块，回声反而压得更干净。两种设置都保留了下来。

![首块时序和实录指标](cover.svg)

**怎么选？** 这段录音上我会用双窗版（--one）。它把额外前瞻从 48 ms 缩到 16 ms，保留了远端衰减。要严格小于 16 ms 前瞻，用默认的零前瞻版。两档都要先收齐 16 ms 输入。尚未测量扬声器到麦克风再到输出的端到端延迟。

## 01　把未来的窗拿掉

记步长 $H=256$、窗长 $L=1024$、采样率 16 kHz。每个新窗只读取当前块和前三块历史，开头不足的部分填零。新窗末尾正好是当前块末尾。网络仍然每步接收四组 32 频带特征和 48 维隐状态，使用 [07 的权重](../NeuralAEC07/res.onnx)，没有重训。

**双窗。** 设 $z_t$ 是增益处理后的逆变换，$w$ 是周期 Hann 窗。对当前块中第 $i$ 个样点，先存下第一个贡献，等下一帧补第二个贡献再归一化。

$$
y_t[i]=\frac{w[768+i]z_t[768+i]+w[512+i]z_{t+1}[512+i]}
{w^2[768+i]+w^2[512+i]},\quad 0\le i<256.
$$

如果把所有频谱增益设为 1，逆变换得到的就是乘过一次窗的信号，分子里的两项恰好拼成分母乘原信号。最后一个残块用一块零输入补齐合成。与上一回相比，事件确认后最多只能修改一个尚未输出的历史块。

**零前瞻。** 直接取 Hann 窗最后 256 点再除窗会在接近零的地方放大误差。我把前 768 点改成从零渐升的半余弦，最后 256 点设为 1，只取逆变换末段。特征归一化用实际窗平方和。代价是网络看到的能量分布变了，频率选择性增益还可能在块边界引入伪影。已经送出去的块也无法再做事件回看。

**少做一次 FFT。** 参考和麦克风都是实数，用 $Z=\mathrm{FFT}(x+jd)$，记 $B[k]=Z^*[(-k)\bmod L]$。则 $X=(Z+B)/2$，$D=(Z-B)/(2j)$。残差单独做 FFT。原来三次正变换变成两次。手记 11 的分区滤波、延迟跟踪、漂移估计和双讲判定继续复用。下表比较的是完整版本，未单独隔离打包 FFT 的收益。

## 02　把录音按样本对齐

Windows x64，Core Ultra 9 185H，MSVC Release AVX2，ONNX Runtime 1.23.2 CPU。用历史双通道录音 770990 点，各版本从空状态交替运行三轮，共 9036 次 push。输出按原始块号对齐。延时另列，未在音频开头插入静音。四组输入的双讲、快路、突变标志逐块相同。

|前瞻|首块最早交付¹|中位数 μs|P99 μs|最大 ms|远端衰减 dB|近端变化 dBFS|
|---|---:|---:|---:|---:|---:|---:|
|48 ms|64 ms|254.0|1030|12.69|55.71|−77.41|
|16 ms|32 ms|244.9|756|2.73|56.13|−77.34|
|0 ms|16 ms|245.0|759|3.10|52.42|−78.89|

¹ 仅计采集和前瞻。计算计时不含设备、队列、启动和尾部 flush。

远端选 3–16 秒，计算 $10\log_{10}(\sum d^2/\sum y^2)$，包含神经抑制和附加增益。19–23 秒看输出减原麦克风的 RMS，换算到 dBFS，衡量近端段被改变多少。没有干净近端真值，不能由此判断主观音质。双窗在这段录音上多压了约 0.42 dB，不足以证明全面改进。

在网页选线性回声，点 3 秒附近暂停，再切换三档。白线保持在同一时刻。路径突变后 250 ms，按 48 / 16 / 0 ms 排列，线性样例为 29.86 / 30.21 / 23.81 dB，强失真样例为 25.00 / 26.32 / 26.72 dB。两条语音不同，适合各自做版本比较。网页底图显示当前 6 秒内计算耗时，P99 只取可见块。静态页内嵌最后一轮公开样例，声谱来自输入块关联的分析帧。频谱经过增益，尚未合成。

## 03　十次计算超时，为什么迟到了一百六十二次？

把第 $i$ 块预计开始时刻定在 $t_0+16i$ ms。测三只钟：

- 计算耗时为 push 返回时刻减实际开始时刻。
- 唤醒迟到量为实际开始时刻减预计开始时刻。
- 响应耗时为两者之和。超过 16 ms 视为错过下一次交付期限。

某次唤醒晚了 50 ms，即使追赶时每块只算 1 ms，也会连续错过几个期限。这解释了为什么只看推理耗时会很乐观。以下是[定时回放](soak.cpp)的零前瞻结果，循环读取历史录音，直接调用引擎，不经过声卡。

|独立运行|块数|计算超时|响应超时|响应 P50 / P99 ms|最慢响应 ms|
|---|---:|---:|---:|---:|---:|
|普通 sleep_until，2 分钟|7500|6|763|9.34 / 26.08|195.79|
|高分辨率等待计时器，2 分钟|7500|2|59|1.10 / 13.25|155.45|
|高分辨率等待计时器，5 分钟|18750|10|162|1.25 / 14.44|186.44|

两分钟测试分开启动，部分时间重叠，机器也有其他负载。结果支持进一步优化唤醒方式，不能将全部差别都归因于计时器。高分辨率定时器只在 Windows 压测器中使用。真正接声卡时 WASAPI 由设备事件驱动。

**队列也会改变测量结果。** 先把两个无锁 SPSC 从每队 32 块减至 4 块，限制单队列最大音频积压到 64 ms。空间变小，原先每次尝试失败后睡眠 100 μs 的策略更容易频繁等待。Windows 的 [main.cpp](main.cpp) 改用可读、可写事件，通知只负责唤醒，槽位可见性仍由 acquire/release 保证。Linux 管道保留短轮询。原型[轮询日志](polling.csv)的零前瞻 P99 为 3.22 ms，事件版为 0.76 ms。这里测的是 push，**未计入等待时间**，负载也不相同，无法据此精确拆出队列贡献。构建时可用 -DAEC_POLL=ON 复测。

## 04　连续处理三小时音频量

每轮循环拼接同一段录音，不在拼接处清空隐状态。每轮 225000 块，即 5760 万点。检测帧序、非有限输出和幅度越界，每 625 块采样一次进程工作集。三轮均完成，未触发异常。拼接边缘可能触发人为突变。

|模式|实际运行秒数|计算 P99.9 ms|最慢 ms|超过 16 ms|首末工作集 KiB|
|---|---:|---:|---:|---:|---:|
|零前瞻 A|56.03|2.32|123.43|3|51604 → 51676|
|零前瞻 B|54.17|2.41|113.92|5|50996 → 51056|
|双窗|54.83|2.20|96.29|7|51640 → 51720|

第一轮最慢块的 123.43 ms 中，123.18 ms 落在跟踪器调用区间。该轮还出现一次 55.41 ms 的 ORT 调用。分段使用墙钟，包含线程被抢占的时间。没有内核调度追踪，无法认定具体哪个函数占用了这么多 CPU。当前证据支持两个判断：长尾跨越多个阶段，测试也未证明长期无泄漏。连续墙钟测试最长 5 分钟，仍需真机长跑和硬件回环测量。详细分位数在 [stability.csv](stability.csv)。

## 05　本地编译和实时 Web

从仓库根目录进入 NeuralAEC12。准备 [ORT CPU SDK 1.23.2](https://github.com/microsoft/onnxruntime/releases/tag/v1.23.2)、CMake、C++17、Python 3.10+。引擎、采集和播放均为 C++，Python 负责进程连接、WAV 和本地网页。Windows 示例在 PowerShell 下运行，非 AVX2 机器去掉该开关。

~~~powershell
cd NeuralAEC12
python -m pip install numpy soundfile sounddevice
cmake -S . -B build -A x64 -DORT_ROOT=D:/sdk/onnxruntime-win-x64-1.23.2 -DAVX2=ON
cmake --build build --config Release
ctest --test-dir build -C Release
$b = 'build/Release'
python -B test_stream.py "$b/aec12.exe"
python -B monitor.py --exe "$b/aec12.exe" --input pair.wav --one --output clean.wav
~~~

pair.wav 需为 16 kHz、左参考右麦克风。去掉 --one 即零前瞻。--offline 取消限速和网页。输出需用新文件名。打开 http://127.0.0.1:8811/ 查看本机流。暂停只冻结图表。实时模式的前瞻由启动参数决定，切换档位需重启，从而避免在半个合成窗内切换。服务仅发送数值，未向浏览器发送 PCM。

[黑盒测试](test_stream.py) 保持标准输入打开，验证第 1 / 2 次 push 可取回第一个包，检查 EOF 排空、空输入、1、256、257、769、16001 点、非法字节和 NaN。默认包格式沿用[手记 11](../NeuralAEC11/README.md)。

## 06　让声卡播放参考，同时采集麦克风

[duplex.cpp](duplex.cpp) 只向扬声器送远端刺激，避免把麦克风回送形成反馈。准备 16 kHz 单通道有符号小端 PCM16 裸文件。以下播放命令会实际发声并打开麦克风，请先调低音量。示例截取前 10 秒。

~~~powershell
ffmpeg -i far.wav -t 10 -ar 16000 -ac 1 -f s16le far.s16
& "$b/duplex.exe" probe 2 0
python -B monitor.py --play far.s16 --channels 2 --mic 0 --native "$b/duplex.exe" --exe "$b/aec12.exe" --one
~~~

WASAPI 使用系统默认控制台输入、输出，共享模式。先在系统中选对设备。单声道、双声道允许系统转换，四通道要求设备直接接受请求格式。probe 只初始化。本机 Intel 麦克风与 Realtek 输出初始化得到各 640 帧缓冲。静音参考跑通了采集、播放、处理和 Web 共 100 个块，未保存麦克风音频。静音无法验证真实扬声器的回声路径。

程序将参考缩至 1/8，前置 100 ms 静音，尾部补 500 ms 持续采集。传给 AEC 的参考是缩放后按样本序号配对的数字播放数据。起播偏移、声卡缓存和异步时钟仍会影响对齐。当前参考不含其他应用的声音。硬件延时超过跟踪器 768 点（48 ms）搜索范围时，要先测量并补偿粗延迟。声卡断流、管道背压和设备拔插可能导致提前终止，尚未实现自动热恢复。

### RK3588 与 XVF3800

AArch64 Linux 目标下，引擎、压测器及 ALSA 接口已交叉编译到目标文件。未在板上链接或运行。板端准备 libasound2-dev、alsa-utils、ARM64 ORT SDK 和 Python 依赖。接阵列主板 USB 音频口，音箱接对应播放设备。先核对设备名、固件和通道，再替换示例中的设备号。

~~~bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DORT_ROOT="$HOME/onnxruntime-linux-aarch64-1.23.2"
cmake --build build -j2
python3 test_stream.py build/aec12
arecord -l
aplay -l
build/duplex probe 4 0 hw:2,0 plughw:2,0
python3 monitor.py --play far.s16 --channels 4 --mic 0 --capture hw:2,0 --render plughw:2,0 --one
~~~

ALSA 后端使用非阻塞交错 S16_LE。硬件需要支持相应采集格式。--mic 从 0 开始，示例中的 0 未经实机确认。若四路全是原始麦，使用 --play 提供数字参考。若已经确认有同步回采参考，也可使用 --device 设备号 --channels 4 --ref 参考序号 --mic 原始麦序号，通过 Python 音频桥读取。不要把另一支麦克风当回采参考。板上网页可用 ssh -L 8811:127.0.0.1:8811 用户名@板卡地址 转发。

## 07　重跑实验

先按[上篇](../NeuralAEC11/reference.py)生成仓库外的输入，并编译上篇 aec11。在 PowerShell 7.4+ 运行以下命令，旧版可在 cmd 中做重定向，避免 CSV 被转为 UTF-16。比较脚本会覆盖同名 CSV、网页和临时包。archive.in 是交错小端 float64 双通道私有录音，缺少它时可跑公开样例，压力测试可改用自己的同格式输入。

~~~powershell
$r = 'D:/scratch/test12'
python -B compare.py $r ../NeuralAEC11/build/Release/aec11.exe "$b/aec12.exe"
python -B embed.py $r
$m = '../NeuralAEC07/res.onnx'
& "$b/soak.exe" $m "$r/archive.in" 225000 > "$r/soak.csv"
& "$b/soak.exe" $m "$r/archive.in" 225000 > "$r/repeat.csv"
& "$b/soak.exe" $m "$r/archive.in" 225000 one > "$r/one.csv"
& "$b/soak.exe" $m "$r/archive.in" 7500 paced > "$r/paced.csv"
& "$b/soak.exe" $m "$r/archive.in" 7500 paced hires > "$r/hires.csv"
& "$b/soak.exe" $m "$r/archive.in" 18750 paced hires > "$r/five.csv"
python -B summarize.py $r
~~~

私有录音仅发布汇总值。公开示例来自 [Mini LibriSpeech](https://www.openslr.org/31/)，原始 [LibriSpeech](https://www.openslr.org/12/) 作者 Vassil Panayotov 等，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，经截取、房间响应模拟、失真处理和特征统计。