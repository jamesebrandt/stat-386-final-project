# Package reproducibility update

**TL;DR:** The package now bundles the FIRMS JSON, requests WFIGS and perimeter sources at build time, returns built tables in memory, and saves outputs only when a destination is supplied.

- Decision: Include AJ's existing FIRMS JSON in package distributions; do not download FIRMS during the workflow.
- Decision: `firelink.build()` returns tables in memory. `output_dir` / CLI `--output-dir` opt into Parquet and GeoJSON files in a user-chosen folder.
- Simplification: Remove the unused yearly FIRMS CSV downloader/CSV loader path and the redundant one-scenario loop in the builder.
- AI assistance: AJ asked how to make the package workflow more reproducible and easier to follow. The assistant reviewed package paths and docs, then updated the builder, bundled resource configuration, tutorial, and reference.
- Limitation: WFIGS and perimeter data are requested live, so those sources may change between runs. No workflow tests were run in this session.
