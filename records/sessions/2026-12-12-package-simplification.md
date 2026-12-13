# Package simplification session

**TL;DR:** On `firelink-package`, the group-approved scope is wildfire-only, S-NPP-only, satellite-first matching, with recurring-hotspot analysis retained.

- Decisions confirmed by AJ: drop weather and RX analysis, remove the original point join, and use only the S-NPP archive AJ downloaded. Keep recurring-hotspot analysis.
- AI work: removed weather acquisition/build code, RX classification path, overpass helper exports, point-join implementation, and all-satellite processing; updated the app to S-NPP only.
- Removed tests that exercised the discontinued point join and overpass-count helper; retained the satellite-first lead-time test.
- Synced processed tables: 11,419 WF incidents, 56,256 S-NPP pixels, and 11,419 `snpp` match rows; recomputed recurring cells/labels from the S-NPP subset of committed outputs, which the pipeline sources from AJ's archive. Removed all-satellite, RX and weather tables.
- Synced `notebooks/02_satellite_fire_eda.ipynb`: removed the point-join comparison, RX/weather analysis, and newer-satellite comparison; cleared stale outputs and removed affected figures. Updated `data/README.md` (data dictionary).
- Follow-up decision: S-NPP only. The build now reads the committed S-NPP archive and no longer downloads or builds alternate satellite sets; the app, notebook, processed tables, and data dictionary now have one `snpp` scenario. Recurring cells and labels were recomputed from S-NPP pixels; removed multi-satellite outputs and figure.
- Deferred by request: website docs and `PROJECT_TLDR.md`; review the latter after the group is confident in the work.
- Verification: 10 Python files and 12 notebook code cells parsed; processed row counts and one-satellite/one-scenario values checked. `uv run pytest` remains unavailable because `uv` is not on PATH and the local `.venv` lacks pytest. The full pipeline and notebook were not executed.
