# Repository instructions for AI agents

When the user asks for a report from this repository or provides the repository URL:

- When the user provides a GitHub URL and asks for a report, do not answer from webpage text. Check whether a complete local project exists; if not, clone or download the whole repository. Set the project root as the working directory.
- Load `.opencode/skills/synthesis-report/SKILL.md` and all four files under its `references/` directory. Check `README.md` and `COURSE_REQUIREMENTS.md` for setup and evaluation requirements.
- Install the pinned report dependencies with `python -m pip install -r requirements-report.txt` when needed.
- Select one complete `results/<run_id>/` execution. Verify its `run_manifest.json`, `report_context.json`, all manifest artifact hashes, evidence, saved model outputs/failures, and figures before writing. Do not rerun external AI or chemistry models when stored evidence is sufficient.
- Have Solar Pro4 author a new report from the verified evidence under the active Skill contract. Never copy or lightly edit a completed report or test fixture as the newly authored report.
- Continue through actual Markdown validation, new DOCX and PDF rendering, and execution of the matching validators. A chat response, Markdown-only file, command suggestion, or unexecuted self-check is not completion. Report success only when required files exist and their validators pass. Use `--docx-only` only when the user explicitly requests it or excludes PDF; record PDF and page-count checks as unperformed/unverified.
- Resolve environment problems where possible. If authentication or required verified input remains unavailable, report the actual error, completed steps, missing outputs, and incomplete status. Never bypass validators or copy a completed report as a new one.

