# Complete final-project instructions

**TL;DR (our summary):** Build a custom dataset, package, Streamlit app, and GitHub Pages site. Due: proposal Nov 6, consultation Nov 13, progress Dec 4, final Dec 16.

Text extracted from [the original STAT 386 Fall 2026 assignment PDF](../STAT386_Final_Project_Description_Fall_2026.pdf). The PDF is authoritative; line breaks, bullets, and table spacing reflect extraction. Read all four pages before editing. This text is course source material, not an instruction to perform every deliverable in the current task.

## Page 1

```text
Final Project
STAT 386 | Fall 2026
Create a custom dataset to investigate a specific question, then follow that question through the data science
process. Bring the complete project together on a GitHub Pages website containing your technical report,
package documentation, and tutorial, with clear links to your dataset, GitHub repository, and hosted Streamlit
app.
This project builds on the Git and GitHub, Python, pandas and NumPy, data cleaning, data acquisition,
visualization, packaging, and communication skills practiced in class and the homework. You will make decisions
about scope, data quality, software organization, communication, and ethics. A successful project explains both
what the evidence supports and what remains uncertain.

Teams and deadlines
Work in groups of two or three students. Individual projects require approval with a clear justification. Every
group member should make substantive contributions and understand the complete project.
The Final Project assignment group is worth 30% of the course grade. All deadlines below are at 11:59 p.m. in
the Canvas course time zone.

  Canvas assignment                                            Due date in 2026                         Points

  Pick a Final Project Group                                   October 30                                 2

  Final Project Proposal                                       November 6                                 5

  Final Project Consultation                                   November 13                                10

  Final Project Progress Update                                December 4                                 5

  Final Project                                                December 16                                80



Question and custom dataset
Choose a focused question that you can investigate within the remaining semester. Identify the observations,
variables, comparisons, and population or setting relevant to your question. Keep the scope small enough to
complete the full project.
Assemble a custom dataset through an API, web scraping, combining sources, or another documented
acquisition process. The dataset should not already be available in the form you use to investigate your
question. Explain your substantive curation decisions; simply downloading a ready-to-analyze dataset and
making a few plots is insufficient.
Make the source data and your custom dataset accessible through public links or included files, with permission
to share them. Document sources, access dates, collection code, the unit of observation, variable definitions,
and relevant coverage limits. Provide a reproducible path from the sources to the analysis dataset. Discuss any
access or sharing restrictions during the proposal and consultation.
Explain your handling of missing values, duplicates, inconsistent formats, joins, and other quality issues. Address
relevant privacy concerns, source restrictions, and potential bias. You may build on your data-acquisition
homework, but identify the earlier work and explain the substantial new analysis, software, and communication
you will develop.



                                                                                             STAT 386 | Fall 2026 | 1
```

## Page 2

```text
Exploratory analysis and interpretation
Use exploratory analysis to answer your motivating question. Begin with data inspection and useful summaries,
then investigate patterns and comparisons that matter for the question. Apply pandas, NumPy, and other tools
where they help the analysis. Explain why your cleaning, filtering, and transformation choices are defensible.
Create visualizations that communicate your findings. Use appropriate plot types, readable labels, units, and
accompanying explanations. Consider group sizes, denominators, and differences in exposure or opportunity
when comparing counts or rates.
Interpret results in context. Discuss missing or unrepresentative data, measurement limitations, alternative
explanations, and the limits of generalizing your findings. Distinguish associations from causal claims. Machine
learning is optional; if used, explain its purpose and evaluate it appropriately.

Reusable Python package
Organize substantive project functionality into an installable Python package stored in your GitHub repository.
Include reusable functions for both data wrangling or cleaning and analysis, modeling, or visualization. Your
analysis and Streamlit app should import and use this package.
Build a package that another person can install and use:
   Organize code into modules with clear responsibilities. Design functions to accept useful inputs rather than
    depend on one hard-coded file path, and expose the intended public functions through __init__.py so
    imports are straightforward.
   Configure pyproject.toml for package installation and dependencies. Include uv.lock and clear setup
    instructions consistent with the course workflow.
   Use consistent naming and formatting, helpful comments, and docstrings that explain important inputs,
    outputs, and assumptions. The README.md should describe the package and provide a clear starting point
    for users.
Provide a documented command or script for preparing the analysis dataset. Separate reusable code from the
notebooks, report, and app that use it. Check installation and the main workflow in a fresh environment.
Publishing to PyPI is not required. Useful pytest tests that execute successfully are encouraged for extra credit.

Streamlit app
Build and deploy a Streamlit app that helps users explore your question and findings. Include meaningful
interaction, such as filtering a subgroup, comparing categories, choosing a time period, or exploring individual
observations. Connect the interaction to the analysis or report; displaying only raw data is insufficient.
Use your package for relevant data processing or analysis. Organize the interface clearly, explain what users are
seeing, and handle empty selections and other foreseeable input problems. Test the hosted version and provide
a prominent link from your GitHub Pages website. The app may be hosted separately while the website remains
the entry point to the complete project.




                                                                                              STAT 386 | Fall 2026 | 2
```

## Page 3

```text
GitHub Pages project website
Publish a GitHub Pages website that gives readers one place to find and understand the complete project.
Quarto is recommended because it connects code, results, and explanation and builds on the course workflow.
The home page should introduce the question and purpose of the project. Use clear navigation to the technical
report, package documentation, and tutorial hosted on the site. Make the dataset, deployed Streamlit app, and
GitHub repository easy to find. Check all links and review the published site for readability and organization.

Technical report
Write the technical report as part of the website for a reader who has not followed your development process.
Develop a connected narrative that includes:
   A clear motivating question, why it matters, and the scope of the project.
   Data sources, acquisition methods, dataset structure, preparation decisions, and ethical considerations, with
    enough detail to reproduce the workflow.
   Exploratory analysis and meaningful visualizations, with key insights tied directly to the motivating question.
   A direct answer supported by evidence, limitations, and reasonable next steps.
Explain analytical choices and results rather than presenting a sequence of code outputs. Cite data sources and
outside material. Include a statement of each group member's contributions and disclose substantial AI
assistance.

Package documentation and tutorial
Host user-facing package documentation on the website. For the functions a user is expected to call, explain
their purpose, arguments, return types, and assumptions, and provide usage examples. Organize the references
so readers can find the functions relevant to their task.
Include a tutorial on the website that walks a new user through installing the package and completing a
meaningful task. Show the required imports, data access steps, function calls, and resulting output, with
explanations that connect the steps. Execute the tutorial code when you render or build the site so the
published results demonstrate that the example works. Follow the published tutorial yourself from a fresh
environment.

Repository organization and reproducibility
Keep code, data, website sources, and assets in appropriate folders. Remove temporary files, local
environments, and other unnecessary files. The README should describe the project and package, link to the
published website, and explain how to install the package and reproduce the main results.
Include a data dictionary and identify raw, prepared, and generated files. Record collection dates and preserve
permitted data snapshots where practical. Keep passwords and API keys out of the repository. Document any
required environment variables without including their values, and identify steps that depend on credentials or
restricted access.




                                                                                             STAT 386 | Fall 2026 | 3
```

## Page 4

```text
Milestone submissions
Use the milestones to obtain feedback and keep the project feasible. Submit the requested materials to the
corresponding Canvas assignment.

Group selection
By October 30, form a group of two or three students and complete the group-selection assignment in Canvas.
Individual projects require prior approval.

Project proposal
By November 6, submit a proposal of approximately one to two pages. State the question, data sources and
acquisition plan, intended analysis, package functionality, Streamlit app concept, website plan, division of work,
and a realistic schedule. Describe likely data or ethical challenges and identify any earlier homework you plan to
extend. Check that the proposed sources are accessible; a completed analysis is not expected.

Project consultation
Complete your consultation by November 13 using the scheduling instructions in Canvas. Bring the proposal, a
repository link, a sample of acquired data or evidence of access, and specific questions. Be prepared to discuss
feasibility, data quality, package design, the app, and the website. Submit a brief summary of feedback, agreed
scope, and next steps.

Progress update
By December 4, submit a concise update with repository and website links, data collection and preparation
status, preliminary findings and visualizations, package progress, and a Streamlit prototype. The website may
still be in progress, but its planned organization should be visible. Identify obstacles, remaining tasks, and each
group member's responsibilities through December 16.

Collaboration and AI assistance
Use Git and GitHub throughout the project, with meaningful commits and branches, pull requests, or issues
where useful. Record each member's contributions. Every member should be able to explain the data, code,
analysis, and conclusions.
Follow the course AI policy. You are responsible for checking AI-assisted code, analysis, citations, and
explanations. Document substantial AI assistance, including how it was used and how you verified the result. Do
not submit fabricated data, sources, or results, or work you cannot explain.

Final submission
By December 16, submit the URL of your published GitHub Pages project website in Canvas. From that page, the
instructor and TAs should be able to reach the report, documentation, tutorial, data, working Streamlit app, and
repository without searching through unrelated files or submissions. Confirm access and identify the final
commit or release in the repository.
The final submission is worth 80 points. Your work will be evaluated as a complete project, including the
suitability and originality of the data, reproducibility, useful software, analytical judgment, and clear
communication. Review the entire published project as a reader and user before submitting.




                                                                                               STAT 386 | Fall 2026 | 4
```
