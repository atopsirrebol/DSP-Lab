# MATLAB R2024b 复现日志

在独立工作副本中测试。八个目录共 174 个 m 文件，大部分是子函数。按脚本入口归纳，成功指运行返回，不能据此判断音质和数值正确性。部分代码有第三方版权，仓库只提供运行记录和原创 Python 教学实验。

|模块|成功的入口与配置|局限|
|---|---|---|
|AEC|voip_pipeline_16k，另开 nrEnable 和 agcEnable，加入 agc 目录跑通 3A|默认开启 AEC 和 AES，默认关闭 NR、AGC。两次配置应分别保存|
|AGC|AgcSnrTest、AgcProcess、适配后的 AgcTest|缺 loadFbCoef 等依赖，加入 aec 目录，以 NoiseEstSimple(x,10) 替代缺失 NoiseEst，未证明等价|
|NS+DRC|nr_drc、nr_drc_trans_48k、aec_nr_drc|第一项改用合成输入，后两项用包内 WAV|
|BF|BFTest_final、gscbf_eq_nenr_drc、两种采样率的 bf_wnr_eq_nr_drc_shaoyin|固定波束示例默认双麦 20 mm。GSC 和 8 kHz 用模拟输入。8 kHz 权重从 gen_transferfunction/mat 补齐。禁用了外部 exe 调用，测试默认分支|
|BF 工具|WeightGenerator、WeightGenerator_8k、hweight_to_mat、gen_transferfunction 下的 params_fprintf 和 params_fprintf_fix|8 kHz 用合成延迟噪声，定点脚本补入 mat 搜索路径|
|BSS|AuxIVA-ISS 和 ILRMA 两份 main|分别 30 与 100 次迭代，使用包内混合音频。无独立干净真值评分|
|CDR|dualchannel_cdr_demo、demo_cdr_dereverb_src、printf_cnn|第一项使用 waitbar，常规 MATLAB 成功，无 JVM 模式报错|
|去混响|WpeTest、SpecSubDereverbTest、T60EstimatorTest|替代输入，不能用来报告真实房间 T60|
|风噪|WndTest、WnrTest、Wnr2Test、WnrScTest、WnrCorrTest_version1、适配后的 Wnr4Test|输入均为合成。四麦脚本以 WnrSc 替代 WnrSc_backup，并补写逐帧归一化功率谱的香农熵替代 SpeechEntropy，未验证阈值匹配|

### AEC 对照

包内远端参考和近端麦克风各 770990 点，16 kHz。默认处理后的线性输出和带 AES 输出各 771840 点。用 PCM16 计算整段 RMS，麦克风 −19.37 dBFS，线性输出 −23.84 dBFS，带 AES 输出 −25.67 dBFS。线性输出与包内预存结果逐样点一致，AES 输出未完全一致。帧补齐和滤波器延时要求先对齐信号，整段电平差不能当作 ERLE。

### 仍缺少的依赖

- dereverb/test_impro_wpe 缺 dual_mic_enhancement。保留 WpeTest 为独立基线。
- bf/multiple_fixed_bf 的 printf_weight、printf_weight2 分别缺 weight_dma_case4_3_0_90_2_17_10.mat 与 weight_fb1_5_0_3_40_10.mat。
- bf/transfer_bf 根目录的 params_fprintf 缺 test_yanjing2_h.mat。它与子目录的同名入口不同。

### 复现注意

单独切到各目录，避免全树加入路径引起同名函数覆盖。合成输入使用 4 秒扫频，2 秒处改变幅度并加独立噪声。WPE 叠加延时 60 ms、幅度 0.5 的副本。风噪叠加一阶低通噪声。部分脚本使用其降采样版本。不要把替代文件名当作真实场景标签。原版资料和这些适配脚本未随公开版分发。
