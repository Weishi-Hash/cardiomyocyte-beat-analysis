import argparse
import csv
import math
from pathlib import Path

from detect_beats import detect_beats_from_csv
from extract_signal import extract_motion
from report_results import (
    calculate,
    plot_intervals,
    plot_motion_signal,
    save_statistics_to_csv,
)


def read_beat_times(csv_path):
    """从 CSV 文件读取跳动时间，返回严格递增的非负时间列表（单位：秒）。"""
    times = []
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if "beat_time_s" not in (reader.fieldnames or []):
            raise ValueError("CSV 文件缺少 'beat_time_s' 列,请检查第一行表头")

        for row in reader:
            raw_time = row["beat_time_s"]
            if raw_time is None or raw_time.strip() == "":
                raise ValueError(f"CSV第{reader.line_num}行的跳动时间为空")
            try:
                time_s = float(raw_time)
            except (ValueError, TypeError):
                raise ValueError(
                    f"CSV 第 {reader.line_num} 行的跳动时间无效：{raw_time!r}"
                )
            if not math.isfinite(time_s) or time_s < 0:
                raise ValueError(
                    f"CSV 第 {reader.line_num} 行的跳动时间不能为负数或无效数值：{raw_time!r}"
                )
            if times and time_s <= times[-1]:
                raise ValueError(
                    f"CSV 第 {reader.line_num} 行的跳动时间重复或倒序：{time_s} <= {times[-1]}"
                )
            times.append(time_s)
    return times


def parse_args():
    parser = argparse.ArgumentParser(
        description="课题一：心肌细胞显微视频跳动分析主程序（全流程三模块整合入口）"
    )
    parser.add_argument(
        "csv_path",
        nargs="?",
        help="包含 beat_time_s 列的跳动时间 CSV 路径（省略时自动运行真实样本检测与统计流程）",
    )
    parser.add_argument(
        "--example",
        action="store_true",
        help="运行模拟示例数据 beats_example.csv（仅用于流程验证）",
    )
    parser.add_argument(
        "--motion",
        dest="motion_csv",
        help="配套的运动信号 CSV 路径（含 time_s, motion_raw），用于绘制运动曲线并叠加跳动时刻",
    )
    parser.add_argument(
        "--detect",
        dest="detect_motion_csv",
        help="从指定运动信号 CSV 执行完整跳动检测（detect_beats.py）并自动统计绘图",
    )
    parser.add_argument(
        "--motion-only",
        dest="motion_only",
        help="仅读取并绘制运动信号 CSV 的全段与 0–5 s 局部放大曲线（不执行跳动统计）",
    )
    parser.add_argument(
        "--video",
        dest="video_path",
        help="一键全流程：从视频提取运动信号（extract_signal.py）-> 跳动检测（detect_beats.py）-> 统计与绘图",
    )
    parser.add_argument(
        "--roi",
        nargs=4,
        type=int,
        metavar=("X", "Y", "W", "H"),
        default=[400, 300, 800, 600],
        help="配合 --video 使用的 ROI 选区坐标 (x y width height)，默认 400 300 800 600",
    )
    return parser.parse_args()


def run_beat_analysis(csv_path, output_dir, motion_csv=None, is_example=False):
    """执行跳动时间读取、统计计算、CSV 导出与图表绘制。"""
    csv_path = Path(csv_path)
    try:
        times = read_beat_times(csv_path)
    except FileNotFoundError:
        raise SystemExit(f"找不到输入文件：{csv_path}")
    except ValueError as error:
        raise SystemExit(f"读取失败：{error}")

    if is_example:
        print("【提示】当前正在运行模拟示例数据 beats_example.csv（仅用于流程验证，不代表实验结论）。")
    print("读取到的跳动时间：", times)

    result = calculate(times)
    if result is None:
        return None

    print("统计结果")
    print(f"跳动次数：{result['cnt']}")
    print(f"平均跳动间隔：{result['evei']:.2f} 秒")
    print(f"最小 / 最大间隔：{result['min_ivl']:.2f} / {result['max_ivl']:.2f} 秒")
    print(f"间隔标准差：{result['std_ivl']:.2f} 秒（变异系数 CV：{result['cv_ivl']:.2f}%）")
    print(f"跳动频率：{result['bpm']:.2f} 次/分钟")

    output_dir.mkdir(parents=True, exist_ok=True)

    stats_csv = output_dir / f"{csv_path.stem}_statistics.csv"
    save_statistics_to_csv(result, csv_path.name, stats_csv)
    print(f"统计结果已保存到：{stats_csv}")

    title_suffix = "模拟示例数据（流程验证）" if is_example else csv_path.stem
    figure_path = output_dir / f"{csv_path.stem}_intervals.png"
    plot_intervals(times, figure_path, title=f"相邻跳动间隔变化图 - {title_suffix}")
    print("间隔图已保存到：", figure_path)

    if motion_csv is not None:
        motion_path = Path(motion_csv)
        overlay_path = output_dir / f"{motion_path.stem}_with_beats.png"
        try:
            plot_motion_signal(
                motion_path,
                overlay_path,
                beat_times=times,
                title=f"运动信号与完整跳动周期叠加图 - {motion_path.stem}",
            )
            print("运动与跳动叠加图已保存到：", overlay_path)
        except (FileNotFoundError, ValueError) as error:
            raise SystemExit(f"绘制运动曲线失败：{error}")

    return result


def main():
    args = parse_args()
    project_dir = Path(__file__).resolve().parent
    output_dir = project_dir / "results"
    output_dir.mkdir(exist_ok=True)

    # 模式 1：一键全流程（视频 -> 运动信号 -> 跳动检测 -> 统计与叠加图）
    if args.video_path:
        video_path = Path(args.video_path)
        stem = video_path.stem
        motion_csv = output_dir / f"motion_signal_{stem}.csv"
        roi_img = output_dir / f"roi_selection_{stem}.png"
        beats_csv = output_dir / f"beats_{stem}.csv"
        try:
            print("【步骤 1/3】正在从视频逐帧提取运动信号...")
            extract_motion(video_path, tuple(args.roi), motion_csv, roi_img)
            print("\n【步骤 2/3】正在检测完整跳动周期（去起始抖动与双峰抑制）...")
            detect_beats_from_csv(motion_csv, beats_csv)
            print("\n【步骤 3/3】正在计算节律统计指标并生成结果图表...")
            run_beat_analysis(beats_csv, output_dir, motion_csv=motion_csv, is_example=False)
        except (FileNotFoundError, ValueError) as error:
            raise SystemExit(f"全流程处理失败：{error}")
        return

    # 模式 2：从已有运动信号 CSV 执行跳动检测 + 统计绘图
    if args.detect_motion_csv:
        motion_path = Path(args.detect_motion_csv)
        stem = motion_path.stem.replace("motion_signal_", "")
        beats_csv = output_dir / f"beats_{stem}.csv"
        try:
            detect_beats_from_csv(motion_path, beats_csv)
        except (FileNotFoundError, ValueError) as error:
            raise SystemExit(f"跳动检测失败：{error}")
        run_beat_analysis(beats_csv, output_dir, motion_csv=motion_path, is_example=False)
        return

    # 模式 3：仅绘制已有运动信号 CSV 的波形图
    if args.motion_only:
        motion_path = Path(args.motion_only)
        curve_img = output_dir / f"{motion_path.stem}_curve.png"
        try:
            plot_motion_signal(motion_path, curve_img, title=f"心肌细胞相对运动曲线 - {motion_path.stem}")
        except (FileNotFoundError, ValueError) as error:
            raise SystemExit(f"读取运动信号失败：{error}")
        print("运动曲线图已保存到：", curve_img)
        return

    # 模式 4：显式运行模拟示例验证
    if args.example:
        run_beat_analysis(project_dir / "beats_example.csv", output_dir, is_example=True)
        return

    # 模式 5：指定任意跳动时间 CSV
    if args.csv_path:
        run_beat_analysis(Path(args.csv_path), output_dir, motion_csv=args.motion_csv, is_example=False)
        return

    # 默认模式（直接按 F5 运行）：若存在真实运动信号则自动跑完整真实样本流程，否则回退至模拟示例
    real_motion_csv = output_dir / "motion_signal_real.csv"
    if real_motion_csv.exists():
        real_beats_csv = output_dir / "beats_real.csv"
        print("【默认模式】检测到真实样本运动信号 results/motion_signal_real.csv，执行完整检测与统计流程...")
        detect_beats_from_csv(real_motion_csv, real_beats_csv)
        print()
        run_beat_analysis(real_beats_csv, output_dir, motion_csv=real_motion_csv, is_example=False)
    else:
        run_beat_analysis(project_dir / "beats_example.csv", output_dir, is_example=True)


if __name__ == "__main__":
    main()
