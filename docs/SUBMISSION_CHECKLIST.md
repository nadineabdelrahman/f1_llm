# Final submission checklist

Deadline: 10 December 2026 at 23:59. Follow the actual Milestone 3 PDF, pages 7–8.

## Finalization on the team's working computer

1. Preserve the freshly regenerated `evaluation/intent_results.csv` and both confusion-matrix PNGs. The latest run reported rule accuracy 0.96, embedding accuracy 0.88. The final report generator reads the actual current CSV; it does not invent confusion matrices from aggregate accuracy.
2. Keep the existing successful QA, SHAP and LLM evaluation results. If applying the final code patch, run `python -m evaluation.run_final_checks`. It runs the original 43 QA cases, five new query edge cases, the 13 session checks, controlled missing-key/connection-error tests, and a synthetic SHAP plot-label check. It saves the actual results and preserves prior successful QA evidence if a live rerun fails. The final patch changes selected query edge cases and adds a circuit prefill; previous frozen LLM evidence remains a historical experiment, not a claim that newly modified queries were all re-evaluated by the LLM.
3. Optional live fallback check: use a separate terminal, `F1_DISABLE_LLM=1 python -m streamlit run app.py --server.port 8503`, open http://localhost:8503 and ask a known in-domain question. Both answer columns should show `API connection error` and the retrieved facts. Stop the temporary process; the normal app still has its real API key. Also test a prediction message naming a circuit but no historical race to verify the new prefill.
4. Two different team members independently complete `evaluation/llm_results/qualitative_ratings.csv` (see HUMAN_RATINGS.md). Fluency and causal-language flag are required for all 120 items per rater. Optional correctness/faithfulness may remain blank if not assessed.
5. Run `python -m evaluation.finalize_submission`. Confirm that all mandatory local data checks pass and that the generated `Milestone3_Report.pdf` contains the latest intent metrics, both confusion matrices, actual human rating summary and the complete report. If the script reports missing values or mismatched evidence, resolve them before submission. This script cannot verify GitHub permissions or the TA's acceptance.
6. Review the report and add/confirm team member names and IDs if your course submission requires them. The original brief does not specify a particular cover-page format, so no unverified student names or IDs are invented. The architecture diagram and the evaluated metrics are generated from the project data.

## GitHub steps

From the root of your existing team repository (do not create a second conflicting repository):

```bash
git status
git branch --list Milestone3
# If the branch exists:
git switch Milestone3
# Otherwise, from the intended base branch:
# git switch -c Milestone3
```

Before staging, confirm that local credentials are ignored:

```bash
git check-ignore .env config.txt
# This should print both paths.
git ls-files -- .env config.txt
# This should print nothing. If either is tracked, remove it from the index.
# git rm --cached -- .env
# git rm --cached -- config.txt
```

Review tracked files and history for secrets; deleting from the current index does NOT remove old secrets from Git history. Rotate any credentials that were exposed in earlier files, chats, or commits and follow your team's safe history-cleaning process if necessary. Keep example files, not the real key/password. Also check that all evaluation artifacts, source files, saved model/preprocessing and final report are included. `logs/` is intentionally ignored; the reviewed example is `evaluation/sample_turn_log.jsonl`.

```bash
git add -A
git diff --cached --stat
git status
git commit -m "Complete Milestone 3 Graph-RAG assistant and evaluation"
git push -u origin Milestone3
```

Use the existing GitHub repository and verify the exact `Milestone3` branch (case-sensitive) contains the final README, report, test sets, evaluation scripts, source modules and model artifacts. Do not push another teammate's unrelated changes without coordinating. The repository must stay **private** until the first five minutes of the evaluation in front of the TA, then the team changes it to public as instructed. Submit the repository through https://forms.gle/A43ddkNJEt3CJ8p67. Repository settings, remote push and form submission must be completed by the team; the package does not do these automatically.
