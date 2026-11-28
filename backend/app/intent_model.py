"""Small supervised intent classifier, fitted from curated synthetic utterances.
No external API, model download, or taxpayer information is required.
"""
import math
import re
from collections import Counter

TRAINING = {
    "tax_year_changes": [
        "what are the current tax changes", "what changed recently in taxes",
        "latest income tax rules", "recent changes to Indian taxation",
        "what has changed in the budget", "new tax law updates",
        "current changes in income tax", "recent tax reforms",
        "what are the new tax rules this year", "latest tax developments",
    ],
    "regime_comparison": [
        "compare tax regimes", "which regime is better for me",
        "should I choose old or new regime", "which option saves more tax",
        "compare my old and new tax", "which regime has lower liability",
    ],
    "hra_calculation": [
        "calculate my HRA", "how much rent exemption can I claim",
        "my house rent allowance exemption", "what is my HRA benefit",
        "how much HRA am I eligible for", "calculate house rent exemption",
    ],
    "deductions_summary": [
        "show my deductions", "how much 80c can I claim",
        "missing 80c deductions", "what are my 80d deductions",
        "show NPS deduction", "how much can I deduct under 80ccd",
    ],
    "tds_and_refund": [
        "what is my refund", "how much tax do I owe",
        "calculate my balance tax payable", "show my TDS",
        "will I get a tax refund", "remaining tax after TDS",
    ],
    "unsupported_question": [
        "what is the weather", "tell me a joke", "how do I cook rice",
        "what is the current time", "what is the current price",
        "who is the president", "what happened recently",
        "what is the meaning of life", "how do I invest in stocks",
        "what is the news today",
    ],
}

def _features(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return set(words + [a + "_" + b for a, b in zip(words, words[1:])])

# Fit TF-IDF vectors from labeled examples once on module import.
_documents = [(label, _features(sample)) for label, samples in TRAINING.items() for sample in samples]
_df = Counter(feature for _, features in _documents for feature in features)
_idf = {feature: 1 + math.log((1 + len(_documents)) / (1 + freq)) for feature, freq in _df.items()}

def _vector(features):
    values = {f: _idf[f] for f in features if f in _idf}
    norm = math.sqrt(sum(v * v for v in values.values()))
    return {f: v / norm for f, v in values.items()} if norm else {}

_model = [(label, _vector(features)) for label, features in _documents]

def classify_intent(text):
    """Return best label or abstain. Scores are similarities, not probabilities."""
    q = _vector(_features(text))
    scores = {}
    for label, vector in _model:
        similarity = sum(weight * vector.get(f, 0) for f, weight in q.items())
        scores[label] = max(scores.get(label, 0), similarity)
    ranked = sorted(scores.items(), key=lambda pair: pair[1], reverse=True)
    if not ranked or ranked[0][1] < .40 or ranked[0][1] - ranked[1][1] < .08:
        return "unsupported_question"
    label = ranked[0][0]
    # Topic guards prevent generic words such as "current" or "my" from
    # selecting a personal financial calculation.
    guards = {
        "tax_year_changes": r"\b(?:tax(?:es|ation)?|budget|fy|ay)\b",
        "regime_comparison": r"\b(?:regimes?|old|new)\b",
        "hra_calculation": r"\b(?:hra|rent)\b",
        "deductions_summary": r"\b(?:deduct\w*|80c|80d|80ccd|nps)\b",
        "tds_and_refund": r"\b(?:tds|refund|owe|payable|balance)\b",
    }
    if label in guards and not re.search(guards[label], text, re.I):
        return "unsupported_question"
    return label
