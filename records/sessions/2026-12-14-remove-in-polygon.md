# Remove unused polygon helper

**TL;DR:** Removed `in_polygon` from the package because the analysis does not use it and its standalone use case was not needed for this project.

- Removed the implementation, top-level export, corresponding unit test, and package-reference entry.
- AI-use note: AJ requested an audit for unused package functions, then asked to remove this unused helper; the assistant traced references and removed the associated code and documentation.
