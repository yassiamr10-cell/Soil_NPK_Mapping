"""Synchronise regenerated deliverables and write SHA-256 receipts."""
from __future__ import annotations

import csv
import hashlib
import os
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARCHIVE = Path(os.environ.get("BENIMOUSSA_ARTICLE_ROOT", HERE.parent / "04_Companion_Raster_Archive"))
SOURCE = ARCHIVE / "outputs_fast" / "FINAL"
if not SOURCE.is_dir():
    raise SystemExit(f"Companion analysis outputs missing: {SOURCE}")


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


for group in ("results", "tables", "figures"):
    target = HERE / "outputs" / group
    for file in target.iterdir():
        # Figure 1 is generated directly in the repository by step 07.
        if (not file.is_file() or file.name.startswith("Figure_01_study_area_arcgis")
                or file.name == "12_doi_verification.csv"):
            continue
        original = SOURCE / group / file.name
        if original.is_file() and digest(original) != digest(file):
            shutil.copy2(original, file)

# Figure 1 is generated directly in the repository, so propagate that
# authoritative 600 dpi version into the companion archive as well.
for extension in ("png", "pdf"):
    figure_name = f"Figure_01_study_area_arcgis.{extension}"
    original = HERE / "outputs" / "figures" / figure_name
    counterpart = SOURCE / "figures" / figure_name
    if original.is_file() and (not counterpart.is_file() or digest(original) != digest(counterpart)):
        shutil.copy2(original, counterpart)

receipt = HERE / "outputs" / "maps" / "MAP_ARCHIVE_SHA256.csv"
with receipt.open("w", encoding="utf-8", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=("file", "bytes", "sha256"))
    writer.writeheader()
    for file in sorted((SOURCE / "maps").glob("*.tif")):
        writer.writerow({"file": file.name, "bytes": file.stat().st_size,
                         "sha256": digest(file)})

for root in (HERE, ARCHIVE):
    manifest = root / "MANIFEST.csv"
    with manifest.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=("path", "bytes", "sha256"))
        writer.writeheader()
        for file in sorted(root.rglob("*")):
            if (not file.is_file() or file == manifest or
                    "__pycache__" in file.parts or file.suffix == ".pyc"):
                continue
            writer.writerow({"path": file.relative_to(root).as_posix(),
                             "bytes": file.stat().st_size, "sha256": digest(file)})
    print(f"Updated {manifest}")

print("Synced repository outputs and raster receipt")
