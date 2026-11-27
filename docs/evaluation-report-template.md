# Evaluation report template (all teams)

Shared template, owned by Team C. Each team copies this file to `docs/<team>/evaluation-report.md` and fills in every section. Delete these instructions and the `<...>` placeholders when you're done.

The brief asks for: "dataset sizes, split, baseline vs final metrics, error analysis with at least 5 real failure examples". Sections 2, 3, 5 and 6 cover that. Sections 4 and 7 are extras agreed by Team C.

Report honestly. The brief: "A modest model with an honest evaluation beats an impressive number nobody can reproduce." If a target is missed, say so.

---

# Evaluation report: <service name>

| | |
|---|---|
| Team | <A / B / C> |
| Authors | <names> |
| Date | <YYYY-MM-DD> |
| Commit evaluated | <short git hash> |

## 1. Summary
<Two or three sentences: what was measured, how many targets were met, and the biggest problem.>

## 2. Dataset
All data is synthetic or public (study ID `RZ-SIM-001` where relevant).

| Dataset | What it contains | Size | Source |
|---|---|---|---|
| <e.g. test set> | <e.g. labelled questions> | <count> | <generator script or public source> |

## 3. Split
<How the data was divided, and which part each number in section 5 was measured on. Example: "Thresholds tuned on 20 dev questions; all metrics below are on the 60-question test set, never used for tuning." If there is no split, say why.>

| Part | Size | Used for |
|---|---|---|
| <dev / tuning> | <count> | <e.g. picking thresholds> |
| <test> | <count> | <final metrics> |

## 4. Method
- **Baseline:** <one or two lines: the simplest working version, e.g. keyword search only, rules only.>
- **Final:** <one or two lines: what changed from the baseline and why.>
- **External LLM used?** <No / Yes: which, and on synthetic data only, per the brief.>

## 5. Results
One row per metric in your team's brief, using the brief's wording and target.

| Metric | Target | Baseline | Final | Met? |
|---|---|---|---|---|
| <metric from brief> | <e.g. ≥ 0.85> | <value> | <value> | <Yes / No> |

<One or two sentences on what improved, what got worse, and why.>

## 6. Error analysis
At least 5 **real** failures from the final version (not invented examples).

| # | Input | Expected | Got | Why it failed | Fix idea |
|---|---|---|---|---|---|
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |
| 4 | | | | | |
| 5 | | | | | |

<Any pattern across the failures, in one or two sentences.>

## 7. Known limitations
- <What the system cannot do, or where the numbers may not hold, e.g. small test set, synthetic data only.>
