# Code

`earthengine/02_export_covariates.js` is the corrected Sentinel-2 export. The archived `00_original_as_submitted.js` is retained only for provenance.

Core analysis scripts:

- `01_build_predictors_and_blocks.py` — corrected 40-predictor table and spatial blocks.
- `02_nested_cv_and_baselines.py` — nested spatial CV, IDW and RF+IDW-residual baselines, uncertainty diagnostics.
- `03a_build_agricultural_mask.py` — builds the documented WorldCover eligibility mask (classes 10, 30 and 40 retained).
- `03_predict_10m_maps.py` — predictions, AOA mask and map-area summaries on the eligible domain.
- `04_figures_models.py`, `05_figures_maps.py`, `06_tables.py` — R2 figures and tables.
- `12a_temporal_ablation.py` — November-only, January-only and both-composite comparisons on the same outer folds.

Set the `BASE`/`ROOT` paths at the top of each script before running them outside the original project directory.
