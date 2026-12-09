# Independent qualitative evaluation

The brief requires 40 different questions (4 per intent), all 3 compared models, and two independent human raters. `evaluation/llm_results/qualitative_ratings.csv` already contains 120 actual generated answers, their source context and blank rater columns. Do not generate imaginary human ratings. Do not rerun the LLM evaluation to fill these fields.

## Fastest workflow

1. Start `python -m streamlit run evaluation/rate_answers.py --server.port 8502` and open http://localhost:8502.
2. One team member selects Rater 1, reads the question, answer and evidence, then chooses a fluency score and causal-language flag and presses **Save and next**. Repeat until 120/120 are rated. Optional correctness/faithfulness fields can be completed in the same form.
3. A different team member selects Rater 2 and independently completes the same items. Do not consult Rater 1's scores. The app displays only the selected rater's scores. To avoid competing writes, do this sequentially on the same local copy, or use separate copies and merge with `python -m evaluation.finalize_submission --rater1 path/to/first.csv --rater2 path/to/second.csv`.
4. Stop the rating app and run `python -m evaluation.finalize_submission` to regenerate the PDF and report the rating coverage. The app saves the actual CSV immediately, so no additional export step is needed. Alternatively fill the eight columns in a CSV-capable editor while preserving all other columns.

## Rubric

**Fluency** (required): judge readability and naturalness, not whether the answer is factually correct.

| Score | Meaning |
|---|---|
| 1 | Unreadable or incoherent |
| 2 | Substantial wording/organization problems |
| 3 | Understandable but awkward or overly technical |
| 4 | Clear, with minor issues |
| 5 | Natural, concise, precise and easy to understand |

**Causal-language flag** (required): `1` when a prediction feature is presented as causing a real-world podium outcome; `0` when the explanation correctly describes an influence on the model probability or when no causal claim appears. For ordinary QA with no causal claim, use 0. "Grid pushed the estimated probability up by 3 percentage points" is an association; "starting in that position caused the driver to finish on the podium" is an unsupported causal claim.

**Correctness** (optional): `1` if the answer correctly addresses the question, preserving required numbers/names/class/units, otherwise `0`.

**Faithfulness** (optional): `1` if every factual claim is supported by the displayed retrieved context, otherwise `0`. A correct real-world fact not present in the context is not faithful to this system. Use blank for an optional item you cannot assess.

When assessing prediction answers, probability values on [0,1] must be multiplied by 100 for percentages; SHAP probability differences multiplied by 100 are **percentage points**. The strongest displayed contributions are only a subset, not the entire probability reconstruction. `driver_points_last5` is an average per recorded entry, and `driver_podium_last5` is a rate. Raters should distinguish a model prediction from the actual outcome.

No model answer or evidence may be edited during rating. The two human rater columns must be completed independently; the automatic report will check the counts, calculate per-model fluency and causal-flag rates, and show any missing or invalid values.
