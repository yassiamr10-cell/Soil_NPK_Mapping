# Data

`soil/01_analysis_ready_dataset.csv` contains 110 observations with total N, Olsen P, exchangeable K, coordinates, spatial block membership and the corrected 40 Sentinel-2 predictors. `soil/11_dataset_3x3_neighbourhood.csv` supports the extraction-sensitivity analysis.

`spatial/ESA_WorldCover_agricultural_eligibility_10m.tif` is the 10-m eligibility raster used for R2 mapping. Values of 1 retain WorldCover class 10 (tree cover, for documented orchards), 30 (grassland/forage) and 40 (cropland); 0 excludes the remaining classes.

`spatial/basemap/` contains the Natural Earth country outline and the OSM-derived hydrography/settlement layers used to regenerate the study-area locator (Figure 1). The OSM-derived layers are provided under the Open Database License; attribution is included in `spatial/basemap/README.md`.

The data retain full-precision sampling coordinates. Verify permission to disclose them before public release.

`spatial/random_cv_fold_assignments.csv` records the deterministic 10-fold random-CV allocation (seed 42).
