"""Run EnergyPlus on one IDF and return the hourly results CSV."""
import re
import subprocess

import pandas as pd
from pathlib import Path

import config


def run(idf_path: Path, run_dir: Path, epw: Path = None) -> Path:
    """epw: weather file; the Chennai file unless given."""
    run_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [config.ENERGYPLUS,
         "-w", str(epw or config.EPW),
         "-d", str(run_dir),
         "-r",                 # also write eplusout.csv
         str(idf_path)],
        check=True,
        cwd=run_dir,           # EnergyPlus writes scratch files here; needed for parallel runs
        capture_output=True,   # keep the terminal quiet; details are in eplusout.err
    )
    check_errors(run_dir)
    csv = run_dir / "eplusout.csv"
    drop_spinup(csv, score_from(idf_path))
    return csv


def score_from(idf_path: Path):
    """First scored day 'MM/DD' from the RunPeriod name build_idf writes
    ('OASIS score from MM/DD'); None for runs that keep every row (calibration)."""
    m = re.search(r"OASIS score from (\d\d/\d\d)", Path(idf_path).read_text(errors="ignore"))
    return m.group(1) if m else None


def drop_spinup(csv: Path, keep_from) -> None:
    """Runs start config.SPINUP_DAYS before the scored period; keep only the
    scored days so every reader sees N x 24 rows from 00:00 on the first one."""
    if not keep_from:
        return
    df = pd.read_csv(csv)
    md = df["Date/Time"].str.strip().str.slice(0, 5)
    if md.iloc[0] == keep_from:
        return                                # no spin-up rows (period starts on 1 January)
    # Row stamped "05/01 01:00" is the hour 00:00-01:00 on 1 May.
    i = int(md.eq(keep_from).idxmax())
    df.iloc[i:].to_csv(csv, index=False)


def check_errors(run_dir: Path) -> None:
    """Fail on any severe error in eplusout.err."""
    err = (run_dir / "eplusout.err").read_text(errors="ignore")
    severe = [line for line in err.splitlines() if "** Severe" in line]
    if severe:
        raise RuntimeError("EnergyPlus severe errors:\n" + "\n".join(severe))
