"""Rebuild the layout, the checks, the 3D model and the figures from the scripts.

Usage:  python rebuild.py            everything (one to two minutes)
        python rebuild.py --quick    layout, checks and 3D model only

The L-Edit file (.tdb) needs L-Edit 16.3 (scripts/make_tdb.cpp) and the simulation
results need MATLAB (matlab/run_all.m). Both are stored in the repository, so this
script runs without them.
"""

import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
SCRIPTS, FIGURES = ROOT / "scripts", ROOT / "figures"
GDS = ROOT / "layout" / "rotary_mirror_MUMPs.gds"
MOTION = ROOT / "matlab" / "results" / "motion_wheel_angle.csv"

CORE = [
    ("make_gds.py", [GDS], None),
    ("check_layout.py", [GDS], ROOT / "layout" / "check_report.txt"),
    ("make_3d.py", [GDS, SCRIPTS / "view3d_template.html", SCRIPTS / "vendor" / "three.min.js", ROOT / "index.html"], None),
    ("check_numbers.py", [], None),
]
PLOTS = [
    ("fig_sections.py", [GDS, FIGURES], None),
    ("fig_process_flow.py", [GDS, FIGURES], None),
    ("fig_masks.py", [GDS, FIGURES], None),
    ("fig_hinge.py", [GDS, FIGURES], None),
    ("fig_hinge_process.py", [GDS, FIGURES], None),
    ("fig_anchor2.py", [GDS, FIGURES], None),
    ("fig_hot_cold_arm.py", [FIGURES], None),
    ("fig_timing.py", [FIGURES], None),
    ("fig_method_map.py", [FIGURES], None),
    ("fig_rim_layers.py", [FIGURES], None),
    ("fig_two_layer_beam.py", [FIGURES], None),
    ("fig_tether_push_pull.py", [GDS, FIGURES], None),
    ("fig_motion_explained.py", [MOTION, FIGURES], None),
]


def run(job):
    script, args, log = job
    start = time.time()
    done = subprocess.run(
        [sys.executable, str(SCRIPTS / script), *map(str, args)], cwd=SCRIPTS, capture_output=True, text=True, encoding="utf-8"
    )
    if done.returncode:
        sys.exit(f"{script} failed:\n{done.stdout}\n{done.stderr}")
    if log:
        log.write_text(done.stdout, encoding="utf-8")
    last = done.stdout.strip().splitlines()[-1] if done.stdout.strip() else ""
    print(f"{script:24s} {time.time() - start:5.1f} s   {last[:90]}")


def shrink(png):
    """Store a figure with a palette of 256 colours: the file is about four times smaller."""
    image = Image.open(png)
    if image.mode != "P":
        small = image.convert("RGB").quantize(256, Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE)
        small.save(png, dpi=image.info.get("dpi"), optimize=True)


if __name__ == "__main__":
    FIGURES.mkdir(exist_ok=True)
    for job in CORE:  # each one needs the result of the one before
        run(job)
    if "--quick" not in sys.argv:
        with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
            list(pool.map(run, PLOTS))
            list(pool.map(shrink, FIGURES.glob("*.png")))
    shutil.rmtree(SCRIPTS / "__pycache__", ignore_errors=True)
