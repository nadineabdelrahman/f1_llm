# Person 4: Session state and integration

Merge these new files into the existing milestone3 root; no replacements to Persons 1–3. Activate the existing virtual environment, then:

```bash
python -m pip install -r requirements-person4.txt
python -m ui.test_session
python -m streamlit run app.py
```

Open the Local URL displayed in the terminal (normally http://localhost:8501). Keep the existing `.env` and `config.txt` local. Do not include them, the virtual environment, caches or private logs in GitHub. See the submission requirements in the assignment; merge the project's main README and final report before submitting the private Milestone3 branch.

## Design
- Chat: session-state cache, pending clarification, conversation history, two distinct model selections, detected intent and entities, template, Cypher, parameters and raw projected rows; refusal without trace, API errors displayed only as `API connection error` with the grounded direct-reading fallback. The rule classifier is the initial default; change after Person 1's refreshed comparison if appropriate. Improved prompt uses the refusal instruction measured in the existing LLM report, default model GPT-OSS 120B.
- Optional actual KG subgraph for race podium queries: an additional fixed, parameterized, bounded read-only query collects existing Race, Circuit, Result and Driver nodes and their relationships for the retrieved podium rows. Draws the graph plus node/edge tables and statements. Aggregate and other projected results remain values. The graph is supplemental evidence, not used to invent new answer facts.
- Prediction: chat route switches views. Driver/race identifiers, constructor where named, grid/qualifying rank, and numeric `feature_name=value` inputs are recognized; any remaining fields use known historical pre-race row values or training medians/modes, visually labelled by gray captions. Every feature is editable. Numeric valid ranges are 2014–2020 training minima/maxima, integers where appropriate, category choices from modeling table, and original predictor validation. Out-of-range historical cases may require editing (do not represent edited values as original race facts). For historical rows, matching driver/team/circuit/round enables KG evidence and actual finish; otherwise unavailable. Actual finish is display only. Rates are 0–1 fractions. Recent driver points/finish are averages over previous recorded entries. Original model and SHAP unchanged. No model fitting.
- Logging: `logs/llm_turns.jsonl` receives per-turn records, including model, prompt, context, query, parameters, answer, latency, and tokens; deterministic turns have no prompt/model/tokens because no API call took place. Logs may contain user questions; review before sharing.

## Live acceptance checklist
1. Run session smoke test; all 13 turns should pass.
2. Ask `How many wins did Lewis Hamilton have in 2021?`, then `And in 2020?`, then `What about Norris?`. Inspect cache and compare both answers.
3. Ask `How many wins did Schumacher have in 2000?`, then `Michael Schumacher`. Check clarification thread.
4. Ask `Who won the 2019 German Grand Prix?` and inspect actual subgraph and raw rows. Ask `Who won the Champions League?` and ensure no trace and cache retained. Ask `How many points did Lewis Hamilton score in 1950?` and ensure refusal.
5. Ask `Predict Norris at the 2024 Miami Grand Prix.` The prediction view should open and fill fields. Click Predict. Inspect original probability/class, SHAP, two LLM explanations, pre-race context and actual finish. Change grid to `999`, click Predict: must show validation error and no probability. Try an empty numeric input. For manual mode, choose unspecified driver/race and edit all needed features; unknown actual finish is expected.
6. Test missing key by temporarily renaming `.env` and unsetting GROQ_API_KEY in terminal, then restart app; both answer columns must show the direct factual fallback and `API connection error`. Restore key securely afterward.
7. Check `logs/llm_turns.jsonl` for both model records and refusals. Do not expose keys.

## Architecture for the report
```mermaid
flowchart TD
  U[Streamlit chat] --> S[Session cache and clarification]
  S --> I[Intent classification and entity extraction]
  I -->|Historical| R[Fixed Cypher templates]
  R --> K[(Original Neo4j knowledge graph)]
  K --> R
  R --> L[Grounded prompts / two LLMs]
  L --> U
  I -->|Prediction| F[Editable pre-race features]
  M[Original saved M1 model and preprocessing] --> P[Probability and threshold]
  F --> P
  P --> H[Live SHAP]
  K --> C[Strict pre-race context]
  H --> E[Grounded explanation]
  C --> E
  E --> V[Prediction view: plot and explanation]
  U --> G[Turn logs]
  V --> G
```

## Verification and limitations
Python syntax checked. Rule-based cache controller tested against actual Person 2 preprocessing and routing code and CSV entity catalogs with stubbed database and embedding model; this does not verify live DB, real neural inference, Streamlit rendering, Groq or the local predictor implementation. Live smoke test and UI checklist are required. No graph schema changes. The interface handles common slot-replacement follow-ups; compound/ambiguous conversational instructions may need rephrasing. Supported scope is fixed to the historical templates, not arbitrary F1 queries. Person 3's independent human ratings and the merged report remain separate tasks.
