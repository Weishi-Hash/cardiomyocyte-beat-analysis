"""Verify the project environment with a synthetic video, not experiment data."""

from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import scipy
from scipy.signal import find_peaks


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "results" / "self_test"
OUTPUT.mkdir(parents=True, exist_ok=True)
VIDEO = OUTPUT / "synthetic_beat.avi"
PLOT = OUTPUT / "synthetic_curve.png"

fps = 20.0
frame_count = 100
size = (192, 128)

# MJPG is widely supported for a local OpenCV read/write check on Windows.
writer = cv2.VideoWriter(str(VIDEO), cv2.VideoWriter_fourcc(*"MJPG"), fps, size)
if not writer.isOpened():
    raise RuntimeError("OpenCV 无法创建测试视频。请检查视频编解码支持。")

for index in range(frame_count):
    phase = 2 * np.pi * 1.0 * index / fps
    radius = round(25 + 5 * (1 - np.cos(phase)) / 2)
    frame = np.full((size[1], size[0], 3), 220, dtype=np.uint8)
    cv2.circle(frame, (size[0] // 2, size[1] // 2), radius, (65, 65, 65), -1)
    writer.write(frame)
writer.release()

capture = cv2.VideoCapture(str(VIDEO))
if not capture.isOpened():
    raise RuntimeError("OpenCV 无法重新读取生成的测试视频。")

measured_fps = capture.get(cv2.CAP_PROP_FPS)
measured_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
if not (abs(measured_fps - fps) < 0.1 and measured_count == frame_count):
    raise RuntimeError(f"视频元数据异常：fps={measured_fps}, frames={measured_count}")

dark_area = []
while True:
    ok, frame = capture.read()
    if not ok:
        break
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    region = gray[20:108, 45:147]
    dark_area.append(np.count_nonzero(region < 120))
capture.release()

signal = np.asarray(dark_area, dtype=float)
if len(signal) != frame_count:
    raise RuntimeError(f"读取帧数异常：{len(signal)} != {frame_count}")

peaks, _ = find_peaks(signal, distance=round(fps * 0.7), prominence=100)
if len(peaks) < 3:
    raise RuntimeError(f"模拟峰值检测失败：只找到 {len(peaks)} 个峰。")

time_axis = np.arange(len(signal)) / measured_fps
fig, ax = plt.subplots(figsize=(8, 3.8))
ax.plot(time_axis, signal, label="Synthetic dark area")
ax.plot(time_axis[peaks], signal[peaks], "ro", label="Detected peaks")
ax.set(xlabel="Time (s)", ylabel="Area (pixels)", title="Synthetic motion check")
ax.legend()
fig.tight_layout()
fig.savefig(PLOT, dpi=150)
plt.close(fig)

print(f"OpenCV {cv2.__version__}; NumPy {np.__version__}; SciPy {scipy.__version__}; Matplotlib {matplotlib.__version__}")
print(f"PASS: {measured_count} frames at {measured_fps:.1f} fps, {len(peaks)} synthetic peaks")
print(f"Video: {VIDEO}")
print(f"Plot: {PLOT}")
