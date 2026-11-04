# Upload checklist — R2

This folder is a new local re-upload package. It does not alter any remote GitHub repository.

1. Review `README.md`, especially the coordinate-release note.
2. Create a new GitHub release/tag, e.g. `v2.0.0-r2`.
3. Upload this folder's contents, excluding no tracked files.
4. Attach the 11 GeoTIFFs from the local `FINAL/maps` folder to Zenodo or the release archive; compare their SHA-256 values with `outputs/maps/MAP_ARCHIVE_SHA256.csv`.
5. Replace DOI placeholders in the repository metadata only after Zenodo mints the release DOI.

Suggested commands:

```bash
git init
git add .
git commit -m "v2.0.0-r2: corrected mapping workflow and reviewer-response outputs"
git branch -M main
git remote add origin https://github.com/<ACCOUNT>/<REPOSITORY>.git
git push -u origin main
```
