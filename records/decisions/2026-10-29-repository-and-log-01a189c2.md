# Decision: Repository setup and project research log

- Recorded: 2026-10-29; Codex; America/Denver.
- Status: User-requested setup; private visibility is an agent-selected initial default.
- Approver and evidence: James requested a new GitHub repo in Downloads, a README,
  agent rules, and records for the technical report. He did not specify visibility.
- Related session: [Rewrite the README and the rules](../sessions/2026-10-29-readme-and-rules.md). The long setup note was deleted.
- Supersedes / superseded by: The long log instructions were dropped later the same day. Short notes in `records/` are enough. See the rewrite session. Issue #1 stays.

## Context and uncertainty

Inspection found an assignment PDF and empty records folder in the earlier BYU
project directory, with no Git repository. The handoff screenshot was incomplete
and cannot establish an entire prior conversation or all prior attempts.

## Choice and rationale

Create `jamesebrandt/stat-386-final-project` and a local clone named
`stat_386_final_project` in Downloads, as requested. Preserve the PDF and the old
BYU folder. Use private visibility initially while the team decides publication
and access; do not infer permission to publish course materials publicly.

Use `AGENTS.md` as the canonical rules file and `records/` as the project research
log, with one file per session and separate durable decision records. This keeps
collaborators from editing one shared transcript file and makes report evidence
easy to find. Track live work in a single GitHub issue registered on James's
existing dashboard, as his shared workspace policy requires.

## Alternatives and trade-offs

A public repository would simplify access but was not explicitly selected and
requires reviewing what can be shared. Private visibility requires collaborator
invitations and a later plan for public/access-permitted deliverables. A verbatim
chat archive would be bulky and risk including private details; summaries retain
the material adopted reasoning. Logs require deliberate updates and human review;
rules do not guarantee recording. No package or app code was added because data,
scope, and functionality have not been agreed on.

## Evidence and verification

The original PDF was read in full. GitHub creation, tracking, and repository
verification are documented in the related session, with checks added after they run.

## Revisit when

The team agrees on publication, collaborator access, or project structure for
the proposal. Review source-sharing rights before making course materials public.
