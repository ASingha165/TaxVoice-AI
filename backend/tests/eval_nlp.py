"""Standalone NLP evaluation script for TaxVoice AI intent classifier."""

from collections import defaultdict
import json
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.intent_model import TRAINING, classify_intent  # noqa: E402
from tests.nlp_eval_data import EVAL_DATA  # noqa: E402


def evaluate() -> dict:
    train_norm = {u.strip().lower() for utts in TRAINING.values() for u in utts}
    eval_norm = {u.strip().lower() for utts in EVAL_DATA.values() for u in utts}
    overlap = train_norm & eval_norm

    labels = sorted(TRAINING.keys())
    confusion: dict[str, dict[str, int]] = {a: {b: 0 for b in labels} for a in labels}
    total = 0
    correct = 0

    for gold, utts in EVAL_DATA.items():
        for u in utts:
            pred = classify_intent(u)
            confusion[gold][pred] = confusion[gold].get(pred, 0) + 1
            total += 1
            if pred == gold:
                correct += 1

    per_class = {}
    for lbl in labels:
        tp = confusion[lbl][lbl]
        fp = sum(confusion[other][lbl] for other in labels if other != lbl)
        fn = sum(confusion[lbl][other] for other in labels if other != lbl)
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        per_class[lbl] = {
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
        }

    macro_p = sum(v["precision"] for v in per_class.values()) / len(labels)
    macro_r = sum(v["recall"] for v in per_class.values()) / len(labels)
    macro_f1 = sum(v["f1"] for v in per_class.values()) / len(labels)

    unsup_total = len(EVAL_DATA["unsupported_question"])
    unsup_rejected = confusion["unsupported_question"]["unsupported_question"]

    return {
        "train_size": sum(len(v) for v in TRAINING.values()),
        "eval_size": total,
        "train_eval_overlap": len(overlap),
        "accuracy": round(correct / total, 4),
        "macro_precision": round(macro_p, 4),
        "macro_recall": round(macro_r, 4),
        "macro_f1": round(macro_f1, 4),
        "unsupported_rejection_rate": round(unsup_rejected / unsup_total, 4),
        "per_class": per_class,
        "confusion_matrix": confusion,
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
