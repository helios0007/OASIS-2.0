"""Runs inside the separate SOLWEIG-GPU environment (config.SOLWEIG_PYTHON), not the OASIS one.

    python solweig_worker.py <run_dir> <YYYY-MM-DD> <with_landcover 0|1> [z0_ref_m]

run_dir holds Building_DSM.tif, DEM.tif, Trees.tif (and Landcover.tif) and met.txt, written by
oasis/solweig.py. SOLWEIG-GPU (Kamath et al. 2026, after Lindberg et al. 2008) writes multi-band
UTCI_*.tif and TMRT_*.tif (one band per hour) under run_dir/output_folder/, plus the long-wave
up and down and the reflected short-wave (Lup, Ldown, Kup) that oasis/coupling.py passes to EnergyPlus. Only the standard
library and solweig_gpu are imported here, so OASIS itself never links GPL code.

Wind field: with z0_ref_m given, SOLWEIG-GPU's own directional wind-extension coefficients
(WindCoeff_dir000..330.tif, buildings' and trees' wakes, every 30 degrees) scale the met file's
10 m wind cell by cell, and the hour's coefficient is picked from the met file's wind direction.
z0_ref_m is the roughness where that wind was measured: SOLWEIG-GPU reads it from ERA5's
grid-box roughness by default, but OASIS's wind is the airport station's (open terrain), so the
caller passes it. Without it the station wind is used everywhere (the earlier behaviour).
"""
import os
import sys
from pathlib import Path

from solweig_gpu.solweig_gpu import calculate_svf, preprocess, run_utci_tiles, run_walls_aspect
from solweig_gpu.wind_ext_coeff import _compute_wind_full_domain


def main():
    run_dir, date, with_lc = sys.argv[1], sys.argv[2], sys.argv[3] == "1"
    z0_ref = float(sys.argv[4]) if len(sys.argv) > 4 else None
    os.chdir(run_dir)
    if z0_ref is not None:
        # Building_DSM.tif is height above ground here (the DEM is flat at 0 m)
        _compute_wind_full_domain(building_fp=Path(run_dir) / "Building_DSM.tif", tree_fp=Path(run_dir) / "Trees.tif",
                                  output_dir=Path(run_dir), z0_ref=z0_ref)
    pre = preprocess(
        base_path=run_dir,
        selected_date_str=date,
        building_dsm_filename="Building_DSM.tif",
        dem_filename="DEM.tif",
        trees_filename="Trees.tif",
        landcover_filename="Landcover.tif" if with_lc else None,
        windcoeff_folder=run_dir if z0_ref is not None else None,
        tile_size=2000,                 # one tile: a zone is at most about 500 x 500 cells at 2 m
        overlap=0,
        use_own_met=True,
        own_met_file=os.path.join(run_dir, "met.txt"),
        use_uhi=False,
    )
    run_walls_aspect(pre)
    calculate_svf(pre, patch_option=2, overwrite=False)
    run_utci_tiles(base_path=run_dir, preprocess_dir=pre, selected_date_str=date, tile_keys=None,
                   save_tmrt=True, save_wind=z0_ref is not None,
                   save_lup=True, save_ldown=True, save_kup=True)     # ground heat and reflected sun for oasis/coupling.py


if __name__ == "__main__":
    main()
