r"""
从运动信号检测完整跳动周期 —— 跳动检测模块（已整合进主项目）
输入：motion_signal*.csv（包含 time_s, motion_raw 两列）
输出：beats*.csv（包含 sample_index, beat_time_s 两列，sample_index 从 0 开始）

核心思路：
  1. 抑制视频起始抖动（默认忽略前 0.2 s）；
  2. 通过自适应显著度（prominence）与最小峰间距（min_distance_s），
     过滤掉基线小波动以及每次收缩后约 0.35–0.45 s 出现的舒张副峰，避免双峰重复计数；
  3. 同时返回疑似舒张副峰与过滤掉的候选峰摘要，便于人工核对与误差分析。

用法：
  1. 直接运行（默认处理 results/motion_signal_real.csv）：
     .\.venv\Scripts\python.exe detect_beats.py
  2. 指定输入与输出路径：
     .\.venv\Scripts\python.exe detect_beats.py results\motion_signal_real.csv results\beats_real.csv
  3. 作为模块导入调用：
     from detect_beats import detect_beats_from_csv
"""
import csv
import sys
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks

from report_results import read_motion_signal


def detect_beats_from_arrays(
    times,
    motions,
    min_distance_s=0.8,
    prominence_ratio=0.45,
    ignore_start_s=0.2,
    smooth_window=1,
):
    """
    从时间和运动量序列中识别完整跳动周期（收缩主峰）。

    参数：
        times            : 严格递增的时间列表（秒）
        motions          : 对应每一帧的相对运动量列表
        min_distance_s   : 相邻两次有效跳动的最小时间间隔（秒），用于抑制收缩/舒张双峰重复计数
        prominence_ratio : 自适应显著度比例（占 峰值-基线 振幅的比例），用于过滤低幅噪声与舒张副峰
        ignore_start_s   : 忽略视频开头的起始抖动时长（秒）
        smooth_window    : 可选滑动平均窗口大小（1 表示不平滑，保持原始峰值时刻不偏移）

    返回：
        dict，包含：
          - beats: [{"sample_index": int, "beat_time_s": float, "motion_raw": float}, ...]
          - relaxation_peaks: 每次主峰后 0.25–0.65 s 内识别到的舒张副峰列表（供双峰对比核查）
          - fps: 估算采样率（Hz）
          - baseline: 基线运动量（第 25 百分位）
          - prominence_threshold: 本次实际使用的显著度阈值
          - min_distance_samples: 本次实际使用的最小间距帧数
    """
    arr_t = np.asarray(times, dtype=float)
    arr_m = np.asarray(motions, dtype=float)
    if len(arr_t) < 3:
        raise ValueError("运动信号数据点不足，无法检测跳动周期。")

    dt = float(np.median(np.diff(arr_t)))
    if dt <= 0:
        raise ValueError("时间间隔无效，无法估算采样率。")
    fps = 1.0 / dt

    # 可选轻度平滑（默认窗口为 1，直接保留原始陡峭收缩峰的精确时刻）
    if smooth_window > 1:
        kernel = np.ones(smooth_window, dtype=float) / smooth_window
        signal = np.convolve(arr_m, kernel, mode="same")
    else:
        signal = arr_m

    baseline = float(np.percentile(signal, 25))
    peak_span = float(signal.max() - baseline)
    if peak_span <= 0:
        raise ValueError("运动信号几乎恒定，未检测到明显起伏。")

    prom_threshold = prominence_ratio * peak_span
    min_dist_samples = max(1, int(round(min_distance_s * fps)))

    # 1. 检测主收缩峰（完整跳动周期）
    raw_peaks, _ = find_peaks(signal, prominence=prom_threshold, distance=min_dist_samples)
    valid_peaks = [int(i) for i in raw_peaks if arr_t[i] >= ignore_start_s]

    beats = [
        {
            "sample_index": idx,
            "beat_time_s": round(float(arr_t[idx]), 4),
            "motion_raw": round(float(arr_m[idx]), 2),
        }
        for idx in valid_peaks
    ]

    # 2. 辅助标注主峰后 0.25–0.65 s 内的舒张副峰（不计入跳动次数，仅作双峰对照解释）
    secondary_prom = max(0.15 * peak_span, 1.0)
    sec_dist = max(1, int(round(0.25 * fps)))
    all_sub_peaks, _ = find_peaks(signal, prominence=secondary_prom, distance=sec_dist)
    main_set = set(valid_peaks)
    relaxation_peaks = []
    for idx in all_sub_peaks:
        idx = int(idx)
        if idx in main_set or arr_t[idx] < ignore_start_s:
            continue
        t_val = float(arr_t[idx])
        if any(0.25 <= (t_val - float(arr_t[m])) <= 0.65 for m in valid_peaks):
            relaxation_peaks.append({
                "sample_index": idx,
                "time_s": round(t_val, 4),
                "motion_raw": round(float(arr_m[idx]), 2),
            })

    return {
        "beats": beats,
        "relaxation_peaks": relaxation_peaks,
        "fps": fps,
        "baseline": baseline,
        "prominence_threshold": prom_threshold,
        "min_distance_samples": min_dist_samples,
    }


def save_beats_to_csv(beats, output_csv):
    """按团队约定接口导出跳动时间 CSV：sample_index（从 0 开始）, beat_time_s（秒）。"""
    output_csv = Path(output_csv)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(output_csv, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["sample_index", "beat_time_s"])
        for item in beats:
            writer.writerow([item["sample_index"], f"{item['beat_time_s']:.4f}"])


def detect_beats_from_csv(
    motion_csv_path,
    output_csv_path,
    min_distance_s=0.8,
    prominence_ratio=0.45,
    ignore_start_s=0.2,
):
    """读取运动信号 CSV，检测完整跳动周期并导出标准格式 beats CSV。"""
    times, motions = read_motion_signal(motion_csv_path)
    detection = detect_beats_from_arrays(
        times,
        motions,
        min_distance_s=min_distance_s,
        prominence_ratio=prominence_ratio,
        ignore_start_s=ignore_start_s,
    )
    save_beats_to_csv(detection["beats"], output_csv_path)

    print(f"运动信号文件：{motion_csv_path}")
    print(f"估算采样率：{detection['fps']:.2f} fps，采样点数：{len(times)}")
    print(
        f"检测参数：min_distance={min_distance_s:.2f} s ({detection['min_distance_samples']} 帧), "
        f"prominence_threshold={detection['prominence_threshold']:.1f}, "
        f"ignore_start={ignore_start_s:.2f} s"
    )
    print(f"识别完整跳动周期数：{len(detection['beats'])} 次")
    print(f"识别并过滤的疑似舒张副峰：{len(detection['relaxation_peaks'])} 个")
    print("跳动时刻（秒）：", [b["beat_time_s"] for b in detection["beats"]])
    print(f"跳动时间已保存到：{output_csv_path}")
    return detection


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent
    if len(sys.argv) >= 2:
        in_csv = Path(sys.argv[1])
    else:
        in_csv = project_dir / "results" / "motion_signal_real.csv"

    if len(sys.argv) >= 3:
        out_csv = Path(sys.argv[2])
    else:
        stem = in_csv.stem.replace("motion_signal_", "")
        out_csv = project_dir / "results" / f"beats_{stem}.csv"

    detect_beats_from_csv(in_csv, out_csv)
