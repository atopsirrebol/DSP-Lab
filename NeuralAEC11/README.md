# Neural AEC 手记 11 · 计算只要 0.25 ms，为什么还要等 48 ms？

[下载独立交互页](https://github.com/atopsirrebol/DSP-Lab/raw/refs/heads/main/NeuralAEC11/index.html) · [实测 CSV](results.csv) · [C++ 入口](main.cpp) · [上篇的路径突变实验](../NeuralAEC10/README.md)

把一小段语音送进程序，第一次什么也没收到。第二块、第三块依旧如此。等到第四块，耳机才有可能播出第一块。这时看计时器，典型的计算耗时只有四分之一毫秒。剩下的时间去了哪里？

![每块耗时](cover.svg)

## 先在浏览器里找一次跳变

下载 HTML 在本地打开。选「线性回声」，点图中央暂停，拖动到 3 秒附近。参考与麦克风之间的直达延时由 64 点切到 240 点，换算成时间是 4 ms 到 15 ms。看白线经过橙线时，锁定延时、快路和学习率怎么变。切换「强失真」再看一次。

这两条样例标出变化的块起点分别在 **3.008 s 和 3.088 s**。块起点只描述音频坐标，判定还要等这一块采完。线性样例与强失真样例的语音也不同，不能把 80 ms 的差值全部归因于失真。要单独研究失真，请回到上篇的成对实验。

## 01　移植哪一条链路

基准是 [Fast(buffered=True)](../NeuralAEC10/tracker.py)，保留事件回看，沿用 [07 的神经残余抑制权重](../NeuralAEC07/res.onnx)。自适应前端采用 09 的双滤波器加 10 的快路。未启用可选的系数平移 transfer。本篇检验换语言之后的行为和开销，未重新训练模型。

~~~text
输入线程 → SPSC × 32 → 单一 DSP 状态所有者 → SPSC × 32 → 输出线程
                          │
             慢路与快路选择 → STFT → GRU → WOLA → 限幅与事件增益
~~~

**慢路。** [dsp.hpp](dsp.hpp) 用 16 个 256 点分区覆盖 256 ms，512 点 FFT 做重叠保留。前景负责输出，背景学习，连续胜出后交叉淡入，恶化时回滚。忽略保护门控时，每个频点的背景增量正比于

$$\Delta H_p=\mu\,\mathcal P\left(\frac{w_p X_p^* E}{\epsilon+\sum_q w_q|X_q|^2}\right).$$

投影 $\mathcal P$ 把梯度逆变换，清掉后半段，再变回频域。少做这一步会允许循环卷积尾部绕回。FFT 构造时缓存位反转表和旋转因子，512、1024 和 2048 三种长度复用同一模板。

**快路。** [tracker.hpp](tracker.hpp) 对预加重参考做 769 个候选延时的归一化相关，每个候选要算 255 点内积。前缀和复用能量，AVX2 一轮累加四个 double，AArch64 NEON 一轮两个，末尾单独处理。强候选连续出现且 GCC-PHAT 支持才切换延时，稳定峰用最近 63 块的回归斜率跟踪漂移。分数峰值插值对近乎平坦的分母做保护。

把对齐参考和压缩后的参考组成 $A=[x_\tau,s\tanh(x_\tau/s)]$，用二阶正规方程 $(A^TA+\lambda I)g=A^Td$ 拟合麦克风。拟合差或相关低时保护近端并冻结快路系数。确认变化后步长可升到 0.94。双讲标志是启发式判断，可能把失配也认成近端说话。

**神经后端。** [engine.hpp](engine.hpp) 将参考、麦克风、残差和估计回声各压成 32 个频带，归一化并取对数。ONNX Runtime CPU 会话预热一次后清空状态，输入形状为 [1,1,128] 和 [1,1,48]，输出 32 个增益、近端概率 $p$ 和下一隐状态。每带使用 $g'=g+0.75p^2(1-g)$，近端概率高时保留更多残差。应用层复用张量，ORT 内部和操作系统仍可能分配或调度。

## 02　从第一块推导等待时间

1024 点 Hann 窗每 256 点滑动一次。合成时把每帧乘窗后叠加，再逐点除以重叠窗平方和。首尾使用镜像延拓。第 0 块要等最后一个覆盖它的窗到齐，即第 4 次 push 才发出。第一块本身需要采集 16 ms，再等 3 块共 **48 ms**。因此从流开始到第一块可交付约需 64 ms 加运算、排队和设备开销。还没计入声卡播放缓冲。

这也给了突变检测器回看两块的机会，确认事件后可以改写尚未发出的增益。尾部调用一次 flush 排空 3 块。短于 3 块的输入先补足，WAV 桥按原始样本数裁回。每条独立流创建新引擎，避免把上一段的隐状态带进来。

[ring.hpp](ring.hpp) 的生产者先写槽，再 release 发布写指针。消费者 acquire 读取该指针才看数据，读完以同样方式归还空间。仅支持单生产者、单消费者。索引分开对齐，容量为 2 的幂。队满时 try_push 直接失败。命令行封装为保序会睡眠 100 μs 后重试，满队列可积压 512 ms。原生设备回调中应立刻返回并记录丢块，在工作线程重建同步状态。当前版本提供软实时管线，未提供硬实时保证。

## 03　用同一段录音做回归

Windows x64，Core Ultra 9 185H，MSVC 19.44 Release，ORT 1.23.2 CPU。历史录音 770990 点，约 48.19 秒。Python 一轮，两个 C++ 构建各三轮交替执行，每轮重置状态。普通版关闭手写 SIMD，编译器仍可优化。AVX2 构建也改变编译器目标，差异不能全部归给手写内积。

|版本|中位数 μs|P95 μs|最慢 ms|超过 16 ms|计算 RTF|整段进程中位耗时|
|---|---:|---:|---:|---:|---:|---:|
|Python|733.25|1698.69|22.98|1 / 3012|0.0530|未计|
|C++ 普通|303.40|675.00|6.98|0 / 9036|0.0202|1.851 s|
|C++ AVX2|254.30|576.48|42.16|1 / 9036|0.0176|1.994 s|

计时包围每次 push，RTF 为平均耗时除以 16 ms。排队、文件读写、模型启动和尾部 flush 只计入 C++ 整段进程耗时。AVX2 中位数比 Python 快约 2.88 倍，但整段比普通版多花约 143 ms。一次长尾超过两个块周期。这里没采集调度追踪，无法把原因归结到 CPU、磁盘或 ORT，也不能从一次超预算推断出声卡丢帧。

|输入|C++ AVX2 与 Python 最大样本差|输出一致性 SNR|三项标志不一致块数|
|---|---:|---:|---:|
|历史录音|1.56e−7|140.18 dB|0|
|线性跳变|1.49e−8|121.30 dB|0|
|压力样例|1.49e−7|138.15 dB|0|
|强失真跳变|7.45e−9|133.50 dB|0|

一致性 SNR 用 $20\log_{10}(\|y_{py}\|/\|y_{py}-y_{cpp}\|)$，与语音质量评分含义不同。逐块检查双讲、突变、快路标记。历史录音有 7 次变化标记，未提供物理移动真值。3–16 秒远端段两端系统衰减均为 **55.71136 dB**，包括后处理。CSV 中两条公开跳变样例只取 3–3.25 秒，压力样例留空。录音和逐块私人数据均留在本机。

## 04　动手运行

从仓库根目录进入 NeuralAEC11。准备 CMake 3.18+、C++17 和匹配架构的 [ONNX Runtime 1.23.2 CPU SDK](https://github.com/microsoft/onnxruntime/releases/tag/v1.23.2)，ORT_ROOT 指向含 include 和 lib 的目录。Python 仅负责音频桥、评测和网页服务。

~~~powershell
cd NeuralAEC11
python -m pip install numpy soundfile sounddevice onnxruntime==1.23.2
cmake -S . -B build -A x64 -DORT_ROOT=D:/sdk/onnxruntime-win-x64-1.23.2 -DAVX2=ON
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
$exe = 'build/Release/aec11.exe'
python -B smoke.py $exe demo.wav
python -B monitor.py --exe $exe --input demo.wav --output clean.wav
~~~

打开 http://127.0.0.1:8811/ ，结束按 Ctrl+C。demo.wav 为确定性噪声、延迟切换和近端干扰，已有同名示例会被覆盖。输出 WAV 需用新文件名。处理自有双通道 WAV 时左参考、右麦克风，16 kHz。加 --offline 跳过限速与网页。旧 CPU 去掉 AVX2 开关。Windows 需匹配的 DLL 和 exe 同目录，构建脚本自动复制，避免误载系统旧版本。

[测试](tests.cpp) 覆盖空满边界、百万次并发传输、FFT 单频峰与逆变换、非整向量内积。[四通道自检](smoke.py) 检查 1、769、95999、96000 点并对最长输入比较 Python。重跑文章需先按手记 01 和 05 准备 pair.bin，使用仓库外的临时目录。以下命令会更新 CSV 和网页内嵌数据。没有私有 compare/0 时去掉 --archive，并使用空临时目录。

~~~powershell
cmake -S . -B plain -A x64 -DORT_ROOT=D:/sdk/onnxruntime-win-x64-1.23.2 -DSCALAR=ON
cmake --build plain --config Release
Copy-Item plain/Release/aec11.exe plain/Release/scalar.exe
python -B reference.py D:/scratch/na01 D:/scratch/na05 D:/scratch/test11 --archive
python -B bench.py D:/scratch/test11 plain/Release/scalar.exe $exe
python -B embed.py D:/scratch/test11
~~~

## 05　搬到 RK3588 和 XVF3800

Linux ARM64 用同架构 ORT CPU 库，安装系统 PortAudio、libsndfile 及以上 Python 音频依赖。先验证 CPU 版，暂未使用 NPU。以下为待实机验证的部署步骤。

~~~bash
export ORT_ROOT=$HOME/onnxruntime-linux-aarch64-1.23.2
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DORT_ROOT="$ORT_ROOT"
cmake --build build -j2
ctest --test-dir build --output-on-failure
python3 monitor.py --list
# 仅作参数示例，须先验证设备号和通道含义
python3 monitor.py --device 5 --channels 4 --ref 2 --mic 0
~~~

用主板 USB 音频口连接主机。先低音量播放已知脉冲或语音，分别检查各路。数字回放参考应与播放序列匹配，关掉外部音箱后仍存在；原始单麦的声学回声应随音箱静音明显消失。确认后填写从 0 开始的通道号。**四通道枚举无法证明存在同步参考。** 如果只有四路原始麦，需额外取得同步播放数据，或先将已对齐的参考与原始单麦做成双通道 WAV。当前桥不自动生成硬件回采，不跨声卡同步，不做重采样。采集溢出会终止流。板载已消回声的输出应留作对照。

[监视器](monitor.py) 只监听本机，浏览器每约 150 ms 读取最近 6 秒数值，不传 PCM。远程板可用 SSH 本地端口转发。接其他程序时，[入口](main.cpp) 每块读 256 对小端 float64，顺序为参考、麦克风。每包写 304 个小端 float32，前 16 项依次为块号、计算微秒、三路功率、锁定延时点数、漂移 ppm、置信度、步长、双讲、突变、快路、近端概率、相干性、前景事件、观测峰，随后 32 个频带 dB 和 256 点单声道输出。块号以 float32 传输，连续超过 2²⁴ 块前应重启或升级协议。

离线交互数据取自 [Mini LibriSpeech](https://www.openslr.org/31/)，原始 [LibriSpeech](https://www.openslr.org/12/) 作者 Vassil Panayotov 等，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，经过截取、房间模拟、失真处理和统计。