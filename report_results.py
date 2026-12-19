import csv
import math
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

# 配置中文字体，避免中文标签显示为方块
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def calculate(times):
    """根据严格递增的跳动时间列表（单位：秒）计算跳动统计与节律稳定性指标。"""
    cnt = len(times)
    if cnt < 2:
        print("跳动次数不足，无法计算平均间隔和频率。")
        return None

    ivl = [times[i] - times[i - 1] for i in range(1, cnt)]
    if min(ivl) <= 0:
        print("时间数据有误：存在重复时间或顺序错误，请检查。")
        return None

    print("相邻跳动间隔（秒）：")
    for val in ivl:
        print(f"{val:.2f}")

    evei = sum(ivl) / len(ivl)
    bpm = 60.0 / evei
    min_ivl = min(ivl)
    max_ivl = max(ivl)
    std_ivl = statistics.pstdev(ivl)
    cv_ivl = (std_ivl / evei) * 100.0
    duration_s = times[-1] - times[0]

    return {
        "cnt": cnt,
        "evei": evei,
        "bpm": bpm,
        "min_ivl": min_ivl,
        "max_ivl": max_ivl,
        "std_ivl": std_ivl,
        "cv_ivl": cv_ivl,
        "duration_s": duration_s,
        "intervals": ivl,
    }


def read_motion_signal(motion_csv_path):
    """读取包含 time_s 与 motion_raw 两列的运动信号 CSV，返回 (times, motions)。"""
    times = []
    motions = []
    with open(motion_csv_path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames or []
        for required in ("time_s", "motion_raw"):
            if required not in fieldnames:
                raise ValueError(f"运动信号 CSV 缺少 '{required}' 列，请检查第一行表头")

        for row in reader:
            raw_t = row["time_s"]
            raw_m = row["motion_raw"]
            if raw_t is None or raw_t.strip() == "":
                raise ValueError(f"运动信号 CSV 第 {reader.line_num} 行的 time_s 为空")
            if raw_m is None or raw_m.strip() == "":
                raise ValueError(f"运动信号 CSV 第 {reader.line_num} 行的 motion_raw 为空")

            try:
                t_val = float(raw_t)
                m_val = float(raw_m)
            except (ValueError, TypeError):
                raise ValueError(
                    f"运动信号 CSV 第 {reader.line_num} 行存在无效数值：time_s={raw_t!r}, motion_raw={raw_m!r}"
                )

            if not (math.isfinite(t_val) and math.isfinite(m_val)) or t_val < 0:
                raise ValueError(
                    f"运动信号 CSV 第 {reader.line_num} 行数值超出有效范围：time_s={raw_t!r}, motion_raw={raw_m!r}"
                )
            if times and t_val <= times[-1]:
                raise ValueError(
                    f"运动信号 CSV 第 {reader.line_num} 行时间未严格递增：{t_val} <= {times[-1]}"
                )

            times.append(t_val)
            motions.append(m_val)

    if not times:
        raise ValueError("运动信号 CSV 不包含任何有效数据行")
    return times, motions


def _interpolate_motion(times, motions, target_times):
    """按线性插值获取指定时刻对应的运动量，用于在运动曲线上叠加标注跳动点。"""
    y_vals = []
    idx = 0
    n = len(times)
    for t in target_times:
        while idx < n - 1 and times[idx + 1] < t:
            idx += 1
        if t <= times[0]:
            y_vals.append(motions[0])
        elif t >= times[-1]:
            y_vals.append(motions[-1])
        else:
            t0, t1 = times[idx], times[idx + 1]
            m0, m1 = motions[idx], motions[idx + 1]
            ratio = (t - t0) / (t1 - t0) if t1 > t0 else 0.0
            y_vals.append(m0 + ratio * (m1 - m0))
    return y_vals


def plot_intervals(times, figure_path, title="相邻跳动间隔变化图"):
    """绘制相邻跳动间隔图（含均值线与 ±1 SD 波动带），并保存到指定位置。"""
    ivl = [times[i] - times[i - 1] for i in range(1, len(times))]
    ivlnum = list(range(1, len(ivl) + 1))
    mean_ivl = sum(ivl) / len(ivl)
    std_ivl = statistics.pstdev(ivl)
    bpm = 60.0 / mean_ivl

    fig, ax = plt.subplots(figsize=(8.2, 4.6))

    # 绘制均值参考线和 ±1 SD 稳定带
    ax.axhline(
        mean_ivl,
        color="#E07A5F",
        linestyle="--",
        linewidth=1.6,
        label=f"平均间隔 = {mean_ivl:.2f} s",
    )
    if std_ivl > 0:
        ax.axhspan(
            max(0.0, mean_ivl - std_ivl),
            mean_ivl + std_ivl,
            color="#F2CC8F",
            alpha=0.25,
            label=f"±1 标准差 ({std_ivl:.2f} s)",
        )

    ax.plot(
        ivlnum,
        ivl,
        marker="o",
        markersize=6,
        linestyle="-",
        linewidth=2.0,
        color="#1B4F72",
        label="相邻跳动间隔",
    )

    if len(ivl) <= 20:
        y_offset = max(max(ivl) * 0.04, 0.04)
        for x, y in zip(ivlnum, ivl):
            ax.text(x, y + y_offset, f"{y:.2f}s", ha="center", va="bottom", fontsize=8.5, color="#1B4F72")

    ax.set_title(title, fontsize=13, fontweight="bold", pad=10)
    ax.set_xlabel("跳动间隔序号（第 k 次相邻间隔）", fontsize=10.5)
    ax.set_ylabel("相邻跳动间隔 (s)", fontsize=10.5)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    y_top = max(max(ivl), mean_ivl + std_ivl) * 1.42
    ax.set_ylim(0, max(y_top, 0.5))
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(loc="upper left", frameon=True, fontsize=9)

    summary_text = (
        f"跳动次数: {len(times)} 次\n"
        f"平均频率: {bpm:.2f} 次/分\n"
        f"范围: {min(ivl):.2f} ~ {max(ivl):.2f} s"
    )
    ax.text(
        0.98,
        0.96,
        summary_text,
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=9,
        bbox={"boxstyle": "round,pad=0.45", "facecolor": "#F8F9FA", "edgecolor": "#BDC3C7"},
    )

    figure_path = Path(figure_path)
    figure_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(figure_path, dpi=180)
    plt.close(fig)


def plot_motion_signal(
    motion_csv_path,
    figure_path,
    beat_times=None,
    title="心肌细胞显微视频相对运动曲线",
    zoom_window=(0.0, 5.0),
):
    """
    绘制运动信号全段波形图与局部放大图（默认放大 0–5 s），可选叠加标注跳动时刻。
    """
    times, motions = read_motion_signal(motion_csv_path)
    duration = times[-1] - times[0]
    approx_fps = (len(times) - 1) / duration if duration > 0 else 0.0

    # 纵轴按 10^6 缩放显示（如果量级 >= 1e5），避免科学计数法遮挡标题
    scale = 1e6 if max(motions) >= 1e5 else 1.0
    y_scaled = [m / scale for m in motions]
    y_unit = r"相对运动量 ($\times 10^6$ 灰度差总和)" if scale == 1e6 else "相对运动量 (灰度差总和)"

    fig, (ax_full, ax_zoom) = plt.subplots(2, 1, figsize=(10.5, 6.8), sharex=False)

    # 上图：全段运动曲线
    ax_full.plot(times, y_scaled, color="#1F618D", linewidth=1.2, label="原始运动信号 (motion_raw)")
    if beat_times:
        beat_y = [v / scale for v in _interpolate_motion(times, motions, beat_times)]
        ax_full.scatter(
            beat_times,
            beat_y,
            color="#C0392B",
            s=32,
            zorder=5,
            label=f"核验跳动时刻 (n={len(beat_times)})",
        )
    y_min_val, y_max_val = min(y_scaled), max(y_scaled)
    y_span = max(y_max_val - y_min_val, 1e-6)
    y_lim_full = (y_min_val - 0.08 * y_span, y_max_val + 0.20 * y_span)

    ax_full.set_title(
        f"{title}（共 {len(times)} 条采样，约 {approx_fps:.1f} fps，时长 {times[-1]:.2f} s）",
        fontsize=12.5,
        fontweight="bold",
        pad=8,
    )
    ax_full.set_xlabel("时间 (s)", fontsize=10)
    ax_full.set_ylabel(y_unit, fontsize=9.5)
    ax_full.set_xlim(0, times[-1])
    ax_full.set_ylim(*y_lim_full)
    ax_full.grid(True, linestyle=":", alpha=0.6)
    ax_full.legend(loc="upper right", fontsize=9)

    # 下图：局部放大窗（用于观察单次周期、收缩/舒张双峰与起始抖动）
    z_start, z_end = zoom_window
    z_end = min(z_end, times[-1])
    zoom_t = [t for t in times if z_start <= t <= z_end]
    zoom_y = [y for t, y in zip(times, y_scaled) if z_start <= t <= z_end]

    ax_zoom.plot(zoom_t, zoom_y, color="#117A65", linewidth=1.5, label=f"{z_start:.0f}–{z_end:.1f} s 局部放大")
    if beat_times:
        z_beats = [t for t in beat_times if z_start <= t <= z_end]
        if z_beats:
            z_beat_y = [v / scale for v in _interpolate_motion(times, motions, z_beats)]
            ax_zoom.scatter(z_beats, z_beat_y, color="#C0392B", s=40, zorder=5, label="核验跳动时刻")
            for bt, by in zip(z_beats, z_beat_y):
                ax_zoom.annotate(
                    f"{bt:.2f}s",
                    (bt, by),
                    textcoords="offset points",
                    xytext=(0, 7),
                    ha="center",
                    fontsize=8.5,
                    color="#922B21",
                )

    ax_zoom.set_title(f"局部细节放大（{z_start:.1f} – {z_end:.1f} s，用于辅助核查收缩/舒张双峰与起始抖动）", fontsize=11, pad=6)
    ax_zoom.set_xlabel("时间 (s)", fontsize=10)
    ax_zoom.set_ylabel(y_unit, fontsize=9.5)
    ax_zoom.set_xlim(z_start, z_end)
    ax_zoom.set_ylim(*y_lim_full)
    ax_zoom.grid(True, linestyle=":", alpha=0.6)
    ax_zoom.legend(loc="upper right", fontsize=9)

    fig.text(
        0.5,
        0.01,
        "注：motion_raw 为选定 ROI 内相邻帧灰度差绝对值之和，属于相对图像变化量，不代表真实收缩距离或收缩力。",
        ha="center",
        fontsize=8.8,
        color="#566573",
    )

    figure_path = Path(figure_path)
    figure_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    fig.savefig(figure_path, dpi=180)
    plt.close(fig)


def save_statistics_to_csv(result, source_file, output_path):
    """将跳动统计结果（含节律稳定性指标）保存到 CSV 文件中。"""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([
            "文件名",
            "跳动次数",
            "平均跳动间隔（秒）",
            "最小间隔（秒）",
            "最大间隔（秒）",
            "间隔标准差（秒）",
            "间隔变异系数（%）",
            "跳动频率（次/分钟）",
        ])
        writer.writerow([
            source_file,
            result["cnt"],
            f"{result['evei']:.2f}",
            f"{result['min_ivl']:.2f}",
            f"{result['max_ivl']:.2f}",
            f"{result['std_ivl']:.2f}",
            f"{result['cv_ivl']:.2f}",
            f"{result['bpm']:.2f}",
        ])
