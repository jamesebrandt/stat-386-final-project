# Package reproducibility update

**TL;DR:** The package now bundles the FIRMS JSON, requests WFIGS and perimeter sources at build time, returns built tables in memory, and saves outputs only when a destination is supplied.

- Decision: Include AJ's existing FIRMS JSON in package distributions; do not download FIRMS during the workflow.
- Decision: `firelink.build()` returns tables in memory. `output_dir` / CLI `--output-dir` opt into Parquet and GeoJSON files in a user-chosen folder.
- Simplification: Remove the unused yearly FIRMS CSV downloader/CSV loader path and the redundant one-scenario loop in the builder.
- AI assistance: AJ asked how to make the package workflow more reproducible and easier to follow. The assistant reviewed package paths and docs, then updated the builder, bundled resource configuration, tutorial, and reference.
- Limitation: WFIGS and perimeter data are requested live, so those sources may change between runs.
- Follow-up: Removed retrieval-time metadata timestamps and the unused WFIGS JSON loader. The builder now trusts the FIRMS Utah archive boundary; a rebuild will retain seven edge detections previously clipped from the committed processed output.
- Rebuilt `data/processed/` on 2026-12-13 using the bundled FIRMS JSON and live WFIGS/perimeter requests. Outputs: 11,419 incidents, 56,261 detections, 4,653 satellite fires, 587 matched incidents, and 367 relevant perimeter features. The CLI now reports GeoJSON feature counts correctly.
- Reworked `tests/test_firelink.py` for the current package workflow: bundled/custom FIRMS JSON loading, no-save in-memory build, and optional output/load. All 19 tests passed; build source requests are mocked.
- Tutorial follow-up: Removed the custom `save_processed()` helper after AJ preferred a brief note that users can save DataFrames with whichever tools/formats they like. (The initial helper was reverted.)
- Built `dist/firelink-0.1.0-py3-none-any.whl` with Hatchling and imported directly from the wheel; `firelink.load_firms()` read 56,263 bundled FIRMS rows. Hatchling and pip were absent from the local environment, so pip was bootstrapped and Hatchling installed locally to perform the build. No project dependencies or lockfile were changed.
- Rebuilt distributions with the course workflow, `uv build`, producing the wheel and source archive. Imported from the wheel and confirmed `load_firms()` reads 56,263 rows.
- Replaced the stale root README with package/release installation guidance, project overview, build example, live-source caveat, and repository rebuild instructions.
- User workflow preference: do not create pull requests; AJ will open PRs manually.
