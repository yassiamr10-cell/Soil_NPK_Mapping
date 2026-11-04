"""R12: test November-only, January-only and combined covariates on the same outer folds.

Each candidate uses the final model's pre-specified hyperparameters; no test-fold
data are used.  Results are pooled from retained spatial outer blocks.
"""
from pathlib import Path
import os
import numpy as np
import pandas as pd
from joblib import load
from sklearn.base import clone

ROOT = Path(os.environ.get("BENIMOUSSA_ARTICLE_ROOT", r"D:\Doctorat\article1")) / "outputs_fast" / "FINAL"
RES = ROOT / "results"
df = pd.read_csv(RES / "01_analysis_ready_dataset.csv")
dates = ["2024_11", "2025_01"]
bands = ["B2", "B3", "B4", "B5", "B6", "B7", "B8", "B8A", "B11", "B12"]
indices = ["NDVI", "SAVI", "EVI", "GNDVI", "NDRE", "NDMI", "MNDWI", "BSI", "SI", "VSSI"]
features = {d: [f"{v}_{d}" for v in bands + indices] for d in dates}
sets = {"November 2024 only": features[dates[0]], "January 2025 only": features[dates[1]],
        "Both monthly composites": features[dates[0]] + features[dates[1]]}

def metric(y, p):
    return {"R2": 1 - ((y-p)**2).sum()/((y-y.mean())**2).sum(),
            "RMSE": np.sqrt(np.mean((y-p)**2)), "MAE": np.mean(np.abs(y-p))}

rows = []
for nutrient in ["N", "P", "K"]:
    y = df[nutrient].to_numpy(float)
    for algo in ["RF", "XGB"]:
        base = load(ROOT / "models" / f"final_{algo}_{nutrient}.joblib")["model"]
        for name, cols in sets.items():
            pred = np.full(len(df), np.nan)
            for block in sorted(df.block.unique()):
                tr = df.block.to_numpy() != block; te = ~tr
                m = clone(base)
                m.fit(df.loc[tr, cols], y[tr])
                pred[te] = m.predict(df.loc[te, cols])
            rows.append({"nutrient": nutrient, "model": algo, "covariate_set": name,
                         "n_predictors": len(cols), **metric(y, pred)})
out = pd.DataFrame(rows)
out.to_csv(RES / "12_temporal_ablation_same_outer_folds.csv", index=False)
print(out.round(4).to_string(index=False))
