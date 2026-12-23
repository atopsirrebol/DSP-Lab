# 复现 AEC 06

## 只看结果

[下载 index.html](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/AEC06/index.html)，保存后用浏览器打开。无需服务器、麦克风、网络或第三方 JS。默认展示录音的延迟跳变。选择「合成」后才有独立音频播放器。交互页用 606 号种子展示每种合成场景，统计表包含所有种子。

## 只跑自写算法

使用 Python 3、NumPy 和带 C++14 的 g++。以下是 Windows 命令，从仓库根目录开始。使用新的临时目录，脚本会覆盖同名结果。不要把私有输入、输出或上游检出推到 GitHub。

~~~bat
mkdir lab06
g++ -std=c++14 -O3 AEC06/align.cpp -o lab06/align.exe
g++ -std=c++14 -O3 AEC04/tail.cpp -o lab06/tail.exe
cd lab06
python ../AEC06/holdout.py check align.exe
~~~

这会在 lab06 写入 holdout.csv，check 下只保留最后一组输入与轨迹。对齐程序也可独立执行 align.exe DIR。DIR 内放 pair.bin，16 kHz，交错 [播放, 麦克风]，本机 float64，归一化到 ±1，长度为 128 帧的整数倍。输出 a0.bin 至 a7.bin 是单声道 float64，无额外帧移，另有 trace.csv。最后不足一块会丢弃。本程序为了对照，重复执行八套 MDF，且有文件 I/O，不能拿整批运行时当作单算法实时开销。

## 构建 WebRTC 对照

从仓库根目录在 VS 2022 x64 Native Tools 命令行运行。使用 Ninja、CMake、MSVC 和 MinGW g++，本次在 Windows x64 上运行。按顺序对一次性源码目录各打一次补丁。已按上一节编译的两个自写程序可以复用。

~~~bat
git clone https://github.com/Enaium/webrtc-aec3 lab06/vendor
git -C lab06/vendor checkout 4252234fc2101396d30820ada8c9fc28050cc697
git -C lab06/vendor apply --ignore-space-change ../../AEC02/msvc.patch
copy AEC02\runner.cc lab06\vendor
cmake -G Ninja -S lab06/vendor -B lab06/build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTS=ON
cmake --build lab06/build -j 6
copy lab06\build\aec3_test.exe lab06\original.exe
python -X utf8 AEC03/instrument.py lab06/vendor
python -X utf8 AEC04/probe.py lab06/vendor
python -X utf8 AEC06/instrument.py lab06/vendor
cmake --build lab06/build -j 6
~~~

原版和插桩版接口不同。原版只接受输入和输出文件名。插桩版另接模式号，标准输出每行依次为内部采集块序号、控制器目标块数（−1 为暂缺）、原始检测标志、时延变化事件。W16 切断向下游传递但照常记录原始标志，W19 强制的是后级配置。W8 沿用第三篇插桩，估计器仍在运行。W1 只把最终低带抑制增益置一，仍有上游选路和变换。上游许可见 [WebRTC LICENSE](../AEC02/WEBRTC-LICENSE.txt)。

## 完整流程

以下在仓库根目录开始，数据和生成物都放在 lab06。建议留出 2 GB 以上空间。每次使用新的 runs，避免扫到其他实验目录。

~~~bat
cd lab06
copy ..\AEC06\view.tpl .
python ../AEC06/scenes.py runs build/aec3_test.exe
python ../AEC06/measure.py runs align.exe
python ../AEC06/cascade.py runs tail.exe
python ../AEC06/holdout.py check align.exe
python ../AEC06/build.py runs
python ../AEC06/verify.py runs
~~~

无录音的默认流程会生成 225 条主记录、30 条级联记录、18 条独立复测和 5 个可交互场景。误锁示例图 delay.svg 只在有 fixed80 数据时生成。仅重算已有结果可把 measure.py 的第二个参数换成减号。verify.py 为这套固定测试做回归断言，换输入后需检查满幅、长度及各指标。

### 可选的私有录音

把上面的 scenes.py 命令替换成下面两行。需要两份等长的 16 kHz 单声道 PCM16 文件，至少 48 秒。用本地路径替换示例文件名。

~~~bat
python ../AEC02/prepare.py far.wav mic.wav real original.exe
python ../AEC06/scenes.py runs build/aec3_test.exe real/pair.bin
~~~

原始实验共 770990 个有效样本，另有块对齐填充。原样组满幅检查和事件统计上限按这一长度设定，其他个人录音应按 length.txt 调整。若已按手记 02、04 产生 real/aec3.bin、real/mdf3.bin、real/q6.bin，还可运行 python ../AEC06/verify.py runs real，做三个精确二进制回归检查。不同编译器、浮点优化和目标指令集可能改变逐字节结果。

## 数据字典

- [scenes.py](scenes.py) 定义 10 个录音场景和 5 × 3 个合成场景。original 全长送入处理器，其余用 16 秒有效输入，末尾补零供输出对齐。fixed80、fixed300 固定增加 80、300 ms。jump 在 8 秒从 60 跳到 110 ms。p50、p300、p500、n300 在 80 ms 基础上注入斜率。gap 在 8 秒置零 60 ms 播放参考，保留麦克风。jitter 每 0.5 秒在 80 ms 基础上增加 −20 至 20 ms 的离散偏移，种子 610。它模拟读位置突变，没有模拟真实 USB 数据包调度。
- 合成组后缀 606、607、608。延迟基准另加直达路径 48 点，两条反射再晚 69、220 点。6–11 秒近端和远端同时出现。录音扰动作用于整路麦克风，合成组只移动回声分量。时延变形使用线性插值及左侧零填充。
- [metrics.csv](metrics.csv) 的 all、early、transition、late 分别指 3–16、3–6、8–8.5、12–16 秒。衰减为 $10\log_{10}(\sum d^2/\sum y^2)$，全窗累计后取对数。snr 为已知合成近端 6–11 秒的 $10\log_{10}(\sum s^2/\sum (y-s)^2)$。diff 为原样组 19–23 秒输出减麦克风的 RMS dBFS。W 系列和 Q6 补偿 128 点，A 系列线性输出无需平移。
- mae_samples 是合成组 2–16 秒每 64 ms 记录的块末总时延估计对直达真值的平均绝对误差，包括未锁定和重锁期间。ppm 是 12–16 秒拟合斜率的中位数，没有拟合的 A0–A3 恒为零。jump_ms 为合成跳变后首次落入 1808 ±4 点的时间。未达到或不可用时留空。A0 不估计，未锁定时数值日志记 0。
- events 对自写方案统计首次锁定和重锁，对 W 系列统计时延变化事件，两类语义不同。drift_pct 统计有效输入范围内 AEC3 报告漂移的内部块占比，不是实际漂移百分比。over 是输出绝对值达到 1 的样本数。trace.csv 的 shift 是从下一块起要回看的点数，lag 是未扣余量的估计。
- [cascade.csv](cascade.csv) 只改动对齐策略，两路分别接完全相同的 AEC04 Q6 后处理。[holdout.csv](holdout.csv) 换成种子 3101–3103、2176.35 点基准、+180 和 −420 ppm、五抽头回声以及 20 点加窗 sinc 插值。没有用它重新调参。
- [build.py](build.py) 在打包试听前重建合成输入并检查与运行数据相等。网页只嵌入五个合成场景各六路的 6–11 秒 PCM16 试听片段。真实录音只进入标量轨迹。CSV 与网页显示精度不同。
