# AEC 手记 05 · 两个人都在说话，回声路径突然变了怎么办？

[上一次](../AEC04/README.md)我调的是后处理。这次原样重放那条 7.88 dB 的失败样例，发现接上 Q6 前后，7–11 秒双讲 SNR 都是 7.8768 dB。于是我先把后处理放到一边，盯住线性滤波器的 512 个系数。

[![双讲中路径突变后的恢复曲线](recovery.svg)](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/AEC05/index.html)

[下载单文件交互回放](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/AEC05/index.html) · [C++](change.cpp) · [225 行结果](metrics.csv)

保存 HTML 后在浏览器打开，点击「跳到变化前 100 ms」。先看下方主峰，再拖到 8.6 秒。试着换 M0、M6，最后切到近端目标听差别。只有合成有色噪声，先调低音量。图中 8.30 秒的标线只用于展示，算法读不到变化时间。回放是离线计算轨迹，M0–M6 展示线性输出，WebRTC 只展示整机输出。

## 1 · 我为自己设了一个陷阱

16 kHz，128 点一块，每块 8 ms。7 秒远端重新响起，近端一直说到 11 秒。8.3 秒恰好在块中间，三条路径的延迟从 (55,106,368) 换成 (110,280,400) 点，增益仍是 (−0.78,0.27,0.15)。这模拟了位置变化，真实移动往往还会伴随增益变化。

设 $d=x*h+s+v$，前台输出 $e=d-x*\hat h$。若双讲突然开始，$s$ 增大。若路径突变，$x*(h-\hat h)$ 增大。两者都会让误差跳升。只看误差就清零，可能在对方开口时丢掉一个刚刚收敛的滤波器。

这里的对照组 talk 在 8.3 秒仅加入近端，路径全程不动。让一个动作在 shift 上触发，在 talk 上保持安静，是比只跑第一条录音更有用的检查。

## 2 · 回到 AEC3 看谁通知谁

沿用上一章固定的 [WebRTC 独立提取版](https://github.com/Enaium/webrtc-aec3/tree/4252234fc2101396d30820ada8c9fc28050cc697/src/audio_processing/aec3)。下面是源码阅读，实验没有把真值事件传给 AEC3，也没有测量它内部的通知时刻。

1. [EchoPathDelayEstimator](https://github.com/Enaium/webrtc-aec3/blob/4252234fc2101396d30820ada8c9fc28050cc697/src/audio_processing/aec3/echo_path_delay_estimator.cc#L65-L120) 把匹配滤波器给出的候选滞后交给聚合器。[BlockProcessor](https://github.com/Enaium/webrtc-aec3/blob/4252234fc2101396d30820ada8c9fc28050cc697/src/audio_processing/aec3/block_processor.cc#L166-L190) 拿到估计后尝试重新对齐播放缓冲区。对齐确实改变时，才在这条分支写入 kNewDetectedDelay。反射改变不一定造成这个事件。
2. [EchoPathVariability](https://github.com/Enaium/webrtc-aec3/blob/4252234fc2101396d30820ada8c9fc28050cc697/src/audio_processing/aec3/echo_path_variability.h) 把增益、对齐变化等信息传给下游。[Subtractor](https://github.com/Enaium/webrtc-aec3/blob/4252234fc2101396d30820ada8c9fc28050cc697/src/audio_processing/aec3/subtractor.cc#L148-L176) 对时延变化执行完整重置，增益变化则通知 refined 增益模块。继续点进 [RefinedFilterUpdateGain](https://github.com/Enaium/webrtc-aec3/blob/4252234fc2101396d30820ada8c9fc28050cc697/src/audio_processing/aec3/refined_filter_update_gain.cc#L53-L69) 才会发现，这一版的纯 gain_change 分支留着 TODO，时延变化才会重新初始化 H_error。
3. [AecState](https://github.com/Enaium/webrtc-aec3/blob/4252234fc2101396d30820ada8c9fc28050cc697/src/audio_processing/aec3/aec_state.cc#L143-L171) 在完整重置中清理滤波器分析器和质量状态等，纯增益事件走 ERLE 的部分重置。[FilterAnalyzer](https://github.com/Enaium/webrtc-aec3/blob/4252234fc2101396d30820ada8c9fc28050cc697/src/audio_processing/aec3/filter_analyzer.cc) 从时域系数找峰，并检查峰与背景、延迟一致性。读到主峰移动和判定滤波器可信是两个时刻。
4. [Subtractor](https://github.com/Enaium/webrtc-aec3/blob/4252234fc2101396d30820ada8c9fc28050cc697/src/audio_processing/aec3/subtractor.cc) 还有一个反方向的复制动作。粗滤波器持续表现不佳时，SetFilter 可以把 refined 的系数复制回 coarse。我的实验把可播放前台、持续学习后台和冻结候选分成三份，结构与上游不同。

## 3 · 给后台一次闭卷考试

[AEC 01](../AEC/aec.cpp) 的分块频域更新在每个分区应用

$$
H_{j,t+1}=H_{j,t}+\mathcal P\left(0.32 r_t\frac{X^*_{t-j}E_t}{P_t+0.02}\right).
$$

$P_t$ 是四个分区输入谱功率之和的指数平滑，旧值占 0.8。投影算子先逆变换，清掉后半段，再正变换，避免循环卷积污染。M5 单独运行时域 VSS-NLMS，基础步长 0.45，倍率由并行前台误差与麦克风能量比截到 0.05–1，属于额外对照。所有自写方案沿用旧门控，播放功率太低或麦克风功率超过播放四倍时冻结更新。

旧版 M0 用同一段的后台累计误差决定是否复制窗口末的权重。M1 起先保存一份候选，在**接下来的窗口**只计分不学习。令前台、冻结候选、麦克风的累计能量为 A、P、C。当活动块足够，且 P 小于 0.94A 和 0.95C，才在下一块切换。P 小于 0.74A 时额外记一次强更新。它是路径变化的代理，增益和反射两组都出现了没有强更新也能逐步恢复的情况。

为什么这能减轻双讲干扰？若候选固定，近端和远端独立，比较两份误差能量时共同的近端平方项抵消，但有限样本中的交叉项还在。窗口越短越快，也越容易碰巧胜出。

M2 开始对候选做稀疏投影。将四个频域分区还原为 512 个时域抽头，取绝对值的上中位数，假设大部分抽头是以零为中心的近似高斯扰动。

~~~cpp
double threshold=max(.012,5.5*1.4826*v[L/2]);
for(auto& x:h)if(abs(x)<threshold)x=0;
install(probe,h);
~~~

1.4826 来自标准正态绝对值中位数的倒数。这里没有估计非零中心，常数 5.5 是实验选择。只剪候选，不动正在播放的前台。校验的窗口结束后才安装，不回填已经输出的声音。

## 4 · 发现与恢复之间差了近半秒

种子 712，原 shift。第一列时间是 8.30 秒后首次强更新的块末，第二列是连续两个 128 ms 窗口通过 10 dB 门槛时的第二个窗末。

|线性方案|强更新 ms|恢复 ms|7–11 s 目标 SNR / dB|
|---|---:|---:|---:|
|M0 上篇双滤波器|未定义|未达|7.88|
|M1 冻结候选|276|未达|7.47|
|M2 加稀疏投影|276|768|9.21|
|M3 强更新后两窗提速，低误差降速|276|768|9.19|
|M4 在 M3 上强更新后清空后台权重|276|896|8.76|
|M5 时域变步长对照|未定义|未达|2.38|
|M6 稀疏候选，64 ms 窗，固定倍率 1.55|148|640|11.52|

M6 在 8.448 秒做出强更新，到 8.940 秒才通过恢复门槛。两者间隔 492 ms，其中包含确认所需的观测窗。M6 同时改变了窗长和步长，无法把收益单独归因于其中一个。M1 的负结果也值得留着，冻结验证本身增加了等待时间。

恢复判据为 $10\log_{10}(\sum echo^2/\sum(y-s)^2)$。分母包含噪声和目标失真，依赖已知真值，不是在线 ERLE。窗从变化点开始互不重叠，只统计 11 秒前的完整窗，未达不填 0。回放折线则每 8 ms 刷新过去 128 ms 的值。双讲 SNR 用同一分母，分子换成目标功率。完整 AEC3 在这条样例为 1.94 dB，近端是有色噪声，不能用这个数给真实通话质量排名。

## 5 · 先把模型最喜欢的条件拿掉

|场景，种子 712|M0 双讲 SNR|M6 双讲 SNR|
|---|---:|---:|
|仅近端开口|35.55|35.93|
|路径增益乘 1.6|11.00|17.04|
|整体增加 80 点延迟|7.94|11.81|
|仅换反射位置|11.09|17.74|
|插值模拟 300 ppm 漂移|6.65|9.03|
|新路径叠加稠密尾部|7.05|5.89|
|本地录音构造的半合成双讲|3.44|6.62|

三个种子 712、1501、1502 中，shift 的 M6 首次强更新都是 148 ms，恢复为 640、640、512 ms。talk 在观察的两秒中均无强更新。dense 三次都比 M0 差，M6 都没过恢复门槛。许多小抽头在稠密房间里恰好是真实反射。下一步值得让稀疏与完整候选在同一验证窗竞争。漂移组也没有过门槛，固定长度滤波器没有解决持续的采样偏差。

voice 取播放前 15 秒与 19–23 秒麦克风片段循环，各乘 0.5，重新卷积。这里只公开数值。far 没有近端，不报告目标 SNR。

## 6 · 在本地重跑

Windows x64，Python 3、NumPy、MinGW g++。按 [AEC 04](../AEC04/README.md) 构建带模式参数的 AEC3，假定路径为 lab03/build/aec3_test.exe。从仓库根目录运行。

~~~bat
g++ -O3 -std=c++14 AEC05/change.cpp -o lab03/change.exe
g++ -O3 -std=c++14 AEC04/tail.cpp -o lab03/tail.exe
cd AEC05
python suite.py ../lab03/change.exe ../lab03/tail.exe ../lab03/build/aec3_test.exe ../lab03/output05
python replay.py ../lab03/output05
~~~

不提供私有录音时生成 210 行并覆盖 metrics.csv。要追加半合成组，在 suite.py 命令末尾加上上篇 real/pair.bin 的路径。请使用独立输出目录，避免覆盖旧的 mdf3.bin。mNpost 代表同一个线性版本串联 Q6，w 为完整 AEC3，两者补偿 128 点。early 和 late 为变化后前 512 ms 与之后到 11 秒的回声对误差比。alert 只查变化后两秒，over 统计满幅点。回放生成器只接收可重建的 shift712，先校验输入再内嵌音频。完整运行的 225 行均无满幅点。尚未在 RK3588 上测实时负载。
