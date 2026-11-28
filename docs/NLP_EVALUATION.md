# TaxVoice AI — NLP Intent Classifier Evaluation

Last evaluated: 2026-11-28 (`python backend/tests/eval_nlp.py`)

## Model & Dataset Summary

- **Classifier**: Supervised TF-IDF with word + bigram tokenization, cosine similarity scoring, `0.36` similarity / `0.04` margin abstention thresholds, and regex topic guards (`backend/app/intent_model.py`).
- **Training Dataset Size**: **328** labelled synthetic utterances across **15** intent classes.
- **Independent Evaluation Dataset Size**: **105** utterances across **15** intent classes (`backend/tests/nlp_eval_data.py`).
- **Train / Eval Overlap**: **0** (programmatically verified).

## Aggregate Metrics (Observed)

| Metric | Value |
|---|---|
| Accuracy | **84.76%** (`0.8476`) |
| Macro Precision | **93.23%** (`0.9323`) |
| Macro Recall | **84.76%** (`0.8476`) |
| Macro F1-Score | **85.72%** (`0.8572`) |
| Unsupported-Question Rejection Rate | **100.0%** (`1.0`, 7/7 rejected) |

## Per-Class Results

| Intent Class | Precision | Recall | F1-Score |
|---|---:|---:|---:|
| `clarification` | 1.0000 | 1.0000 | 1.0000 |
| `deductions_summary` | 0.7778 | 1.0000 | 0.8750 |
| `form16_help` | 1.0000 | 1.0000 | 1.0000 |
| `home_loan_deduction` | 1.0000 | 0.8571 | 0.9231 |
| `hra_calculation` | 1.0000 | 1.0000 | 1.0000 |
| `nps_deduction` | 1.0000 | 0.5714 | 0.7273 |
| `rebate_explanation` | 1.0000 | 1.0000 | 1.0000 |
| `regime_comparison` | 0.8571 | 0.8571 | 0.8571 |
| `salary_and_income` | 1.0000 | 1.0000 | 1.0000 |
| `tax_saving_simulation` | 1.0000 | 0.4286 | 0.6000 |
| `tax_slabs` | 1.0000 | 0.7143 | 0.8333 |
| `tax_year_changes` | 1.0000 | 0.4286 | 0.6000 |
| `tds_and_refund` | 1.0000 | 0.8571 | 0.9231 |
| `unsupported_question` | 0.3500 | 1.0000 | 0.5185 |
| `year_explanation` | 1.0000 | 1.0000 | 1.0000 |

## Observations

- High macro precision (`93.23%`) and `100%` unsupported-question rejection indicate conservative abstention rather than false-positive financial answers.
- Conversational routing in `backend/app/voice_assistant.py` pairs `classify_intent` with deterministic keyword/entity guards so phrasing variants (e.g., `"What happens if I invest another ₹50,000?"` and `"Explain FY 2025-26."`) still route accurately.
