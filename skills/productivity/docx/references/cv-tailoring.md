# CV tailoring for a job description

## Workflow
1. Read the source CV with python-docx (`python -c "from docx import Document; d=Document(path); print('\\n'.join(p.text for p in d.paragraphs))"`) or `docx_read.py --text`.
2. Extract hard eligibility criteria and behavioral keywords from the JD; map each to truthful evidence in CV. Prioritize evidence and measurable outcomes over keyword stuffing.
3. Tailor summary and reorder the most relevant experience. Preserve the applicant's actual job titles, dates, metrics, and coursework; do not manufacture courses, tools, responsibilities, or proficiency levels.
4. Incorporate confirmed corrections from the user (email, GPA, relocation willingness) as the latest source of truth. Keep GPA in Education, and do not duplicate it in the summary unless there's a specific formatting reason.
5. For a .docx CV, direct `python-docx` generation with explicit styles is usually more reliable than the helper JSON spec. If using `docx_create.py`, its `styles` must be a list of objects each with `name`, not an object keyed by style name; every block-referenced custom style must be declared. Built-in `List Bullet` is supported.
6. Use a clean, ATS-readable layout: one column, conventional headings, no decorative tables or text boxes. Keep the CV concise and ensure the latest degree/GPA/contact are easy to find.
7. Verify output by extracting text and running `docx_validate.py`; confirm contact details, GPA, headings, and important bullets are present, and no invented JD-fit content slipped in. Deliver the actual file attachment via `MEDIA:<absolute path>`.

## Pitfalls
- Never insert a course merely because it matches the JD; include only courses confirmed in the original CV/transcript.
- Avoid adding specific Excel capabilities (e.g. VLOOKUP, pivot tables, financial modelling) unless the applicant confirmed them; generic Excel is safer when the source only says Excel.
- Do not claim scholarship is merit-based, financial reporting/audit-ready, or quantify success in a different way unless the source supports it.
- Do not duplicate scholarship and competition achievements in multiple CV sections; place each once.
- Match stated dates and current status carefully: if current-role dates appear inconsistent with the calendar, retain the provided source dates or ask before changing them.
- Never estimate application acceptance odds with unsupported percentages; give a conditional fit assessment against explicit requirements instead.