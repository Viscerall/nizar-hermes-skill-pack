# LaTeX Math Worksheet Recipe

Use this reference for a worksheet or problem set whose deliverable contains equations, integrals, matrices, probability notation, or multi-step derivations.

## Build sequence

1. Preserve the supplied problem statement in a working text file. Normalize only formatting needed for LaTeX; do not silently change symbols, bounds, numbering, or decimal values.
2. Make a checklist of every problem and subpart. Solve and independently recalculate the results before writing the final source. For probability work, check normalization and that marginal/conditional densities have their stated support.
3. When the worksheet is one of several (one deliverable per meeting, session, or chapter), build each as its own `article` with its own header naming the session and topic, and compile each to its own PDF. Do not merge them into one document unless asked — the user submits them separately.
4. Create an `article` document with at least 11 pt text, `amsmath`/`amssymb`, `tcolorbox`, and comfortable equation spacing such as `\setlength{\jot}{6pt}`. Put each problem in a light-gray `tcolorbox`, followed immediately by `\textbf{Jawaban}` and bold `(a)`, `(b)`, ... labels. Define a `\final{}` macro wrapping `\boxed{\displaystyle #1}` so every subpart ends consistently.
5. Put every equation in LaTeX math mode. Use `align*` or `aligned` for sequential equalities and `\boxed{}` for the final result of each subpart. Never encode subscripts, superscripts, fractions, integrals, or Greek symbols as Unicode text.
6. Compile with `xelatex`, `pdflatex`, or `tectonic`. Keep the `.tex` source and engine output together until checks pass. If no LaTeX engine is available, use vector mathtext images as the fallback rather than ReportLab Unicode math.
7. When a build script loops over several `.tex` files, `mkdir -p` the output directory before the first compile. Engines such as `tectonic` abort with "output directory does not exist" rather than creating it, which fails the whole loop on the first file.

## Numeric work for statistics worksheets

For estimation, hypothesis testing, and ANOVA problems, compute every critical value and statistic with `scipy.stats` instead of transcribing printed tables. Tables round to 3 decimals, so a table-based `t`, `z`, or `F` will disagree with a recomputed p-value and make the derivation look internally inconsistent.

- Pull critical values from `stats.t.ppf(1-alpha/2, df)`, `stats.norm.ppf(1-alpha/2)`, and `stats.f.ppf(1-alpha, df1, df2)`; pull p-values from the `sf` forms (`stats.t.sf`, `stats.f.sf`, `stats.norm.sf`) to avoid catastrophic cancellation in the far tail.
- Recompute each intermediate the page will display (standard error, pooled variance, margin of error, LSD) in the same script, then copy those exact values into the LaTeX. Rounding an intermediate by hand and then multiplying produces a displayed result that does not match its own inputs.
- Decide the rounding policy once per problem and apply it to both the prose and the arithmetic. A sentence that says "rounded up to 200" followed by a formula substituting the unrounded value is the defect to avoid: either round and use the rounded number everywhere, or keep it unrounded and say so explicitly in one sentence. When both conventions are valid (for example finite-population correction for sample size), pick one, name it, and never mix; note that the two can give different final answers, so the choice is not cosmetic.
- Keep the number of significant digits in a displayed critical value consistent with the value you actually substituted. If `z` is written as `1,96` but `n_0` was computed from 1,959964, show `1,959964` in the substitution line so the reader can reproduce the arithmetic.
- Keep table values only where the problem statement supplies them as given (for example a fixed `MSW` or a stated critical value the instructor wants used); state in the derivation that the value came from the problem.

## When the source key disagrees with the data

Instructor solution keys contain arithmetic errors. Recompute the full decomposition from the raw data before trusting a key.

- For ANOVA, assert the identity `SST = SSB + SSW` on the computed values. A key whose `SST` does not equal its own `SSB + SSW` is wrong, and that single check localizes it immediately.
- Prefer the recomputed values, then add a short visible note in the PDF explaining that the numbers were recalculated from the raw data and that the key's values do not satisfy the identity. A student who is asked why their answer differs from the module needs that sentence already in the document.
- Do not silently follow the key to look consistent, and do not present both values without saying which one is used.

## Verification sequence

Run a fresh compile and inspect the compiler exit status and warnings. Then:

```bash
python scripts/pdf_page_image.py output.pdf --pages 1-N --dpi 150 --out-dir render_check/
python scripts/pdf_read.py output.pdf --text > extracted.json
```

Inspect every rendered page for clipped equations, missing glyphs (`■`), overlapping lines, broken matrices, crowded fractions, broken `tcolorbox` borders, and a question separated from its answer. Check extracted text for every problem number and the final result of each subpart. Recalculate at least one independent check per problem; for probability worksheets, explicitly verify density normalization, marginal normalization, and conditional-density normalization where applicable.

Only after these checks pass, delete `.aux`, `.log`, synctex, and other intermediate build files from the delivery folder. Deliver the PDF, not the source or build artifacts, unless the user asks for them.

## Common pitfalls

- Do not replace a requested derivation with only a decimal answer; the worksheet requires visible intermediate steps.
- Do not trust a successful compile as proof of mathematical correctness; TeX validates syntax and layout, not algebra.
- Do not inspect only a sample page when equations can overflow on later pages; render and inspect the complete page range.
- Do not delete build logs before checking warnings; removing them early hides overfull boxes and missing-reference clues.
- Do not use ReportLab for equation-heavy pages merely because it is already in the PDF toolkit; text-layer Unicode math can lose glyphs or produce unreadable one-line formulas.
- Do not emit `—` (U+2014) or other non-ASCII punctuation into source compiled with `pdfLaTeX` under `inputenc`; it renders as a missing-glyph box. Use the TeX ligature `---` in text mode, and grep the sources for non-ASCII bytes after writing them.
- Do not leave a trailing `\vfill` before the final note. It forces the closing line and conclusion box onto an extra page containing almost nothing, which reads as an unfinished document. Remove the `\vfill` first; if the spill persists, tighten `\parskip`/`\jot` and the top/bottom margins rather than accepting a near-empty page.
- When a page-count check shows an extra page, read the text of the last page to see what spilled before changing layout; the fix is usually one short block, not a rewrite.
- Treat a page that is mostly blank as a defect. A 3-page deliverable that should be 2 pages wastes a sheet and makes the answer look padded.
- Do not edit LaTeX sources with a generic find-and-replace `patch` call whose replacement text contains a backslash-escape sequence. In replacement strings, `\r`, `\n`, and `\t` are interpreted as control characters, so `\right)` can be written to disk as a carriage return followed by `ight)`, silently corrupting every `\left( ... \right)` pair in the block. Write LaTeX through `write_file` or `execute_code` using raw or fully-escaped strings, and after any in-place edit re-read the affected lines and grep for orphaned fragments like `ight)` before compiling. Repairing a mangled block is faster as one clean replacement of the whole `align*` region than as a sequence of token-level fixes.
