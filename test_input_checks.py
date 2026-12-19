from pathlib import Path
import tempfile
from main import read_beat_times

cases = [
    ("缺少列", "time_s\n1.0\n2.0\n"),
    ("空值", "sample_index,beat_time_s\n20,1.0\n50,\n"),
    ("非数字", "beat_time_s\n1.0\nabc\n"),
    ("负数时间", "beat_time_s\n1.0\n-0.5\n"),
    ("无效数值nan", "beat_time_s\n1.0\nnan\n"),
    ("时间重复", "beat_time_s\n1.0\n1.0\n"),
    ("时间倒序", "beat_time_s\n2.0\n1.0\n"),
]

with tempfile.TemporaryDirectory() as tmp_dir:
    tmp_path = Path(tmp_dir)

    # 1. 测试文件不存在
    try:
        read_beat_times(tmp_path / "not_exist.csv")
        print("FAIL: 文件不存在 没有报错")
    except FileNotFoundError:
        print("PASS: 文件不存在 -> 正确拦截")

    # 2. 测试各种坏数据 CSV
    for name, content in cases:
        csv_file = tmp_path / "bad.csv"
        csv_file.write_text(content, encoding="utf-8")
        try:
            read_beat_times(csv_file)
            print(f"FAIL: {name} 没有报错")
        except ValueError as err:
            print(f"PASS: {name} -> {err}")