# Decision: Pull request and merge rules

- Recorded: 2026-11-06; James Brandt with Claude Code.
- Rules: every change goes through a branch and pull request; anyone may merge with no review; an AI may merge its own PR when the checklist in `AGENTS.md` is met; use merge commits. No deadline freeze and no extra approval step beyond the existing "group agrees" rule for the question, data, and claims.
- Why: a few people working mainly through AI tools, new to GitHub. Goal is a clean, current `main` that new models can orient to quickly (`AGENTS.md` start-here line, `PROJECT_TLDR.md`, a TL;DR atop each doc).
- Dead end: an automated check script and GitHub Action were drafted, then dropped at James's request in favor of brief written rules.
- Revisit if: mistakes slip into `main`, or the repo goes public / gets GitHub Pro so GitHub can enforce the rules.
