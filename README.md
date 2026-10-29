# STAT 386 Final Project: Wildfire Discovery

Hey everyone! I'm excited to work on this project with you. As we discussed in class, our working research question is:

> Are wildfires being discovered at smaller sizes over time, and how might improvements in detection and communication technology relate to that trend?

We're interested in technologies such as satellite imagery and satellite phones, but we still need to find out what the data can actually tell us. In particular, a fire's size when it is first discovered is different from its final burned area. We should keep that distinction clear and avoid assuming that a trend proves technology caused it.

Below are instructions for setting up Google Antigravity and connecting to this repo so we can collaborate. I've also added [AGENTS.md](AGENTS.md) to tell AI assistants to read the assignment first, ask questions when they are unsure, and record the work we use.

The [project research log](records/README.md) in `records/` is our shared lab notebook. It holds summaries of AI conversations we act on, our decisions and reasoning, unsuccessful approaches, verification, and individual contributions. These notes will help us write the technical report and disclose AI assistance accurately. The rules instruct agents to update it as they work; we still need to check that each session was recorded before merging changes.

## Get connected

### 1. Get access to GitHub

Use your existing GitHub account, or create one at [GitHub](https://github.com). Send James your GitHub username so he can invite you, and accept the invitation before cloning. The repo is private initially:

[jamesebrandt/stat-386-final-project](https://github.com/jamesebrandt/stat-386-final-project)

Your Google sign-in for Antigravity and your GitHub sign-in are separate. They do not need to use the same email address, and signing into Antigravity does not grant access to the repo.

### 2. Install Antigravity and sign in

Download **Antigravity IDE** for your operating system from the [official download page](https://antigravity.google/download). This is the editor version with a file browser and project chat. Follow the installer, launch the app, and sign in with your existing personal Google account when prompted. Use the browser sign-in flow rather than putting passwords or tokens in chat. See Google's [getting-started guide](https://antigravity.google/docs/getting-started) and [sign-in guide](https://antigravity.google/docs/install/).

If you only have a school or work account and sign-in is blocked, ask before creating a new account or buying anything. Google documents personal and enterprise sign-in separately.

### 3. Clone the repo once

You need [Git](https://git-scm.com/downloads) installed. In a terminal, `git --version` should print a version. The [GitHub CLI](https://cli.github.com/) is useful for signing in and opening pull requests; if installed, run `gh auth login` and follow its browser prompts using your own GitHub account.

Choose a parent folder where you want the project, such as Downloads. Open that folder temporarily in Antigravity, then paste this into its chat:

```text
Help me clone https://github.com/jamesebrandt/stat-386-final-project.git
into a folder named stat_386_final_project inside the folder I have open.
First check whether the destination already exists. If it does, inspect its
Git remote and status and ask me what to do; do not overwrite or delete it.
If Git or GitHub authentication is missing, help me set it up through the
normal installer/browser sign-in flow. Never ask me to paste a password
or access token into chat.
After cloning, read AGENTS.md and the complete final-project instructions
it links to. Summarize the requirements and ask about anything unclear.
Do not start analysis or edit project files yet. Tell me the exact cloned
folder to reopen as my workspace.
```

If you prefer a terminal, run this **from your chosen parent folder**, only if that destination does not already exist:

```sh
git clone https://github.com/jamesebrandt/stat-386-final-project.git stat_386_final_project
```

Then use Antigravity's **Open Folder** command to open `stat_386_final_project` itself, not Downloads or its `.git` folder. In the standalone Antigravity app, use **New Project → Add Folder** and select this same repo folder. Menu labels can vary by version. [GitHub's cloning guide](https://docs.github.com/en/repositories/creating-and-managing-repositories/cloning-a-repository) explains the terminal flow.

Before your first commit, set your Git name and an email associated with your GitHub account (a GitHub-provided no-reply email is also fine). Run these inside the clone, replacing the example values with your own:

```sh
git config user.name "Your Name"
git config user.email "your-github-email@example.com"
```

### 4. Pull changes before starting new work

Open the repo folder and paste:

```text
Read AGENTS.md and the full assignment before editing anything. Check
the current branch, Git remote, and git status. If I have local changes,
stop and explain how to preserve them; do not reset, stash, or overwrite
them automatically. If this is a clean main branch tracking origin/main,
run git pull --ff-only. If the branch differs or the pull cannot fast-forward,
ask before merging or rebasing. Before editing, help me create a new branch
for my task, confirm you have read the project research-log instructions,
and ask about anything unclear in the task I give you.
```

For a clean `main` checkout, the equivalent commands are:

```sh
git status
git pull --ff-only
git switch -c yourname/short-task-name
```

Work on a branch, review the changes and research-log entry, commit the intended files, push the branch, and open a pull request for a teammate to review. Ask before resolving conflicts or changing shared analysis choices. Cloning is a one-time setup; pulling updates an existing clone.

## Assignment and milestones

Read the complete [final-project instructions](docs/final-project-instructions.md) before changing this project. The [original course PDF](STAT386_Final_Project_Description_Fall_2026.pdf) is authoritative. All dates below are in **2026**, due at **11:59 p.m. in the Canvas course time zone**; check Canvas for updates.

| Milestone | Due | Points |
| --- | --- | ---: |
| Pick a group of 2–3 students | October 30 | 2 |
| Project proposal, approximately 1–2 pages | November 6 | 5 |
| Project consultation | November 13 | 10 |
| Progress update | December 4 | 5 |
| Final project website submission | December 16 | 80 |

The completed project needs:

- A custom dataset assembled through a documented acquisition/curation process, with accessible sources, a data dictionary, and a reproducible preparation workflow.
- Exploratory analysis and visualizations that answer the question while explaining uncertainty, bias, and measurement limitations.
- An installable Python package with reusable cleaning and analysis/visualization functions, `pyproject.toml`, and `uv.lock`, used by both the analysis and app.
- A deployed, interactive Streamlit app that helps readers explore the question and findings.
- A GitHub Pages website hosting the technical report, package documentation, and an executable tutorial, with clear links to the data, app, and repo.
- A report that explains each member's contributions and substantial AI assistance, including how we verified it.

The proposal also needs a feasible data-access plan, intended package and app functionality, a website plan, division of work, and a realistic schedule. Merely downloading an already analysis-ready dataset is insufficient. Follow the course AI policy in addition to the assignment; its complete text is not included here.

## Where things live

| Path | Purpose |
| --- | --- |
| `AGENTS.md` | Shared instructions for AI assistants |
| `STAT386_Final_Project_Description_Fall_2026.pdf` | Original assignment |
| `docs/final-project-instructions.md` | Complete assignment text for easy reading |
| `records/README.md` | How to maintain the project research log |
| `records/sessions/` | Session summaries, adopted AI help, experiments, and contributions |
| `records/decisions/` | Reasons for important project and analysis choices |
| `records/templates/` | Copyable session and decision templates |
| `records/technical-report-outline.md` | Writing outline connecting the logs to the eventual report |
| `.github/agent-project.json` | James's dashboard registration |

[The project tracking issue](https://github.com/jamesebrandt/stat-386-final-project/issues/1) owns current assignments and progress. The research log preserves the history and evidence behind that work. James's [project dashboard](https://github.com/users/jamesebrandt/projects/1) is private; teammates can use the repository issue directly.

This repository currently contains the collaboration setup. No dataset, analysis, Python package, website, or app has been implemented yet. Package installation, reproduction commands, and published links belong here once those deliverables exist and have been checked. Geographic scope, years, usable data sources, and a defensible discovery-size measure still need team agreement during proposal planning. Private visibility is an initial setting; the team must plan how to give the instructor and readers the access required by the assignment.

## Using AI responsibly

Antigravity currently documents support for repository `AGENTS.md` files in its [rules guide](https://antigravity.google/docs/rules). Other tools and versions may load instructions differently. At the start of each new chat, explicitly ask the assistant to read `AGENTS.md` and the assignment, and confirm it did so. For browser-based chats, provide those files and bring the adopted summary back to `records/` yourself.

Record meaningful help while it is fresh, including rejected approaches and checks that failed. An AI-written log is not proof of correctness: inspect the work, verify citations and results, and make sure every teammate can explain what we submit. The research log supplies evidence for the technical report; the final report should tell a connected story for a new reader, rather than reproduce our chat history.
