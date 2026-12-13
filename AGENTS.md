# Rules for this project

Start here: this file, then `PROJECT_TLDR.md` (status, open questions, next steps, file map), then the assignment.

Read the final project instructions before you edit anything. The assignment is `docs/STAT386_Final_Project_Description_Fall_2026.pdf`. A text copy is in `docs/final-project-instructions.md`.

Ask about anything you are unsure about, especially before you change the project. Wait for an answer before you make that change.

Do not change the question, the data, or what we claim the numbers mean unless the group agrees. Do not invent data, sources, or results. The size of a fire when it is first reported is not how big it ends up.

Keep a record in `records/` of how we use AI, so we can write the technical report from it. As we go, write down:

- the decisions we make
- the dead ends we hit
- short summaries of the prompts and responses we actually use

Keep those notes short. Do not paste whole chats, passwords, or tokens.

## Pull requests and merging

- Never push to `main`. Use a branch and a pull request for every change.
- **User preference:** AI assistants should not create pull requests; AJ will handle PR creation.
- Anyone can merge, no review needed. An AI may merge its own pull request when everything below is true. Use a merge commit, not squash or rebase.
- Before merging:
  - the pull request says what changed and why
  - a short note in `records/` covers it
  - `PROJECT_TLDR.md` is current (date, findings, next steps, file map)
  - no passwords, keys, tokens, `.env` files, or large raw data (commit the download script instead)
  - code and tests run, once we have them

## Keep it easy to follow

- Start each doc with a one-line TL;DR.
- Put exploration in `scratch/<date>/`.
