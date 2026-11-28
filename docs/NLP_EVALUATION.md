# TaxVoice AI — NLP Intent Classifier Evaluation

Last evaluated: 2026-11-28 (`python backend/tests/eval_nlp.py`)

## Model & Dataset Summary

- **Classifier**: Supervised TF-IDF with word + light morphological stem + bigram tokenization, blended max-example (`0.7`) and class-centroid (`0.3`) cosine similarity, `0.28` similarity / `0.025` margin abstention thresholds, and regex topic guards (`backend/app/intent_model.py`).
- **Training Dataset Size**: **340** labelled synthetic utterances across **15** intent classes.
- **Evaluation Dataset Size**: **105** utterances (`backend/tests/nlp_eval_data.py`), **0** overlap with training.
- **Independent Holdout Dataset Size**: **75** unseen utterances (`backend/tests/nlp_holdout_data.py`), **0** overlap with training or evaluation sets.

## Aggregate Metrics (Observed)

| Dataset | Size | Overlap | Accuracy | Macro Precision | Macro Recall | Macro F1 | Unsupported Rejection |
|---|---:|---:|---:|---:|---:|---:|---:|
| Evaluation Set | 105 | 0 | **96.19%** | **97.17%** | **96.19%** | **96.33%** | **100.0%** (7/7) |
| Independent Holdout Set | 75 | 0 | **94.67%** | **97.04%** | **94.67%** | **95.13%** | **100.0%** (5/5) |
