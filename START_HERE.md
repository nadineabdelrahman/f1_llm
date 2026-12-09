# Final Milestone 3 update — apply to your current working folder

This is an update package, not a replacement for the entire project. It intentionally does not contain your saved model, datasets, real credentials, original 423 LLM answers, latest intent CSV/matrices, or the qualitative-rating sheet. All of those are already in your working `milestone3` directory. Extract into that folder, preserving the existing files not included in the update.

## Run once

```bash
# In your existing milestone3 folder and activated .venv:
python -m pip install "reportlab>=4,<5"
python -m evaluation.run_final_checks
```

Expected final line: `Final regression groups: 5/5 passed`. The suite does not call Groq or repeat the LLM experiment. It verifies the 43 existing retrieval cases, five new query edge cases, 13 session checks, mocked API failure behavior, and corrected SHAP plot labels. A failed retrieval rerun preserves your earlier successful results.

The original classifier run is already complete: 48/50 rule (96%), 44/50 embedding (88%). Keep its fresh intent_results.csv and confusion-matrix PNGs. The included PDF is a preview using independently recomputed rule results and archived embedding rows, because the updated embedding CSV was not uploaded. The report builder will read your actual latest files.

## Required human ratings

```bash
python -m streamlit run evaluation/rate_answers.py --server.port 8502
```

Open http://localhost:8502. Two different team members independently complete all 120 saved answers as Rater 1 and Rater 2. Only the fluency score and causal-language flag are mandatory under the brief; the two other human annotations are optional. The app saves the CSV as you go. Do not invent ratings. See docs/HUMAN_RATINGS.md if raters use separate computers.

## Final report

After the two independent ratings and regression checks:

```bash
python -m evaluation.finalize_submission
```

The script replaces the draft Milestone3_Report.pdf with the report using your latest actual confusion matrices (computed from the current row-level CSV) and human ratings. It prints a PASS/PENDING checklist and writes evaluation/submission_status.json. Do not submit while mandatory checks are pending. It cannot verify GitHub permissions or the independence of human raters, so the team must review those separately.

## GitHub

Follow docs/SUBMISSION_CHECKLIST.md: use the existing private repository, branch exactly Milestone3, include the final PDF and root README, verify that real keys/passwords are not tracked or in history, then submit https://forms.gle/A43ddkNJEt3CJ8p67 before 10 December 2026 at 23:59. Change repository visibility only at the first five minutes of the TA evaluation, as the brief instructs.

## What was verified while preparing the patch

- All Python source compiled successfully.
- 43/43 original rule/status/parameter fixtures passed offline using saved gold rows (not a fresh Neo4j test).
- Both new driver/circuit routes resolve the intended driver, circuit and year offline.
- 4/4 controlled fallback groups passed using mocked SDK calls; synthetic SHAP display-label check passed.
- Original model bundle, modeling table, preprocessing module and global SHAP CSV matched original Milestone 1 artifact hashes.
- All 423 stored successful LLM answers were retained; a separate refusal audit corrected contraction-handling errors without replacing original metrics.
- The 13-page PDF was rendered and inspected. Human rating fields and live final regression results are still pending.
