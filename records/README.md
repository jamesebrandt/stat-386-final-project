# Project research log

This is our shared lab notebook and evidence for the technical report. Record
human decisions as well as AI help, including unsuccessful work. It is not a
verbatim chat archive and does not replace the report's connected narrative.
The [tracking issue](https://github.com/jamesebrandt/stat-386-final-project/issues/1)
owns live progress and assignments.

## A lightweight routine

1. Read `AGENTS.md` and the complete assignment before editing.
2. Copy [the session template](templates/session.md) into `sessions/`. Name it
   `YYYY-MM-DD-person-tool-short-topic-unique-id.md`; use your actual local date,
   identify the time zone, and add a short unique suffix to avoid collisions.
3. During work, add concise summaries of the prompts/responses used, decisions,
   experiments, failures, verification, and each person's contribution. Include
   human-only decisions and browser chats when they influence the project.
4. For a durable choice, copy [the decision template](templates/decision.md) into
   `decisions/`, use a similarly unique filename, and link it from the session.
   Record who approved it; an AI recommendation is not team approval.
5. Review the entry with the actual diff/results and include it with the related
   commit or pull request. Add the final commit link in the PR or a later dated
   note; do not invent a hash or create an endless self-referencing commit cycle.

Use one session file per person/chat rather than competing edits to one giant
file. Continue your own file when a chat spans multiple tasks, separating dated
activities clearly. Link related sessions. Preserve history with dated addenda;
when a decision changes, link a new record explaining what superseded it.

## What belongs in a useful entry

| Record | Useful detail |
| --- | --- |
| Prompt and response acted on | The request in your own words, the recommendation, what we adopted or changed, and where it affected the project |
| Decision | The choice, rationale, alternatives, trade-offs, approver, and evidence |
| Dead end | What we tried, the observed failure or limitation, why we stopped, and what would justify trying again |
| Verification | Actual command, data check, citation check, or review; its result and remaining limits |
| Contribution | Person, specific work, supporting file/PR/commit, and the separate AI role |

Record every substantive decision, not every keystroke. If no dead end occurred,
say so. If a model/version, prior transcript, test outcome, or approval is unknown,
write "unknown" or "not verified". Distinguish a proposal from an adopted change,
an agent check from human review, and a result from a hypothesis.

Keep credentials and private/restricted material out of records. Summarize rather
than paste entire chats. Logs are not created by a background recorder: the human
or assistant doing the work must write them, and teammates must check them.

## Turning the log into the report

Use [the technical-report outline](technical-report-outline.md) to connect the
question, data choices, methods, findings, and limitations. Cite session/decision
records during drafting, and cite original data and outside sources in the report.
Summarize individual contributions and substantial AI assistance accurately,
including what was checked and how. Do not claim that an unreviewed AI draft has
been approved by a human. Keep significant failed approaches when they explain a
choice or limitation; the report need not reproduce every setup command.
