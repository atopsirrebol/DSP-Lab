# DSP Lab  ·  从回声到空间听觉

## [Acoustic Gaze 智能声视双轴交互平台](https://github.com/atopsirrebol/Acoustic-Gaze)

RK3588、线性四麦、单目摄像头、双轴云台和有源音箱。点击部件看接口与实测状态，选择新用途生成提问。

[下载交互介绍页](https://github.com/atopsirrebol/Acoustic-Gaze/raw/refs/heads/main/index.html) · [复制给大模型的硬件档案](https://github.com/atopsirrebol/Acoustic-Gaze/blob/main/hardware-profile.md)

## [AEC 学习路线 · 六大模块，22 个知识点](AEC-GUIDE.md)

从卷积、维纳解到双讲实测，每节附练习，标出仿真、实录与待验证内容。

## [Neural AEC 手记 17 · 双讲时，消失的是谁？](NeuralAEC17/README.md)

用 Fixed-02 真人双讲检查模板相关，重组两路实录拆解误差，再对照 NKF 输出时机和 AEC3 增益开关。

[下载离线交互页](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC17/index.html) · [消融代码](NeuralAEC17/replay.py) · [指标推导](NeuralAEC17/metrics.py)

## [Neural AEC 手记 16 · 留下谁的声音？](NeuralAEC16/README.md)

Fixed-02 线性四麦实录，比较官方 NKF-AEC、WebRTC AEC3 与 XMOS。切换三档音量，观察板载增益，再用可控双讲拆分人声和回声。

[下载离线交互页](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC16/index.html) · [倒计时采集](NeuralAEC16/server16.py) · [评测](NeuralAEC16/bench.py)

## [Neural AEC 手记 15 · 被舍入的声音](NeuralAEC15/README.md)

为什么浮点输出里还有声音，保存成 PCM16 却整段为零？用 XVF3800 线性四麦实录逐级排查，再用已知人声做双讲消融，并在 RK3588 上重放 6000 帧。

[![量化与弱双讲对比](NeuralAEC15/cover.svg)](NeuralAEC15/README.md)

[离线交互页](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC15/index.html) · [保护算法](NeuralAEC15/safe15.py) · [现场测试](NeuralAEC15/capture.py)

## [Neural AEC 手记 14 · 声音回来了，助手会停下吗？](NeuralAEC14/README.md)

在 Orange Pi 5 Plus 上完成两轮六通道录放，回放真实输出验证 OpenVoiceStream 的打断门限。为什么三条链都没触发，仍要检查 PCM16 里究竟还剩多少声音？

[![两次硬件录音的电平轨迹](NeuralAEC14/cover.svg)](NeuralAEC14/README.md)

[交互页下载](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC14/index.html) · [双工适配器](NeuralAEC14/duplex.py) · [离线中文对话](NeuralAEC14/local14.py) · [实录评测](NeuralAEC14/bench.py)

## [Neural AEC 手记 13 · 四支麦克风会跟着音箱转头吗？](NeuralAEC13/README.md)

在 −60° 放一只模拟音箱，让说话人在第 23 秒换位置。四麦联合消回声、六对麦克风测向、延时求和和神经残余抑制逐级打开，看看哪一步让方向跟上了人，又是哪一步损失了双讲语音。

[![四麦模拟双讲的方位轨迹](NeuralAEC13/cover.svg)](NeuralAEC13/README.md)

[下载交互页](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC13/index.html) · [阵列算法](NeuralAEC13/array13.py) · [RK3588 采集入口](NeuralAEC13/live.py) · [仿真与单麦实录结果](NeuralAEC13/scores.csv)

## [Neural AEC 手记 12 · 等几块，再发声？](NeuralAEC12/README.md)

把前瞻从 48 ms 缩到 16 ms，再试一次零前瞻。用同一段录音看回声和近端变化，再把线程唤醒和每块计算分开计时。为什么计算只超时 10 次，结果却迟到了 162 次？

[![三种前瞻下的首块等待与远端回声衰减](NeuralAEC12/cover.svg)](NeuralAEC12/README.md)

[下载交互页](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC12/index.html) · [低延迟引擎](NeuralAEC12/engine.hpp) · [ALSA / WASAPI](NeuralAEC12/duplex.cpp) · [长尾实测](NeuralAEC12/stability.csv)

## [Neural AEC 手记 11 · 计算只要 0.25 ms，为什么还要等 48 ms？](NeuralAEC11/README.md)

把上回的路径跟踪和神经残余抑制搬进 C++17。用同一段录音逐块核对 Python 输出，再到浏览器里拖动时间轴，看 3 秒处的路径突变怎样触发快路。

[![每块计算中位数和最长一次超时](NeuralAEC11/cover.svg)](NeuralAEC11/README.md)

[下载交互页](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC11/index.html) · [C++ 引擎](NeuralAEC11/engine.hpp) · [实时监视器](NeuralAEC11/monitor.py) · [四组实测](NeuralAEC11/results.csv)

## [Neural AEC 手记 10 · 回声路径变了，前 250 ms 发生了什么？](NeuralAEC10/README.md)

同样是麦克风突然变响，该冻结学习，还是追上新路径？线性突变组首窗衰减从 2.90 提高到 26.43 dB。把时间轴拉到 50 ms 一格，听听路径切换瞬间还剩多少回声。

[![路径切换后首 250 ms 的线性与强失真对照](NeuralAEC10/cover.svg)](NeuralAEC10/README.md)

[下载交互曲线与试听](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC10/index.html) · [快速跟踪器](NeuralAEC10/tracker.py) · [首窗结果](NeuralAEC10/windows.csv) · [处理 WAV](NeuralAEC10/run.py)

## [Neural AEC 手记 09 · 什么时候该换掉前景滤波器？](NeuralAEC09/README.md)

从零开始跟踪 256 ms 的回声路径。打开逐块日志，看 95 次前景替换与 16 次背景回滚，再听听为什么一换房间，原本保护人声的冻结规则反而会拖慢恢复。

[![80 段双讲与远端指标](NeuralAEC09/cover.svg)](NeuralAEC09/README.md)

[下载交互日志和试听](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC09/index.html) · [双滤波器](NeuralAEC09/shadow.py) · [流式入口](NeuralAEC09/live.py) · [消融汇总](NeuralAEC09/summary.csv)

## [Neural AEC 手记 08 · 真实录音里差的 22.50 dB，究竟在哪？](NeuralAEC08/README.md)

普通相关峰在跳，GCC-PHAT 却连续 33 个窗口停在同一点。把路径长度、输入电平和重置策略分开测，再用已知近端语音检查高衰减的代价。

[![同一录音留出段，免校准与固定路径结果分开比较](NeuralAEC08/cover.svg)](NeuralAEC08/README.md)

[下载交互诊断页](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC08/index.html) · [路径辨识](NeuralAEC08/identify.py) · [训练](NeuralAEC08/adapt.py) · [处理 WAV](NeuralAEC08/run.py)

## [Neural AEC 手记 07 · 压住残余回声，如何保住人声？](NeuralAEC07/README.md)

给 NKF 接上神经残余抑制器，80 段远端平均多压了 19.30 dB，近端却损失了 2.87 dB。打开语音保护听听变化，再回到真实录音，追踪那 288 个越界样点。

[![NKF、神经残余抑制、完整级联与 AEC3](NeuralAEC07/cover.svg)](NeuralAEC07/README.md)

[下载交互试听与路径曲线](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC07/index.html) · [流式运行](NeuralAEC07/run.py) · [消融数据](NeuralAEC07/summary.csv) · [越界检查](NeuralAEC07/safety.csv)

## [Neural AEC 手记 06 · 同一帧回声，先更新还是先输出？](NeuralAEC06/README.md)

同一套官方 NKF 权重，只改输出顺序，双讲 SNR 就差了 2.56 dB。把官方模型、从零训练、微调和 WebRTC AEC3 放在同一句话上听，再看路径突变后的第一个 250 ms。

[![80 段双讲 SNR 与远端衰减](NeuralAEC06/cover.svg)](NeuralAEC06/README.md)

[下载离线交互试听](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC06/index.html) · [训练](NeuralAEC06/train.py) · [流式 ONNX](NeuralAEC06/export.py) · [消融结果](NeuralAEC06/summary.csv)

## [Neural AEC 手记 05 · 回声路径变了，滤波器该信多少新数据？](NeuralAEC05/README.md)

给卡尔曼增益加上 49 个可训练参数，双讲测试赢了固定半增益 68 次，却只赢普通 KF 35 次。把音箱移动和播放失真分开，看看切换后的第一个 250 ms。

[下载交互曲线](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC05/index.html) · [滤波与训练](NeuralAEC05/gain.py) · [80 段对照](NeuralAEC05/scores.csv) · [48 次路径实验](NeuralAEC05/steps.csv)

## [Neural AEC 手记 04 · 让网络改相位，回声就更少吗？](NeuralAEC04/README.md)

给同一组权重关掉相位旋转，80 段里有 71 段双讲 SNR 提高。平均只差 0.042 dB。点开频谱听一听，再看看为什么旧版 Full 仍然领先。

[![复数掩码、实数掩码与 AEC3 对照](NeuralAEC04/cover.svg)](NeuralAEC04/README.md)

[下载交互频谱和试听页 · 18 MB](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC04/index.html) · [训练](NeuralAEC04/train.py) · [逐帧 ONNX](NeuralAEC04/stream.py) · [相位消融](NeuralAEC04/phase.csv)

## [Neural AEC 手记 03 · 给回声消除网络加上记忆，谁从中受益？](NeuralAEC03/README.md)

同样约 7000 个参数，GRU 在 80 段里比重训 MLP 多压了 4.95 dB 远端能量，双讲 SNR 只提高 0.09 dB。把记忆逐帧清零，听听哪段人声反而回来了。

[![MLP、GRU 与 LSTM 的双讲和远端指标](NeuralAEC03/cover.svg)](NeuralAEC03/README.md)

[下载交互频谱和试听页 · 15 MB](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC03/index.html) · [训练](NeuralAEC03/train.py) · [逐帧 C++](NeuralAEC03/stream.hpp) · [配对混响实验](NeuralAEC03/tail.csv)

## [Neural AEC 手记 02 · 怎样录下一次可以重放的回声实验？](NeuralAEC02/README.md)

让电脑和手机对齐时钟，再把同一段历史录音送进 MDF、Neural AEC 和 WebRTC AEC3。记录 Flex 六通道接法，分开检查回声衰减与近端改动。

[下载交互图](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC02/index.html) · [阵列检查](NeuralAEC02/probe.py) · [双扫频同步](NeuralAEC02/record.py) · [对比实验](NeuralAEC02/bench.py)

## [Neural AEC 手记 01 · 换成真人语音，网络还会把人声压掉吗？](NeuralAEC01/README.md)

固定 7058 个参数，改变训练数据。常规双讲 SNR 从 3.70 提升到 7.32 dB，旧弱信号样例却跌到 0.30 dB。把旧样本混回去，能救回来多少？

[![双讲 SNR 随信回比的变化，底部为常规组均值](NeuralAEC01/cover.svg)](NeuralAEC01/README.md)

[下载交互实验室](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC01/index.html) · [数据合成](NeuralAEC01/mix.py) · [重训](NeuralAEC01/train.py) · [实验结果](NeuralAEC01/summary.csv)

## [AEC 手记 07 · 双讲和路径变化，可以同时发生](AEC07/README.md)

第一次给 MDF 加上神经网络。用 7058 个参数预测两个状态和 16 个频带的增益，再看看模型为什么会压掉近端语音。

[![双讲和路径变化的独立检测轨迹](AEC07/state.svg)](AEC07/README.md)

[下载交互回放](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/AEC07/index.html) · [PyTorch 训练](AEC07/train.py) · [C++ 推理](AEC07/hybrid.cpp)

## [AEC 手记 06 · 追上两只时钟](AEC06/README.md)

固定增加 80 ms，估计器却在 14.336 秒跳回了零。沿着 WebRTC AEC3 的调用链找原因，再用 C++ 实现时延重锁和分数采样补偿。

[![固定延迟下的一次误锁与修正](AEC06/delay.svg)](AEC06/README.md)

[下载交互回放 · 15 个场景](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/AEC06/index.html) · [读手记](AEC06/README.md) · [复现实验](AEC06/REPRO.md)

## [AEC 手记 05 · 两个人都在说话，回声路径突然变了怎么办？](AEC05/README.md)

8.30 秒，主峰从第 55 点移到第 110 点。拖动时间轴，观察滤波器如何追上新路径，再听听切换前后的变化。

[![路径突变后的恢复曲线](AEC05/recovery.svg)](AEC05/README.md)

[下载交互回放 · 单文件 HTML](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/AEC05/index.html) · [读实验记录](AEC05/README.md)

## [AEC 手记 04 · 播放停了，为什么还要继续消回声？](AEC04/README.md)

把 WebRTC AEC3 的混响尾部和增益限制分别关掉，再一起关掉。跟着 C++ 实现分频 ERLE 跟踪，看看弱近端如何被误压，又如何恢复。

[![同一段录音的残余回声消融实验](AEC04/tail.svg)](AEC04/README.md)

## [AEC 手记 03 · 关掉 WebRTC AEC3 的后处理，22 dB 还剩多少？](AEC03/README.md)

读源码，给十个配置跑同一段录音。再换一条路径，检查强抑制有没有吞掉轻声。

[![AEC3 与自写 MDF 的分段衰减](AEC03/split.svg)](AEC03/README.md)

## [AEC 手记 02 · 回声还没变响，滤波器就已经跑偏了](AEC02/README.md)

用同一对录音对照 WebRTC AEC3。把时间轴拉近到 25.6 秒，看看输出为什么会越界。

[![输入电平、滤波器权重与输出峰值](AEC02/onset.svg)](AEC02/README.md)

## [AEC 手记 01 · 一次 8 ms 的漏判，怎么毁掉了三秒双讲？](AEC/README.md)

从 NLMS 推到 FDAF 和 MDF，跟着 C++ 复现双讲检测与残余抑制。无需声卡，另附双路 WAV 离线回放。

[![五组开发实验与五组复测的双讲信噪比](AEC/paired.svg)](AEC/README.md)

**9 组可试听实验 · 4 麦测向 · MATLAB 复现笔记**  
[打开试听页源码](index.html) · [学习笔记](NOTES.md) · [MATLAB 复现记录](MATLAB.md)

用同一组可控信号理解音频处理。先听处理前后，再改变一个参数，最后检查算法有没有伤到目标信号。所有公开音频均为程序合成，未上传第三方录音、源代码、课件或固件。

## 快速开始

[下载单文件试听页](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/index.html)，保存后用浏览器打开。初次试听请调低耳机音量，尤其是风噪和扫频。重新生成请在仓库根目录运行以下命令，网页内嵌固定样例，重新生成的文件会覆盖 samples 中的同名文件。

~~~bash
python -m pip install numpy
python lab.py
python doa.py
~~~

在 Windows、Python 3.12、NumPy 2.4.6 下测试。固定随机种子 42，16 kHz，4 秒。下表是浮点域的单次合成实验，单位 dB。试听文件为 16 位 PCM。各行指标不同，不能横向排名。

|练习|指标|输入|输出|观察重点|
|---|---|---:|---:|---|
|AEC 回声消除|双讲段 SNR|0.75|54.36|已知回声路径长度上界，前两秒单讲训练|
|AGC 自动增益|两段电平差 ↓|20.28|0.77|弱段被放大|
|DRC 动态压缩|峰值 dBFS|-5.04|-15.07|峰值下降也可能伴随失真|
|BF 波束形成|SNR|4.25|10.31|正前方四路平均|
|NS 降噪|SNR|4.25|12.95|观察扫频外的噪声|
|CDR 相干增强|SNR|7.26|15.00|基线为双路平均|
|Dereverb 去混响|SNR|5.20|10.42|已知单反射|
|WNR 风噪近似|SNR|-1.02|8.81|低频切除会伤低音|
|BSS 盲源分离|参考辅助匹配 SNR|1.84|45.98|分离后用真值选路、校正尺度|

## 从模拟走向四麦

doa.py 实现六对麦克风的 GCC-PHAT 空间累加，水平远场、33 mm 等距、声速 343 m/s。输入为从左到右的四路同步原始信号。每对相位归一化后搜索物理时延，按角度累加相关值。模拟相邻延时为负一、零、正一个采样点，输出 −41°、0°、41°。1° 是网格步长，不代表实测精度。

~~~bash
python doa.py four_raw.wav --channels 0 1 2 3
~~~

例子只适用于已确认顺序的四通道 PCM16 WAV。使用 [reSpeaker Flex](https://wiki.seeedstudio.com/respeaker_flex_introduction/) 时，主板 XMOS USB-C 接主机，小板接口可留空。先用 arecord -l 确认设备，再检查格式和通道映射。逐麦近距离播放短声，核对顺序，左右换位复核符号。六通道固件的通道号不能凭文件名推断。单线阵有前后歧义，脚本只输出整段主方向。

当前范围为离线 DSP。实板采集、RK3588 性能和主动视听系统尚未测试。
再运行 python three_a.py，查看 [3A 门控消融](benchmark.csv) 和 [双讲检测失败分析](NOTES.md)。
