# 复现实验

以下命令从完整的 DSP-Lab 根目录运行。需要 Python 3、NumPy、MinGW g++、VS 2022 x64 开发者命令行中的 MSVC、Ninja 和 CMake。实测 Windows x64，支持 AVX2。请使用全新的本地副本，命令会写入实验目录。不要把录音和临时二进制文件提交到仓库。

## 一次构建，保留两份可执行文件

在 VS 2022 x64 Native Tools Command Prompt 里运行。上游代码的许可见 [WebRTC 许可](../AEC02/WEBRTC-LICENSE.txt)。instrument.py 会修改临时源码目录并检查替换点，每份新检出只运行一次。原始和插桩版的命令行参数不同。

~~~bat
mkdir lab03
git clone https://github.com/Enaium/webrtc-aec3 lab03/vendor
git -C lab03/vendor checkout 4252234fc2101396d30820ada8c9fc28050cc697
git -C lab03/vendor apply --ignore-space-change ../../AEC02/msvc.patch
copy AEC02\runner.cc lab03\vendor
cmake -G Ninja -S lab03/vendor -B lab03/build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTS=ON
cmake --build lab03/build -j 6
copy lab03\build\aec3_test.exe lab03\original.exe
python AEC03/instrument.py lab03/vendor
cmake --build lab03/build -j 6
copy lab03\build\aec3_test.exe lab03\probe.exe
g++ -std=c++14 -O3 AEC02/compare.cpp -o lab03/bench.exe
g++ -std=c++14 -O3 AEC03/post.cpp -o lab03/post.exe
cd lab03
~~~

## 没有录音也可以跑

下面三行仅需合成数据。第一行重新生成独立验证用的 24 条记录，第二行复制文章开发数据供绘图，第三行重画两张图。独立验证没有读取录音。直接看文章附带数据时，只需要在 AEC03 下运行 python charts.py。

~~~bat
python ../AEC03/validate.py held bench.exe post.exe probe.exe
copy ..\AEC03\metrics.csv .
python ../AEC03/charts.py
~~~

## 完整回放

仍在 lab03 下，提供与第 02 篇相同的两路本地录音，替换 far.wav、mic.wav。须为对齐等长 16 kHz 单声道 PCM16。下面的循环用于交互式 cmd，保存为批处理时将 %i 改为 %%i。真实录音没有随仓库分发，替换录音会改变结果，固定窗口要求长度至少 48 秒。

~~~bat
python ../AEC02/prepare.py far.wav mic.wav real original.exe
python ../AEC02/fixture.py synth original.exe
python ../AEC03/cases.py real
python ../AEC03/run.py probe.exe real synth weak shift speech late
for %i in (real synth weak shift speech late) do bench.exe %i
for %i in (real synth weak shift speech late) do post.exe %i
python ../AEC03/measure.py real synth weak shift speech late
python ../AEC03/charts.py
~~~

每种方法单独启动或重置状态。run.py 对有原版文件的 real 和 synth 检查 W0 与 original.exe 输出逐字节相同。AEC3 输入 S16 浮点尺度，输出除以 32768。沿用上篇测得的 128 点延迟补偿，P 系列因窗口拼接也补偿 128 点。MDF 基线按输入时间索引。末尾补零不计入评分。measure.py 校验 P0 完美重构、长度和有限性。每个路径文件夹中 w0.bin、p10.bin 等是本机字节序 float64，未裁掉延迟或末尾填充，不能直接按 PCM16 播放。

## 怎样读 CSV

metrics.csv 包含 6 个场景 × 23 个配置。real 行的四列依次为 3–16、26–44、46–48 秒电平衰减及 19–23 秒输出减麦克风的 RMS dBFS。其余行分别为 2–5 秒衰减、5.1–6.9 秒近端 SNR、7–11 秒与 8–10 秒双讲 SNR。late 没有近端单讲，第二项留空。over 是写入音频文件前达到或超过满幅的点数。

- synth 是上篇的种子 612。weak 把近端幅度乘 0.18。shift 在 8.3 秒变更路径。speech 使用本地录音前 15 秒的参考及 19–23 秒麦克风片段循环构造可追踪的目标，不能把该片段称为无噪干声。late 在双讲开始时才引入弱近端。后三个字母标签只在该实验内使用。
- mdf3 是前后台双滤波器，mdf4 是上篇宽带后级。W0–W9 对应正文中的十个 AEC3 开关。P0 单位增益，P1 全频增益，P2 局部增益，P3 加全局保护，P4 混合强抑制，P5 加瞬时保护，P6 使用泄漏下包络，P7 加慢速约束，P8 引入近端历史，P9 按瞬时历史低值启用相对保护，P10 要求持续收敛证据。
- validation.csv 在参数固定后用另一条合成路径生成，3 个种子 × 2 档近端 × 4 种处理。atten_db 为 2–5 秒总衰减，snr_db 为 7–11 秒双讲 SNR。没有做人声质量的主观测试。
- 对同一信号窗口，衰减是 10 log10(麦克风能量 / 输出能量)，SNR 是 10 log10(目标能量 / 输出减目标的误差能量)。按每次录音累计能量后转 dB，跨种子等权平均。图中数值来自 CSV，最后一位可能有舍入差异。
