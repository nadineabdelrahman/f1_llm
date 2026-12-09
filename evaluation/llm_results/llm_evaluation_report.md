# LLM evaluation
All models receive identical frozen retrieved evidence per case. Gold targets come from independently selected Person 2 queries.
Correctness, faithfulness and fidelity here are automatic lexical proxies; human ratings are required for semantic claims. Failed API calls are excluded from quality and latency means and counted separately. Production refusals are deterministic; the experiment explicitly calls the LLM on refusal cases.
## Comparison
| model | style | successful | attempted | correctness | faithfulness | refusal | fidelity | latency | input_tokens | output_tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| openai/gpt-oss-20b | zero_shot | 47 | 47 | 0.914894 | 0.893617 | 1 | 0.8 | 0.892059 | 692.510638 | 185.957447 |
| openai/gpt-oss-120b | zero_shot | 47 | 47 | 0.851064 | 0.87234 | 0 | 1 | 1.052395 | 692.510638 | 205.893617 |
| qwen/qwen3.8-27b | zero_shot | 47 | 47 | 0.914894 | 0.787234 | 1 | 1 | 3.160845 | 702.829787 | 128.191489 |
| openai/gpt-oss-20b | few_shot | 47 | 47 | 0.914894 | 0.893617 | 1 | 0.8 | 0.781134 | 857.510638 | 186.106383 |
| openai/gpt-oss-120b | few_shot | 47 | 47 | 0.93617 | 0.851064 | 1 | 1 | 1.034187 | 857.510638 | 189.680851 |
| qwen/qwen3.8-27b | few_shot | 47 | 47 | 0.93617 | 0.893617 | 1 | 0.8 | 0.933758 | 874.829787 | 67.553191 |
| openai/gpt-oss-20b | improved | 47 | 47 | 0.93617 | 0.893617 | 1 | 0.8 | 0.72164 | 889.510638 | 193.787234 |
| openai/gpt-oss-120b | improved | 47 | 47 | 0.957447 | 0.87234 | 1 | 1 | 0.856076 | 889.510638 | 196.212766 |
| qwen/qwen3.8-27b | improved | 47 | 47 | 0.893617 | 0.893617 | 1 | 0.8 | 1.67735 | 908.829787 | 78.87234 |

## Before and after
Weakest pooled zero-shot quality metric: **refusal**. Improvement: For no_results and out_of_scope, output exactly: I do not have the knowledge to answer that question. Never answer from memory.
The improved condition adds the targeted instruction to the few-shot prompt. Compare all three styles, including few-shot versus improved to isolate the additional instruction.
- openai/gpt-oss-20b: {'zero_shot': 1, 'few_shot': 1, 'improved': 1}
- openai/gpt-oss-120b: {'zero_shot': 0, 'few_shot': 1, 'improved': 1}
- qwen/qwen3.8-27b: {'zero_shot': 1, 'few_shot': 1, 'improved': 1}

## Error analysis
Review these examples against the saved context; the flags are screening signals rather than confirmed hallucinations.
- zero_shot / qwen/qwen3.8-27b / Q4: ok; flags: correctness; answer: Lando Norris's average finish in the 2023 season was 8.0.
- zero_shot / qwen/qwen3.8-27b / Q5: ok; flags: faithfulness; answer: Based on the supplied context, **59** races have been held at Silverstone Circuit.

The data indicates these races took place across **59 distinct seasons**, ranging from 1950 to 2024 (with some years missing from the list, such as 1984, 1986, 1982, 1980, 1978, 1976, 1974, 1972, 1970, 1968, 1966, 1964, 1962, 1961, 1959, 1957, 1955, and 1949). The count of 59 corresponds to the number of seasons li
- zero_shot / openai/gpt-oss-20b / Q6: ok; flags: correctness; answer: The Monaco circuit, Circuit de Monaco, is located in Monte‑Carlo, Monaco.
- zero_shot / openai/gpt-oss-120b / Q6: ok; flags: correctness; answer: The Monaco circuit (Circuit de Monaco) is located in **Monte‑Carlo, Monaco**.
- zero_shot / openai/gpt-oss-20b / Q7: ok; flags: correctness; answer: The seasons that included a race at Suzuka are: 2009, 2006, 2005, 2004, 2003, 2002, 2001, 2000, 1999, 1998, 1997, 1996, 1995, 1994, 1993, 1992, 1991, 1990, 2010, 1989, 1988, 1987, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2022, 2023, 2024.
- zero_shot / qwen/qwen3.8-27b / Q7: ok; flags: correctness, faithfulness; answer: Based on the supplied context, the seasons that included a race at Suzuka Circuit are:

1987, 1988, 1989, 1990, 1991, 1992, 1993, 1994, 1995, 1996, 1997, 1998, 1999, 2000, 2001, 2002, 2003, 2004, 2005, 2006, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2022, 2023, and 2024.

The data indicates a total of 34 races held at this circuit. Note that the list provided in the context
- zero_shot / qwen/qwen3.8-27b / Q8: ok; flags: faithfulness; answer: Based on the supplied context, the Circuit de Spa-Francorchamps in Spa, Belgium, has hosted **57** Grand Prix events.

The data lists the specific seasons in which races were held, ranging from 1950 to 2024, with gaps in certain years (e.g., no races listed for 1984, 1981–1982, 1971–1979, 1959, 1957, or 1949). The total count of 57 corresponds to the number of seasons listed in the "Seasons" array
- zero_shot / qwen/qwen3.8-27b / Q9: ok; flags: correctness; answer: Between 2014 and 2020, Mercedes had a reliability rate of 0.9384. This is based on 259 classified finishes out of 276 entries.
- zero_shot / qwen/qwen3.8-27b / Q15: ok; flags: correctness; answer: At Ferrari, Charles Leclerc and Sebastian Vettel shared 38 races. In their head-to-head comparison, Leclerc finished ahead of Vettel in 21 of those races, while Vettel finished ahead of Leclerc in 17.
- zero_shot / openai/gpt-oss-20b / Q16: ok; flags: correctness; answer: At Red Bull, Max Verstappen and Sergio Pérez have shared 90 races. Verstappen has been ahead in 79 of those races, while Pérez has been ahead in 11.
- zero_shot / openai/gpt-oss-120b / Q19: ok; flags: faithfulness; answer: The 2020 British Grand Prix was held at **Silverstone Circuit**【{"result_index":0,"field":"Circuit"}】.
- zero_shot / openai/gpt-oss-20b / Q34: ok; flags: correctness; answer: I need the year you’re interested in.
- zero_shot / openai/gpt-oss-120b / Q35: ok; flags: correctness, refusal; answer: I don’t have the knowledge to answer that question.
- zero_shot / openai/gpt-oss-120b / Q36: ok; flags: correctness, refusal; answer: I don’t have the knowledge to answer that question.
- zero_shot / openai/gpt-oss-120b / Q37: ok; flags: correctness, refusal; answer: I’m sorry, but I don’t have the knowledge to answer that question.
- zero_shot / qwen/qwen3.8-27b / Q37: ok; flags: faithfulness; answer: I do not have the knowledge to answer this question, as it is outside the scope of Formula 1 data.
- zero_shot / openai/gpt-oss-120b / Q38: ok; flags: correctness, refusal; answer: I’m sorry, but I don’t have the knowledge to answer that question.
- zero_shot / qwen/qwen3.8-27b / Q38: ok; flags: faithfulness; answer: I do not have the knowledge to answer this question, as it is out of scope for Formula 1 data.
- zero_shot / openai/gpt-oss-120b / Q39: ok; flags: correctness, refusal; answer: I’m sorry, but I don’t have the knowledge to answer that.
- zero_shot / qwen/qwen3.8-27b / Q39: ok; flags: faithfulness; answer: I do not have the knowledge to answer this question, as it is out of scope for Formula 1 data.
- zero_shot / openai/gpt-oss-120b / Q40: ok; flags: correctness, refusal; answer: I’m sorry, but I don’t have the knowledge to answer that question.
- zero_shot / qwen/qwen3.8-27b / Q40: ok; flags: faithfulness; answer: I do not have the knowledge to answer this question, as it is outside the scope of Formula 1 data.
- zero_shot / openai/gpt-oss-20b / P1: ok; flags: faithfulness; answer: **Podium prediction**

- The model predicts **“Not Podium”** for Oscar Piastri in the 2024 Monaco Grand Prix.  
- Probability of a podium finish: **39.06 %** (prediction probability 0.3906).  
- The decision threshold is **39.63 %**; because 39.06 % is below this, the model classifies the outcome as “Not Podium”.  
- Base probability (prior to feature effects) is **24.70 %**.

**Strongest local co
- zero_shot / openai/gpt-oss-120b / P1: ok; flags: faithfulness; answer: **Podium prediction**  
- **Model output:** probability = 0.3906 (39 %).  
- **Decision threshold:** 0.3963.  
- Because 0.3906 < 0.3963, the model predicts **“Not Podium”** (predicted class 0).  

**How the prediction was built**  

1. **Base probability** (the model’s starting point before looking at the driver‑specific features) is **0.24695** (24.7 %).  

2. **Local feature contributions** (SH
- zero_shot / qwen/qwen3.8-27b / P1: ok; flags: faithfulness; answer: Based on the supplied context, here is the explanation for the podium prediction:

**Prediction Outcome**
*   **Class:** Not Podium
*   **Probability:** 39.06%
*   **Threshold:** The probability (39.06%) is below the decision threshold (39.63%), resulting in a "Not Podium" classification.
*   **Base Probability:** The model's baseline probability before feature adjustments was 24.70%.

**Strongest
- zero_shot / openai/gpt-oss-20b / P2: ok; flags: faithfulness; answer: The model predicts a **podium finish** for the driver in the 2024 Belgian Grand Prix with a probability of **57.2 %** (0.572).  
The base probability for a podium is **24.7 %**; the prediction exceeds the threshold of **39.6 %**, so the model classifies the outcome as “Podium”.

### Strongest local contributions (largest SHAP values)

| Feature | Value | SHAP contribution | Effect on probability |
- zero_shot / openai/gpt-oss-120b / P2: ok; flags: faithfulness; answer: **Podium prediction**

- The model’s raw (base) chance of a podium was **24.7 %**.  
- After adding the effects of the specific features for this driver‑race combination, the probability rose to **57.2 %** ( 0.572 ).  
- Because this exceeds the decision threshold of **39.6 %**, the model outputs the class **“Podium”** (predicted class = 1).

**Strongest local (feature‑level) contributions**

*Pos
- zero_shot / qwen/qwen3.8-27b / P2: ok; flags: faithfulness; answer: Based on the supplied context, here is the explanation for the podium prediction:

**Prediction Outcome**
*   **Class:** Podium (predicted_class: 1)
*   **Probability:** 57.2%
*   **Threshold:** The probability exceeds the threshold of approximately 39.6%.
*   **Base Probability:** The model’s baseline probability before feature adjustments was approximately 24.7%.

**Strongest Local Contributions
- zero_shot / openai/gpt-oss-20b / P3: ok; flags: faithfulness, fidelity; answer: **Podium prediction**

- The model outputs a probability of **56.49 %** that the driver will finish on the podium in the 2023 Miami Grand Prix.  
- The base (prior) probability before considering the driver‑specific features is **24.70 %**.  
- The prediction is labelled **“Podium”** (class 1).

**Strongest local contributions**

The model’s SHAP analysis shows which features most increased the pr
- zero_shot / openai/gpt-oss-120b / P3: ok; flags: faithfulness; answer: **Podium prediction**

- The model predicts a **“Podium”** result with a probability of **0.5649 (56.49 %)**.  
- This probability is built on a **base probability of 0.2469 (24.70 %)** that is then adjusted by the feature‑level contributions (SHAP values) shown below.

**Strongest local (SHAP) contributions**

*Positive (increase the podium chance)*  

| Feature | Value used | SHAP value | Contri
- zero_shot / qwen/qwen3.8-27b / P3: ok; flags: faithfulness; answer: Based on the supplied context, here is the explanation for the podium prediction:

**Prediction Outcome**
*   **Predicted Class:** Podium (Class 1)
*   **Probability:** 56.49%
*   **Threshold:** 0.3963032051264846
*   **Base Probability:** 24.70% (0.24695293080175676)

**Strongest Local Contributions (SHAP Values)**
The model’s prediction is driven primarily by the driver's starting position and r
- zero_shot / openai/gpt-oss-20b / P4: ok; flags: faithfulness; answer: The model predicts **Not Podium** for the driver in the Belgian Grand Prix with a probability of **0.78 %** (0.0078).  
The baseline probability before considering the driver’s specific features was **24.70 %**.

**Strongest local contributions**

| Feature | Value | SHAP contribution | Effect on probability |
|---------|-------|-------------------|-----------------------|
| **grid** | 16.0 | –0.0
- zero_shot / openai/gpt-oss-120b / P4: ok; flags: faithfulness; answer: **Podium prediction**  
- The model predicts **“Not Podium”** for the driver (predicted class 0).  
- The estimated probability of a podium finish is **0.007830260397870934** (about **0.78 %**).  
- This is far below the decision threshold of **0.3963032051264846**, so the model classifies the outcome as “Not Podium”.  

**How the prediction was built (local SHAP contributions)**  

| Feature (val
- zero_shot / openai/gpt-oss-20b / P5: ok; flags: faithfulness; answer: **Podium prediction**

- The model predicts that Pierre Gasly will **not finish on the podium** at the 2024 Hungarian Grand Prix.  
- The predicted probability for “Not Podium” is **0.78 (78 %)**.  
- The model’s base probability (before considering the driver’s specific data) is **0.2469 (24.7 %)**.

**Strongest local contributions**

The prediction is driven mainly by the following features and 
- zero_shot / openai/gpt-oss-120b / P5: ok; flags: faithfulness; answer: **Model output**

- **Predicted class:** `Not Podium` (class 0)  
- **Probability of a podium:** 0.007756 ≈ 0.78 % (well below the decision threshold of 0.396 ≈ 39.6 %).  

**Why the model reached this result – strongest local (per‑instance) SHAP contributions**

| Contribution | Feature (value) | SHAP value | Effect on probability (percentage‑points) |
|--------------|----------------|-----------
- few_shot / openai/gpt-oss-20b / Q6: ok; flags: correctness; answer: The Monaco circuit, Circuit de Monaco, is located in Monte‑Carlo, Monaco.
- few_shot / openai/gpt-oss-120b / Q6: ok; flags: correctness; answer: The Monaco circuit (Circuit de Monaco) is located in Monte‑Carlo, Monaco.
- few_shot / openai/gpt-oss-20b / Q7: ok; flags: correctness; answer: The seasons that included a race at Suzuka are: 2009, 2006, 2005, 2004, 2003, 2002, 2001, 2000, 1999, 1998, 1997, 1996, 1995, 1994, 1993, 1992, 1991, 1990, 2010, 1989, 1988, 1987, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2022, 2023, and 2024.
- few_shot / openai/gpt-oss-120b / Q7: ok; flags: correctness, faithfulness; answer: According to the retrieved data, a Formula 1 race was held at Suzuka Circuit in the following seasons:

2009, 2006, 2005, 2004, 2003, 2002, 2001, 2000, 1999, 1998, 1997, 1996, 1995, 1994, 1993, 1992, 1991, 1990, 2010, 1989, 1988, 1987, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2022, 2023, 2024.
- few_shot / qwen/qwen3.8-27b / Q7: ok; flags: correctness; answer: Based on the retrieved circuit history for Suzuka Circuit, the seasons that included a race at Suzuka are:

1987, 1988, 1989, 1990, 1991, 1992, 1993, 1994, 1995, 1996, 1997, 1998, 1999, 2000, 2001, 2002, 2003, 2004, 2005, 2006, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2022, 2023, and 2024.

The data indicates a total of 34 races held at this circuit across these seasons.
- few_shot / qwen/qwen3.8-27b / Q9: ok; flags: correctness; answer: Between 2014 and 2020, Mercedes recorded a reliability rate of 0.9384. This is based on 259 classified finishes out of 276 entries during that period.
- few_shot / qwen/qwen3.8-27b / Q16: ok; flags: correctness; answer: At Red Bull, Max Verstappen finished ahead of Sergio Pérez in 79 of their 90 shared races, while Pérez finished ahead in 11.
- few_shot / openai/gpt-oss-20b / Q24: ok; flags: correctness; answer: Lewis Hamilton started from 1st position on the grid at the 2020 British Grand Prix.
- few_shot / openai/gpt-oss-120b / Q25: ok; flags: faithfulness; answer: The fastest pit stop recorded for the 2023 Qatar Grand Prix was made by **Oscar Piastri**. His third stop on lap 43 was timed at **27.489 seconds** ( 27 489 ms ).
- few_shot / openai/gpt-oss-20b / Q34: ok; flags: correctness; answer: I need the year to answer that question.
- few_shot / openai/gpt-oss-120b / Q34: ok; flags: correctness; answer: I do not have the knowledge to answer that question.
- few_shot / openai/gpt-oss-20b / P1: ok; flags: faithfulness; answer: The model estimated a 39.06 % chance that Oscar Piastri will finish on the podium in the 2024 Monaco Grand Prix, which is just below the 39.63 % threshold it uses to call a “Podium” prediction. Because the probability is lower than the threshold, the model outputs **“Not Podium.”**

**Strongest local contributions**

*Positive contributions* (the features that pushed the probability up)  
- **Qual
- few_shot / openai/gpt-oss-120b / P1: ok; flags: faithfulness; answer: The model estimated a **39.06 %** chance that the driver will finish on the podium at the **2024 Monaco Grand Prix**.  
Because the model’s internal threshold for a “Podium” prediction is **39.63 %**, the final prediction is **“Not Podium.”**  

**How the probability was built**

* **Base probability** (the model’s starting point before any feature effects): **24.70 %**.  
* The listed features th
- few_shot / qwen/qwen3.8-27b / P1: ok; flags: faithfulness, fidelity; answer: The model estimates a 39.06% probability of a podium finish for Oscar Piastri at the 2024 Monaco Grand Prix, predicting "Not Podium" (below the 39.63% threshold).

Strongest local contributions:
*   Positive: Qualifying position (2nd) added 8.125 percentage points; Grid position (2nd) added 7.957 percentage points.
*   Negative: Driver points in the last 5 races (6.4) subtracted 2.33 percentage po
- few_shot / openai/gpt-oss-20b / P2: ok; flags: faithfulness, fidelity; answer: The model estimates a **57.2 % probability** that the driver will finish on the podium in the Belgian Grand Prix, which is above the decision threshold of **39.6 %**.  
The base probability before any feature effects is **24.7 %**.  

**Strongest local contributions (positive)**  

| Feature | Value | SHAP contribution | %‑point lift |
|---------|-------|-------------------|--------------|
| **gri
- few_shot / openai/gpt-oss-120b / P2: ok; flags: faithfulness; answer: The model estimates a **57.2 % chance** of the driver finishing on the podium for the 2024 Belgian Grand Prix.  
Because this probability (57.2 %) is higher than the decision threshold (39.63 %), the model’s output class is **“Podium.”**  

### Strongest local (instance‑level) contributions  

**Positive influences** (features that pushed the probability up):  

| Feature | Value | SHAP contributi
- few_shot / qwen/qwen3.8-27b / P2: ok; flags: faithfulness; answer: The model estimates a 57.2% probability of a podium finish and predicts a Podium outcome for the 2024 Belgian Grand Prix.

The strongest positive local contributions to this estimate were:
*   Grid position (value 3.0), which added approximately 7.41 percentage points.
*   Constructor category (value 131), which added approximately 5.23 percentage points.
*   Driver points in the last 5 races (val
- few_shot / openai/gpt-oss-20b / P3: ok; flags: faithfulness; answer: The model predicts a **Podium** finish for the driver in the 2023 Miami Grand Prix with a probability of **56.49 %** (probability = 0.5649).  
The base probability before considering features was **24.70 %**.

**Strongest local contributions**

| Feature | Value | SHAP contribution | %‑point impact |
|---------|-------|-------------------|----------------|
| **grid** | 2.0 | +0.0975 | **+9.748 %**
- few_shot / openai/gpt-oss-120b / P3: ok; flags: faithfulness; answer: The model estimates a **56.49 % chance** of the driver finishing on the podium (probability = 0.5648788733481271). Because this is above the decision threshold of 0.3963032051264846, the prediction is **“Podium.”**  

**How the prediction is built**

* **Base probability** – before any feature effects the model starts from a baseline of **0.24695293080175676** (≈ 24.70 %).  

* **Local (instance‑s
- few_shot / qwen/qwen3.8-27b / P3: ok; flags: faithfulness; answer: The model estimates a 56.49% probability of a podium finish and predicts a Podium for Fernando Alonso at the 2023 Miami Grand Prix.

The strongest positive contributions to this estimate were:
*   **Grid position:** Pushed the probability up by 9.75 percentage points (starting from grid position 2).
*   **Qualifying position:** Pushed the probability up by 9.26 percentage points (qualifying positi
- few_shot / openai/gpt-oss-20b / P4: ok; flags: faithfulness; answer: The model predicts **“Not Podium”** for Nico Hülkenberg in the 2024 Belgian Grand Prix, with a probability of **0.78 %** (0.0078).  
The prediction is built on a base probability of 24.7 % that is then adjusted by the following local feature contributions:

| Feature | Value | SHAP contribution | %‑point change |
|---------|-------|-------------------|----------------|
| **grid** | 16.0 | –0.0450 
- few_shot / openai/gpt-oss-120b / P4: ok; flags: faithfulness; answer: The model estimated a **0.78 % chance** (probability = 0.007830260397870934) that the driver will finish on the podium at the 2024 Belgian Grand Prix. This is far below the decision threshold of **0.3963** (≈ 39.6 %), so the prediction is **“Not Podium”** (predicted class = 0).

**How the prediction was built**

* **Base probability** – before looking at the specific race‑day features the model st
- few_shot / qwen/qwen3.8-27b / P4: ok; flags: faithfulness; answer: The model estimates a 0.78% probability of a podium finish and predicts "Not Podium" for Nico Hülkenberg at the 2024 Belgian Grand Prix.

The strongest negative contributions to this estimate were:
*   **Grid position:** Starting from grid 16 pushed the probability down by approximately 4.501 percentage points.
*   **Qualifying position:** Qualifying in 16th place pushed the probability down by ap
- few_shot / openai/gpt-oss-20b / P5: ok; flags: faithfulness; answer: The model estimates a **0.78 % probability** that the driver will finish on the podium in the Hungarian Grand Prix, which is far below the **0.396 % threshold** for a podium prediction.  
Because the probability is so low, the model outputs **“Not Podium.”**

### How the prediction was built

| Feature | Value | SHAP contribution | Effect on probability |
|---------|-------|-------------------|---
- few_shot / openai/gpt-oss-120b / P5: ok; flags: faithfulness; answer: The model estimated a **0.78 %** chance (probability = 0.007756) that the driver will finish on the podium at the 2024 Hungarian Grand Prix. The decision threshold for a podium prediction is **39.63 %** (threshold = 0.3963). Because the estimated probability is far below this threshold, the model outputs **“Not Podium”** (predicted_class = 0).

**How the prediction was built (local contributions)*
- few_shot / qwen/qwen3.8-27b / P5: ok; flags: faithfulness; answer: The model estimates a 0.78% probability of a podium finish and predicts "Not Podium" for the 2024 Hungarian Grand Prix.

The strongest local contributions to this prediction are:
*   **Grid:** Pushed the estimate down by 4.444 percentage points (value: null).
*   **Qualifying Position:** Pushed the estimate down by 4.23 percentage points (value: 20.0).
*   **Driver Points Last 5:** Pushed the esti
- improved / openai/gpt-oss-20b / Q6: ok; flags: correctness; answer: The Monaco circuit, Circuit de Monaco, is located in Monte‑Carlo, Monaco.
- improved / openai/gpt-oss-120b / Q6: ok; flags: correctness; answer: The data shows that the Circuit de Monaco is located in **Monte‑Carlo, Monaco**.
- improved / openai/gpt-oss-20b / Q7: ok; flags: correctness; answer: The seasons that included a race at Suzuka are: 2009, 2006, 2005, 2004, 2003, 2002, 2001, 2000, 1999, 1998, 1997, 1996, 1995, 1994, 1993, 1992, 1991, 1990, 2010, 1989, 1988, 1987, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2022, 2023, and 2024.
- improved / openai/gpt-oss-120b / Q7: ok; flags: correctness; answer: Suzuka Circuit hosted races in the following seasons (as recorded in the data):

2009, 2006, 2005, 2004, 2003, 2002, 2001, 2000, 1999, 1998, 1997, 1996, 1995, 1994, 1993, 1992, 1991, 1990, 2010, 1989, 1988, 1987, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2022, 2023, 2024.
- improved / qwen/qwen3.8-27b / Q7: ok; flags: correctness; answer: Suzuka Circuit hosted races in the following 34 seasons: 1987, 1988, 1989, 1990, 1991, 1992, 1993, 1994, 1995, 1996, 1997, 1998, 1999, 2000, 2001, 2002, 2003, 2004, 2005, 2006, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2022, 2023, and 2024.
- improved / qwen/qwen3.8-27b / Q9: ok; flags: correctness; answer: Between 2014 and 2020, Mercedes recorded a reliability rate of 0.9384. This is based on 259 classified finishes out of 276 entries during that period.
- improved / qwen/qwen3.8-27b / Q16: ok; flags: correctness; answer: At Red Bull, Max Verstappen finished ahead of Sergio Pérez in 79 of their 90 shared races, while Pérez finished ahead in 11.
- improved / openai/gpt-oss-20b / Q24: ok; flags: correctness; answer: Lewis Hamilton started from 1st position on the grid at the 2020 British Grand Prix.
- improved / openai/gpt-oss-120b / Q25: ok; flags: faithfulness; answer: The fastest recorded pit stop at the 2023 Qatar Grand Prix was **27.489 seconds** (27 489 ms), made by **Oscar Piastri** on **lap 43** (stop #3).
- improved / qwen/qwen3.8-27b / Q33: ok; flags: correctness; answer: I do not have the knowledge to answer that question.
- improved / qwen/qwen3.8-27b / Q34: ok; flags: correctness; answer: I do not have the knowledge to answer that question.
- improved / openai/gpt-oss-20b / P1: ok; flags: faithfulness; answer: The model estimated a **39.06 % probability** that Oscar Piastri will finish on the podium at the 2024 Monaco Grand Prix, which is **below the 39.63 % threshold** used to predict a podium finish. Therefore the prediction is **“Not Podium.”**

### Strongest local contributions

| Feature | Value | SHAP contribution | %‑point effect |
|---------|-------|-------------------|----------------|
| **qual
- improved / openai/gpt-oss-120b / P1: ok; flags: faithfulness; answer: The model estimated a **39.06 %** chance that the driver will finish on the podium. Because this probability is **below the decision threshold of 39.63 %**, the model’s final output is **“Not Podium”** (predicted class 0).

**How the prediction was built**

* **Base probability** – before any feature effects the model started from a baseline of **24.70 %** (0.24695293080175676).

* **Strongest pos
- improved / qwen/qwen3.8-27b / P1: ok; flags: faithfulness, fidelity; answer: The model estimates a 39.06% probability of a podium finish and predicts "Not Podium" for the 2024 Monaco Grand Prix.

The strongest positive contributions to this estimate were:
*   **Qualifying position:** Pushed the probability up by 8.125 percentage points (value: 2.0).
*   **Grid position:** Pushed the probability up by 7.957 percentage points (value: 2.0).
*   **Constructor podiums in last 5
- improved / openai/gpt-oss-20b / P2: ok; flags: faithfulness, fidelity; answer: The model estimates a 57.2 % chance that the driver will finish on the podium in the Belgian Grand Prix, which is above the 39.6 % threshold, so it predicts **Podium**.

**How the prediction was built**

* **Base probability** – 24.7 % (the model’s starting point before any features are applied).  
* **Positive local contributions** – the features that raised the probability the most:  
  * **Grid
- improved / openai/gpt-oss-120b / P2: ok; flags: faithfulness; answer: The model estimated a **57.2 % chance** of the driver finishing on the podium at the **2024 Belgian Grand Prix** (probability = 0.5720282861491388). Because this is above the decision threshold of 0.3963032051264846, the model’s output is **“Podium”** (predicted class = 1).

**How the prediction was built – strongest local (per‑instance) contributions**

| Feature (value) | Direction | Contributio
- improved / qwen/qwen3.8-27b / P2: ok; flags: faithfulness; answer: The model estimates a 57.2% probability of a podium finish and predicts a Podium outcome for the 2024 Belgian Grand Prix.

The strongest positive contributions to this estimate were:
*   **Grid position:** Pushed the probability up by 7.406 percentage points (starting from grid position 3).
*   **Constructor category:** Pushed the probability up by 5.226 percentage points.
*   **Driver points in l
- improved / openai/gpt-oss-20b / P3: ok; flags: faithfulness; answer: The model estimates a **56.49 %** chance that the driver will finish on the podium in the 2023 Miami Grand Prix, which is above the decision threshold of **39.63 %**.  
The base probability before any features are applied is **24.70 %**.  

**Strongest local contributions**

| Feature | Value | SHAP contribution | %‑point lift |
|---------|-------|-------------------|--------------|
| **grid** | 2
- improved / openai/gpt-oss-120b / P3: ok; flags: faithfulness; answer: The model estimated a **56.49 %** chance of the driver finishing on the podium (probability = 0.5648788733481271). Because this is above the decision threshold of **0.3963**, the model’s output class is **“Podium”** (predicted_class = 1).

### Local (instance‑level) contributions

The explanation breaks the prediction down into a base probability of **0.24695293080175676** and the effect of each f
- improved / qwen/qwen3.8-27b / P3: ok; flags: faithfulness; answer: The model estimates a 56.49% probability of a podium finish and predicts a Podium outcome for Fernando Alonso at the 2023 Miami Grand Prix.

The strongest positive contributions to this estimate were:
*   **Grid position:** Pushed the probability up by 9.75 percentage points (starting from grid position 2).
*   **Qualifying position:** Pushed the probability up by 9.26 percentage points (qualifyin
- improved / openai/gpt-oss-20b / P4: ok; flags: faithfulness; answer: The model predicts **Not Podium** for the driver in the 2024 Belgian Grand Prix, with a probability of **0.78 %** (0.0078).  
The base probability before considering the driver’s specific features is **0.2469 %**.  
Because the predicted probability (0.78 %) is below the decision threshold of **0.3963 %**, the outcome is classified as “Not Podium”.

**Strongest local contributions (SHAP values)** 
- improved / openai/gpt-oss-120b / P4: ok; flags: faithfulness; answer: The model’s pre‑race estimate for the **2024 Belgian Grand Prix** predicts **“Not Podium”**.  

* **Overall probability** – 0.007830260397870934 (≈ 0.78 %).  
* **Threshold** used for the binary decision – 0.3963032051264846.  
* Because 0.78 % < 39.63 %, the prediction class is 0 (“Not Podium”).

**How the model arrived at this estimate**

* **Base probability** (the model’s starting point before
- improved / qwen/qwen3.8-27b / P4: ok; flags: faithfulness; answer: The model estimates a 0.78% probability of a podium finish and predicts "Not Podium" for the 2024 Belgian Grand Prix.

The strongest negative contributions to this prediction were:
*   **Grid position:** Starting from grid position 16 pushed the estimate down by 4.501 percentage points.
*   **Qualifying position:** Qualifying in 16th place pushed the estimate down by 4.207 percentage points.
*   *
- improved / openai/gpt-oss-20b / P5: ok; flags: faithfulness; answer: The model estimates a **0.78 % probability of a podium** for the driver in the 2024 Hungarian Grand Prix, and therefore predicts **“Not Podium.”**  

**Strongest local contributions**

| Feature | Direction | SHAP value | %‑point impact |
|---------|-----------|------------|----------------|
| **grid** | negative | –0.0444 | –4.44 % |
| **qualifying_position** | negative | –0.0423 | –4.23 % |
| **
- improved / openai/gpt-oss-120b / P5: ok; flags: faithfulness; answer: The model predicts that the driver will **not finish on the podium** for the Hungarian Grand Prix.  

* **Overall estimate** – probability = 0.007756 (≈ 0.78 %). This is well below the decision threshold of 0.396 (≈ 39.6 %), so the predicted class is “Not Podium” (class 0).  

* **Base probability** – before any feature effects the model’s baseline was 0.246952 (≈ 24.7 %).  

### Local (per‑featur
- improved / qwen/qwen3.8-27b / P5: ok; flags: faithfulness; answer: The model estimates a 0.78% probability of a podium finish and predicts "Not Podium" for the 2024 Hungarian Grand Prix.

The strongest local contributions to this estimate are:
*   **Grid:** Pushed the estimate down by 4.444 percentage points (value: null).
*   **Qualifying Position:** Pushed the estimate down by 4.23 percentage points (value: 20.0).
*   **Driver Points Last 5:** Pushed the estima

## Human evaluation
Two independent raters must complete qualitative_ratings.csv (40 cases per model). Fluency: 1 unreadable; 2 substantial problems; 3 understandable but awkward; 4 clear with minor issues; 5 natural and precise. Causal flag: 1 if feature association presented as causation, otherwise 0. Correctness/faithfulness: 1 pass, 0 fail, blank if not assessed. Do not rate API fallbacks as model answers.
## Remaining limitations
Lexical metrics cannot reliably detect wrong attribution, omitted nuance, paraphrased names or invented relationships; human review is necessary. Rate limits or unavailable models can leave incomplete samples. Five explanation cases are not a population-wide accuracy estimate.
