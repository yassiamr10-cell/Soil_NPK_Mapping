# Soil macronutrient mapping in the Beni Moussa irrigated district, Morocco

[![DOI - Code & Data](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.23947696-blue)](https://doi.org/10.5281/zenodo.23947696)
[![DOI - Raster Archive](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.23947794-blue)](https://doi.org/10.5281/zenodo.23947794)

This is the **R2 corrected re-upload package** for the study of total nitrogen (N), Olsen phosphorus (P), and exchangeable potassium (K) mapped from Sentinel-2 predictors and 110 topsoil samples in the Beni Moussa irrigated district, Morocco.

The paper uses nested spatial block cross-validation. Results are reconnaissance-scale estimates and must not be used alone for variable-rate fertiliser prescriptions.

## R2 package contents

```
code/                 corrected analysis and Earth Engine scripts
data/                 analysis table, spatial support, basemap inputs, scene inventory and eligibility mask
outputs/figures/      manuscript figures regenerated after R2 corrections
outputs/results/      validation, mapping, variogram and temporal-ablation results
outputs/tables/       manuscript and supplementary tables
outputs/maps/         checksum receipt only; rasters belong in the release archive/Zenodo
```

## Important R2 corrections

- The baseline is correctly named **inverse-distance weighting (IDW)**; it is not ordinary kriging.
- Predictions are restricted to a documented ESA WorldCover agricultural-eligibility mask: tree cover (retained for orchards), grassland (retained for forage), and cropland.
- The P fertility thresholds are **6.5, 30, and 60 mg kg⁻¹**.
- Area-of-applicability statistics are calculated only on eligible mapped pixels: 6,777,549 pixels / 56,905.2 ha (77.73%) lie inside the AOA.
- Results now include outer-fold diagnostics, variogram lag-pair counts, and a same-outer-fold temporal ablation.
- Figure 1 is reproduced by `code/python/07_figure01_study_area.py` from the included district boundary and basemap vectors; its Morocco locator uses a green fill and red locator box.

## Reproduce

```bash
conda env create -f environment.yml
conda activate benimoussa
python run_all.py --list
python run_all.py
python code/python/12_verify_dois.py  # optional live DOI recheck
```

`run_all.py` synchronises the lightweight outputs and refreshes SHA-256 manifests after a successful full run. The live DOI report is maintained by `12_verify_dois.py` separately.

The large-file companion is `../04_Companion_Raster_Archive` in the local R2 package. It contains the 20 monthly Sentinel-2 band GeoTIFFs, source workbook, land-cover source, model files and all 11 masked output rasters. `run_all.py` detects that sibling folder automatically. If you place it elsewhere, set `BENIMOUSSA_ARTICLE_ROOT` to its absolute path. The large GeoTIFFs are intentionally kept out of GitHub; upload the companion archive to a release repository or Zenodo and verify the maps against `outputs/maps/MAP_ARCHIVE_SHA256.csv`. The repository includes the manuscript maps and tables as final outputs, but a complete end-to-end rerun requires the linked raster archive.

## Data note

The analysis dataset contains sampling coordinates. Confirm that their release is permitted before making the repository public.

## Licence and citation

Data and outputs: [CC BY 4.0](LICENSE). Code: [MIT](LICENSE-CODE). See [CITATION.cff](CITATION.cff).
