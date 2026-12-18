# Repository instructions for AI agents

When the user asks for a report from this repository or provides the repository URL:

- Work from a complete local clone with this directory as the project root. Do not rely on GitHub webpage text as the report source.
- Load `.opencode/skills/synthesis-report/SKILL.md` and all four files under its `references/` directory. Check `README.md` and `COURSE_REQUIREMENTS.md` for setup and evaluation requirements.
- Install the pinned report dependencies with `python -m pip install -r requirements-report.txt` when needed.
- Select one complete `results/<run_id>/` execution. Verify its `run_manifest.json`, `report_context.json`, all manifest artifact hashes, evidence, saved model outputs/failures, and figures before writing. Do not rerun external AI or chemistry models when stored evidence is sufficient.
- Have Solar Pro4 author a new report from the verified evidence under the active Skill contract. Never copy or lightly edit a completed report or test fixture as the newly authored report.
- Validate the Markdown, render a new DOCX, and inspect content, image preservation, figure layout, `validation.json`, and `SHA256SUMS.txt`. Use `--docx-only` only when DOCX alone is requested; in that mode PDF and page-count checks remain unverified. Otherwise follow the README's DOCX/PDF procedure.
- If authentication or a required verified input is unavailable, report the blocker rather than claiming completion.
