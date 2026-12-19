# 心肌细胞跳动识别与定量分析

同济大学工科导论课程项目 · 跳动的奶龙小组

从显微视频的固定区域提取相邻帧灰度差，通过峰值显著度和最小峰间距定位候选搏动。仓库只提供源码和模拟示例，不含实验视频、实测信号或标注。
## 快速开始

以下为 Windows PowerShell 命令，项目使用 Python 3.13 验证。其他系统可将解释器路径改为 .venv/bin/python。中文图表需要微软雅黑或黑体。

~~~powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-lock.txt
.\.venv\Scripts\python main.py
.\.venv\Scripts\python demo.py
.\.venv\Scripts\python main.py --detect results/motion_signal_demo.csv
.\.venv\Scripts\python sensitivity.py results/motion_signal_demo.csv
~~~

若平台没有对应版本的安装包，可另建环境尝试 requirements.txt 的兼容范围。

## 预期输出

直接运行 main.py 使用模拟时刻表 beats_example.csv。demo.py 另生成一条具有五对主副峰的合成曲线。对这条曲线运行 --detect 应检出五个主峰，间隔 2 秒，频率 30 次/分钟。以上数值仅用于检查软件。

sensitivity.py 接受两列数值的 CSV（time_s,motion_raw），扫描 54 种设置，在 results/sensitivity.csv 中记录每组的峰数、峰位是否与默认设置一致以及时间序列。请确保时间严格递增、采样近似均匀。

## 处理自己的视频

~~~powershell
.\.venv\Scripts\python main.py --video sample.avi --roi 400 300 800 600
~~~

ROI 参数依次为左上角 x、y 和宽、高，单位为像素。请根据画面调整，确保选区在视野内。使用不同于 real 的文件名，以免影响主程序的默认输入选择。输入及输出保留在本机。

| 文件 | 用途 |
|---|---|
| extract_signal.py | 视频转灰度，输出 time_s 和 motion_raw |
| detect_beats.py | 默认显著度比例 0.45、最小间距 0.8 秒，排除前 0.2 秒的候选峰 |
| report_results.py | 根据相邻主峰计算统计量并绘图 |
| main.py | 调度视频、运动信号或已有时刻表，支持 --help |
| sensitivity.py | 比较指定信号的主峰索引 |
| test_input_checks.py | 检查 8 种异常输入 |
| smoke_test.py | 合成视频环境测试，与实测数据分开 |

## 测试

~~~powershell
.\.venv\Scripts\python test_input_checks.py
.\.venv\Scripts\python smoke_test.py
.\.venv\Scripts\python main.py --example
~~~

帧差反映区域图像变化，不能直接换算为收缩力。峰位受光照、视野抖动和参数选择影响。项目仅用于课程研究。

## 相关研究

- [Jiang 等，2025，心肌组织收缩同步性](https://doi.org/10.1007/s13770-024-00688-4)
- [Moon 等，2025，心肌细胞运动波形](https://doi.org/10.1364/BOE.542362)
- [Rojek 等，2026，Camystat](https://doi.org/10.1093/cvr/cvag103)

