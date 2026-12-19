r"""
从视频提取运动信号 —— 信号提取模块（已整合进主项目）
输出：motion_signal.csv（time_s, motion_raw 两列）
      roi_selection.png（选区截图）

用法：
    1. 直接运行（支持命令行传入视频路径，默认处理合成测试视频）：
       .\.venv\Scripts\python.exe extract_signal.py
       .\.venv\Scripts\python.exe extract_signal.py data\心肌跳动标准视频.avi
    2. 作为模块调用：
       from extract_signal import extract_motion
"""
import csv
import sys
from pathlib import Path
import cv2


def extract_motion(video_path, roi, output_csv, output_image):
    """
    从视频逐帧提取运动信号（函数封装版）

    参数：
        video_path   : 视频文件路径（str 或 Path）
        roi          : 选区 (x, y, width, height)
        output_csv   : 输出的 CSV 文件路径（str 或 Path）
        output_image : 输出的选区截图路径（str 或 Path）
    返回：
        records : [(时间秒, 运动量), ...] 的列表
    """
    video_path = Path(video_path)
    output_csv = Path(output_csv)
    output_image = Path(output_image)

    # --- 1. 打开视频，并检查是否成功 ---
    video = cv2.VideoCapture(str(video_path))
    if not video.isOpened():
        raise FileNotFoundError(f"打不开视频，请检查路径是否正确：{video_path}")

    fps = video.get(cv2.CAP_PROP_FPS)
    if fps is None or fps <= 0:
        video.release()
        raise ValueError(f"无法读取有效帧率 FPS：{fps}")

    print("视频:", video_path)
    print("帧率 FPS:", fps)

    roi_x, roi_y, roi_w, roi_h = roi
    prev_gray = None
    records = []
    first_frame = None
    frame_index = 0

    # --- 2. 逐帧读取并计算运动量 ---
    while True:
        ok, frame = video.read()
        if not ok:
            break
        if first_frame is None:
            first_frame = frame.copy()

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        region = gray[roi_y:roi_y + roi_h, roi_x:roi_x + roi_w]
        if region.size == 0:
            video.release()
            raise ValueError(f"ROI 选区超出画面范围或为空：{roi}")

        if prev_gray is None:
            prev_gray = region
            frame_index += 1
            continue

        diff = cv2.absdiff(region, prev_gray)
        motion = int(diff.sum())
        time_s = frame_index / fps
        records.append((time_s, motion))

        prev_gray = region
        frame_index += 1

    video.release()

    if not records:
        raise ValueError(f"视频有效帧数不足（共读取 {frame_index} 帧），无法计算运动信号。")

    # --- 3. 保存结果前，确保输出目录存在 ---
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    output_image.parent.mkdir(parents=True, exist_ok=True)

    # --- 4. 保存 CSV：按时间升序，两列 time_s 和 motion_raw ---
    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["time_s", "motion_raw"])
        for t, m in records:
            writer.writerow([round(t, 4), m])

    # --- 5. 保存选区截图：在首帧上画绿框标出分析范围 ---
    annotated = first_frame.copy()
    cv2.rectangle(
        annotated,
        (roi_x, roi_y),
        (roi_x + roi_w, roi_y + roi_h),
        (0, 255, 0),
        2,
    )
    ok_encode, encoded = cv2.imencode(output_image.suffix or ".png", annotated)
    if ok_encode:
        output_image.write_bytes(encoded.tobytes())
    else:
        cv2.imwrite(str(output_image), annotated)

    # --- 6. 打印摘要，方便核对 ---
    print("总帧数:", frame_index)
    print("输出记录数:", len(records))
    print(f"时间范围: {records[0][0]:.2f} ~ {records[-1][0]:.2f} 秒")
    print("运动量范围:", min(m for _, m in records), "~", max(m for _, m in records))
    print("选区 (x, y, width, height):", roi)
    print("已保存:", output_csv, "和", output_image)
    return records


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent
    if len(sys.argv) > 1:
        video_file = Path(sys.argv[1])
        roi_box = (400, 300, 800, 600)
        out_csv = project_dir / "results" / f"motion_signal_{video_file.stem}.csv"
        out_img = project_dir / "results" / f"roi_selection_{video_file.stem}.png"
    else:
        # 默认使用自检合成视频；处理真实视频请传入视频路径参数
        video_file = project_dir / "results" / "self_test" / "synthetic_beat.avi"
        roi_box = (60, 30, 85, 70)
        out_csv = project_dir / "results" / "motion_signal_synthetic.csv"
        out_img = project_dir / "results" / "roi_selection_synthetic.png"

    extract_motion(video_file, roi_box, out_csv, out_img)

