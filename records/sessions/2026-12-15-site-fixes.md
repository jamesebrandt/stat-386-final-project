# Site fixes before submission

**TL;DR:** Fixed the four broken "View source" links, named the final release (v1.0.0) on the site, and added how we checked AI-assisted work to the report's AI paragraph.

- James asked Claude (Claude Code) to look over the finished site and repo before AJ submits, then to make the fixes it found.
- Checks run: all four live pages load with no TBDs; every internal link works; the app opens signed out; the tutorial, followed exactly in a new empty project, installed `firelink` 1.0.0 from the `v1.0.0` tag and printed 11,419 records and 587 matched; `uv run pytest` passed 29 tests.
- `website/_quarto.yml`: added `repo-subdir: website`. The "View source" links pointed to `/blob/main/report.qmd` (404) instead of `/blob/main/website/report.qmd`.
- `website/index.qmd` and `website/report.qmd`: linked the final release, v1.0.0. The assignment asks the submission to identify the final commit or release; before this it appeared only in the tutorial's install command.
- `website/report.qmd`, AI usage: added the sentence on how AI-assisted work was checked (the assignment asks how it was used and how it was verified) and fixed typos ("Claude Code", "repository's", a sentence fragment, "keep the scope focused").
- Verified by rendering the whole site and checking the new links return 200 and the tutorial still executes (587 matched).
- Render gotchas: Quarto finds no pages when the repo sits under a hidden folder such as `.worktrees/` (it renders only `robots.txt` and `sitemap.xml`), so render from a normal folder. The Python that Quarto uses needs `firelink`, `pyyaml` and `ipykernel`.
- Not published: the live site changes only after someone re-renders and runs `quarto publish gh-pages`.
