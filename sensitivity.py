from pathlib import Path
import csv
import numpy as np
from detect_beats import detect_beats_from_arrays as detect

def run(source):
    path = Path(__file__).resolve().parent / "results"
    path.mkdir(exist_ok=True)
    t, m = np.loadtxt(source, delimiter=",", skiprows=1).T
    ref = detect(t, m)
    expected = [b["sample_index"] for b in ref["beats"]]
    with (path / "sensitivity.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["prominence_ratio", "distance_s", "count", "same_indices", "times_s"])
        for r in (.1, .15, .25, .35, .45, .55, .65, .75, .85):
            for d in (.2, .4, .6, .8, 1., 2.):
                beats = detect(t, m, min_distance_s=d, prominence_ratio=r)["beats"]
                same = [b["sample_index"] for b in beats] == expected
                writer.writerow([r, d, len(beats), same, " ".join(str(b["beat_time_s"]) for b in beats)])
    print("54 configurations saved to results/sensitivity.csv")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Compare peak indices across 54 parameter settings")
    parser.add_argument("source", type=Path, help="CSV with time_s,motion_raw")
    run(parser.parse_args().source)

