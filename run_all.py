"""Run the reproducible analysis steps in their documented order."""
from pathlib import Path
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PY = HERE / "code" / "python"
STEPS = [
    "01_build_predictors_and_blocks.py", "02_nested_cv_and_baselines.py",
    "03a_build_agricultural_mask.py", "03_predict_10m_maps.py",
    "04_figures_models.py", "05_figures_maps.py", "07_figure01_study_area.py",
    "12a_temporal_ablation.py", "06_tables.py",
]

if "--list" in sys.argv:
    print("\n".join(STEPS))
    raise SystemExit(0)

archive_root = HERE.parent / "04_Companion_Raster_Archive"
article_root = os.environ.get("BENIMOUSSA_ARTICLE_ROOT")
if not article_root and archive_root.exists():
    article_root = str(archive_root)
if not article_root:
    raise SystemExit(
        "Set BENIMOUSSA_ARTICLE_ROOT to the extracted companion raster archive "
        "before running the full workflow."
    )
env = os.environ.copy()
env["BENIMOUSSA_ARTICLE_ROOT"] = article_root
if not (Path(article_root) / "outputs_fast" / "benimoussa_NPK2.xlsx").exists():
    raise SystemExit(f"Missing companion inputs under {article_root}")

for name in STEPS:
    path = PY / name
    print(f"RUN  {name}")
    completed = subprocess.run([sys.executable, str(path)], env=env)
    if completed.returncode:
        raise SystemExit(completed.returncode)

# Keep the lightweight repository outputs in sync with the regenerated
# companion products and refresh both integrity manifests.
completed = subprocess.run([sys.executable, str(HERE / "finalize_outputs.py")], env=env)
if completed.returncode:
    raise SystemExit(completed.returncode)
