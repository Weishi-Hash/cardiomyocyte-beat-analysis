"""Create a deterministic double-peak signal for software demonstration."""
from pathlib import Path
import numpy as np

if __name__ == "__main__":
    output = Path(__file__).resolve().parent / "results"
    output.mkdir(exist_ok=True)
    t = np.arange(600) / 60
    m = np.full_like(t, 100.)
    for center in (1., 3., 5., 7., 9.):
        m += 80 * np.exp(-0.5 * ((t-center) / 0.05)**2)
        m += 24 * np.exp(-0.5 * ((t-center-0.4) / 0.09)**2)
    np.savetxt(output / "motion_signal_demo.csv", np.column_stack((t, m)),
               delimiter=",", header="time_s,motion_raw", comments="", fmt="%.6f")
