"""Supervised TF-IDF intent classifier with centroid blending and topic guards.

No external API, model download, or taxpayer information is required.
"""

from collections import Counter, defaultdict
import math
import re

TRAINING: dict[str, list[str]] = {
    "tax_year_changes": [
        "what are the current tax changes",
        "what changed recently in taxes",
        "latest income tax rules",
        "recent changes to Indian taxation",
        "what has changed in the budget",
        "new tax law updates",
        "current changes in income tax",
        "recent tax reforms in India",
        "what are the new tax rules this year",
        "latest tax developments",
        "any new income tax budget announcements",
        "what changed in budget 2025 for income tax",
        "tell me about recent income tax updates",
        "what is new in Indian income tax",
        "are there any changes in tax rules for 2025 26",
        "explain the new income tax act 2025 changes",
        "did the tax rules change this financial year",
        "what is tax year in the new income tax act",
        "budget changes for salaried taxpayers",
        "any updates to income tax laws",
        "recent changes in tax tax rules",
        "tell me the latest tax changes in india",
        "have tax rules been revised recently",
        "budget tax updates for individuals",
        "recent Indian tax law reforms",
        "changes in the new tax act 2025",
    ],
    "year_explanation": [
        "what is the difference between FY and AY",
        "explain financial year vs assessment year",
        "meaning of FY and AY in income tax",
        "what does assessment year mean",
        "what is financial year in indian tax",
        "difference between financial year and assessment year",
        "why is AY one year after FY",
        "what is the difference between FY 2025-26 and AY 2026-27",
        "explain tax year vs financial year",
        "what are FY and AY",
        "how do FY and AY differ",
        "clarify financial year and assessment year",
        "what is meant by assessment year 2026 27",
        "meaning of FY 2024 25 and AY 2025 26",
        "explain the term assessment year",
        "is tax year same as financial year",
        "difference between fy ay and tax year",
        "why do we have both FY and AY",
        "define financial year for income tax",
        "explain fy vs ay simply",
        "what is ay in itr filing",
        "meaning of financial year",
    ],
    "tax_slabs": [
        "explain FY 2025-26 tax slabs",
        "what are the income tax slabs for FY 2025-26",
        "show me FY 2024-25 tax slabs",
        "what are the new regime tax rates",
        "old regime income tax slab rates",
        "tell me the tax slabs for this year",
        "how do Indian income tax slabs work",
        "what is the 30 percent tax slab threshold",
        "slabs under new tax regime 2025 26",
        "tax rates for senior citizens in old regime",
        "what is the basic exemption limit in new regime",
        "how much income is tax free under new slabs",
        "explain FY 2025-26",
        "what are the slab rates for AY 2026-27",
        "list the income tax brackets for FY 2024-25",
        "tell me the tax rates for salaried people",
        "what is the 5 percent slab range",
        "slabs for FY 2024-25 old vs new",
        "show tax brackets for FY 2025-26",
        "explain new regime slab rates",
        "what is the nil tax slab limit",
        "tax slab rates for individuals",
        "how are salary slabs structured",
        "show income tax brackets and rates",
    ],
    "rebate_explanation": [
        "what is Section 87A",
        "explain Section 87A rebate",
        "how does 87A tax rebate work",
        "who is eligible for Section 87A rebate",
        "what is the 87A limit for FY 2025-26",
        "what is the Section 87A limit for FY 2024-25",
        "is 87A rebate available to non residents",
        "explain marginal relief under Section 87A",
        "how much rebate do I get under 87A",
        "can NRIs claim Section 87A rebate",
        "is 12 lakh tax free because of 87A",
        "maximum rebate amount in section 87a",
        "does section 87a apply to old regime",
        "tell me about 87A tax relief",
        "when does 87a rebate become zero",
        "what is marginal relief on 87a threshold",
        "is 87A available on capital gains",
        "explain 87a rebate in simple words",
        "section 87a rebate rules",
        "how does 87a work up to 12 lakh",
        "rebate under section 87a for resident",
        "tell me section 87a threshold",
    ],
    "regime_comparison": [
        "compare tax regimes",
        "which regime is better for me",
        "should I choose old or new regime",
        "which option saves more tax",
        "compare my old and new tax",
        "which regime has lower liability",
        "why is the old regime better for me",
        "why is the new regime better for me",
        "old vs new tax regime comparison",
        "which tax regime should I opt for",
        "help me pick between old and new regime",
        "how much do I save in new regime",
        "is old regime still worth it for me",
        "compare my tax under both regimes",
        "which regime gives more refund",
        "old regime or new regime which is best",
        "show side by side old and new regime",
        "tell me which regime reduces my tax",
        "should I switch to new tax regime",
        "regime comparison for my profile",
        "which tax regime saves me money",
        "compare old regime and new regime tax",
    ],
    "hra_calculation": [
        "calculate my HRA",
        "how much rent exemption can I claim",
        "my house rent allowance exemption",
        "what is my HRA benefit",
        "how much HRA am I eligible for",
        "calculate house rent exemption",
        "how is HRA exemption calculated",
        "can I claim HRA in new regime",
        "how much HRA deduction do I get for metro rent",
        "explain section 10 13a HRA rules",
        "what is the 50 percent metro limit for HRA",
        "calculate my Section 10(13A) exemption",
        "how does basic salary affect HRA",
        "my rent exemption under old regime",
        "is HRA exempt if I live in a non metro city",
        "how much tax can I save with HRA",
        "check my house rent allowance calculation",
        "what is the HRA formula",
        "HRA exemption based on my rent",
        "am I getting full HRA exemption",
        "house rent allowance tax benefit",
        "hra calculation for my salary",
    ],
    "deductions_summary": [
        "show my deductions",
        "how much 80c can I claim",
        "missing 80c deductions",
        "what are my 80d deductions",
        "what is the maximum limit for 80C",
        "explain section 80C and 80D",
        "how much health insurance deduction under 80D",
        "what investments qualify under 80C",
        "check my Chapter VI-A deductions",
        "are 80C and 80D allowed in new regime",
        "what is the senior citizen 80D limit",
        "total deductions in my old regime",
        "how much 80c have I used",
        "list my eligible tax deductions",
        "what is the cap on section 80C",
        "can I claim PPF and ELSS under 80C",
        "tell me my 80D medical insurance benefit",
        "summarize my tax deductions",
        "how much Chapter 6A deduction do I have",
        "are deductions available in new tax regime",
        "section 80c deduction details",
        "section 80d deduction limit",
    ],
    "nps_deduction": [
        "how much NPS contribution can I deduct",
        "show NPS deduction",
        "how much can I deduct under 80ccd",
        "explain section 80CCD(1B) NPS benefit",
        "is NPS deduction separate from 80C",
        "what is the 50000 NPS limit",
        "can I claim 80CCD 1B in new regime",
        "how does NPS save extra tax",
        "maximum NPS deduction under 80CCD(1B)",
        "explain national pension system tax deduction",
        "can I claim both 80C and NPS 80CCD 1B",
        "how much extra tax deduction for NPS",
        "NPS tier 1 tax benefit",
        "is 80CCD 1B allowed in old regime",
        "how much can I put in NPS for tax saving",
        "tell me about 80ccd 1b deduction",
        "nps contribution tax exemption",
        "extra 50k deduction for nps",
        "80ccd 1b limit for salaried",
        "does NPS reduce taxable income",
        "nps deduction rules in india",
        "how to claim nps 80ccd",
        "what is the NPS tax deduction ceiling",
        "is NPS deduction extra over 80C",
    ],
    "home_loan_deduction": [
        "can I claim HRA and home loan deductions together",
        "how much home loan interest can I deduct",
        "explain section 24b home loan deduction",
        "can I claim both HRA and housing loan interest",
        "what is the limit on section 24(b)",
        "home loan interest deduction in old regime",
        "is section 24b allowed in new regime",
        "can I claim home loan principal under 80C and interest under 24b",
        "how does housing loan reduce my tax",
        "claiming HRA and home loan at the same time",
        "what is the 2 lakh home loan interest limit",
        "tax benefit on home loan EMI",
        "can I get HRA exemption if I have a home loan",
        "housing loan deduction rules under section 24",
        "home loan interest tax deduction cap",
        "is home loan interest deductible",
        "section 24b housing loan rules",
        "both hra and home loan deduction allowed",
        "home loan tax saving under old regime",
        "can I claim rent and home loan together",
        "housing loan interest 24b",
        "home loan tax exemption",
    ],
    "tds_and_refund": [
        "what is my refund",
        "how much tax do I owe",
        "calculate my balance tax payable",
        "show my TDS",
        "will I get a tax refund",
        "remaining tax after TDS",
        "how much TDS has been deducted",
        "do I have any net tax payable",
        "am I eligible for an income tax refund",
        "how much balance tax do I need to pay",
        "compare my tax liability against TDS",
        "why is my tax refund showing zero",
        "check my TDS credit and refund",
        "how much tax is still due",
        "will I owe extra tax while filing ITR",
        "net tax payable after tds paid",
        "check if I get a refund",
        "how much money will I get back as refund",
        "is my TDS enough to cover my tax",
        "total tds paid vs tax liability",
        "how much tax do i have to pay",
        "refund or payable status",
    ],
    "salary_and_income": [
        "what is my taxable income",
        "show my gross salary and other income",
        "how is my taxable salary calculated",
        "what is my standard deduction on salary",
        "how much standard deduction do I get",
        "show my income breakdown",
        "what is included in gross total income",
        "how does other income affect my tax",
        "what is my basic salary and gross salary",
        "explain standard deduction for salaried employees",
        "is FD interest added to taxable income",
        "how much standard deduction in new vs old regime",
        "check my annual income summary",
        "what is my net taxable income",
        "show my salary details",
        "how is gross total income computed",
        "tell me my total income before deductions",
        "standard deduction amount for FY 2025-26",
        "how is salary taxed in india",
        "explain my taxable income calculation",
        "what is my gross income",
        "show salary and interest income",
    ],
    "tax_saving_simulation": [
        "what happens if my salary increases",
        "what happens if I invest another 50000",
        "what if I invest 50000 more in 80C",
        "how much tax will I save if I invest in NPS",
        "what happens if my salary goes up by 2 lakh",
        "simulate investing another 50000 in ELSS",
        "if I increase my 80D by 15000 how much tax do I save",
        "what happens if my rent increases",
        "if my salary becomes 25 lakh what will my tax be",
        "how much tax do I save if I max out 80C",
        "what if I put 50k in NPS",
        "simulate a 10 percent salary hike on my tax",
        "what happens to my tax if I get a bonus",
        "how much extra tax if I earn 3 lakh more",
        "impact of investing another 50000 on my tax",
        "if I add 50000 to deductions how much is saved",
        "what if I claim full 80C deduction",
        "estimate tax if salary increases to 22 lakh",
        "how does investing more in 80C change regime choice",
        "what happens if my income crosses 12 lakh",
        "simulate investing 50000 more",
        "what if my salary increases",
        "if salary goes up how much extra tax",
        "simulate adding 50000 to deductions",
        "simulate tax if income increases",
        "how much tax saved if I invest 50k more",
    ],
    "form16_help": [
        "how do I upload my Form 16",
        "what is Form 16 Part A and Part B",
        "where do I find TDS in Form 16",
        "can you extract salary from my Form 16 PDF",
        "my Form 16 is scanned what should I do",
        "how to verify Form 16 against AIS and 26AS",
        "what file size is allowed for Form 16 upload",
        "can I edit extracted Form 16 values",
        "why is Form 16 needed for tax calculation",
        "what documents do I need to upload",
        "how does Form 16 extraction work",
        "is my uploaded Form 16 PDF saved on server",
        "what if Form 16 PDF fails to parse",
        "difference between Form 16 and Form 26AS",
        "how to check gross salary in Form 16",
        "upload form 16 pdf instructions",
        "can I upload payslips or Form 16",
        "how to confirm extracted Form 16 fields",
        "where to check my Form 16 status",
        "what is TAN in Form 16",
        "help with form 16 upload",
        "explain form 16",
    ],
    "clarification": [
        "what changed recently in texas",
        "texas tax rules",
        "what are the taxes in texas",
        "tell me about texas changes",
        "did texas change income tax",
        "what happened in texas recently",
        "texas budget updates",
        "income tax in texas",
        "new rules in texas",
        "check texas tax",
        "texas slab rates",
        "texas vs old regime",
        "is texas tax free",
        "what is texas 87a",
        "texas financial year",
        "recent changes in texas",
        "what changed in texas",
        "texas filing",
        "explain texas rules",
        "texas",
    ],
    "unsupported_question": [
        "what is the weather today",
        "tell me a joke",
        "how do I cook biryani",
        "what is the current time",
        "what is the current gold price",
        "who is the prime minister",
        "what happened in cricket yesterday",
        "what is the meaning of life",
        "which stocks should I buy",
        "what is the news today",
        "play some music",
        "book a flight to Delhi",
        "calculate my US federal tax return",
        "how is cryptocurrency capital gains taxed",
        "how do I file GST returns for my shop",
        "calculate my corporate income tax",
        "predict bitcoin price tomorrow",
        "write a poem about rain",
        "how to reset my wifi router",
        "what is the capital of France",
        "tell me about UK income tax",
        "help me with my homework",
    ],
}


def _stem(word: str) -> str:
    if len(word) <= 4:
        return word
    return re.sub(r"(?:ing|ed|es|s)$", "", word) or word


def _features(text: str) -> set[str]:
    raw_words = re.findall(r"[a-z0-9]+", text.lower())
    stems = [_stem(w) for w in raw_words]
    bigrams = [f"{a}_{b}" for a, b in zip(stems, stems[1:])]
    return set(raw_words + stems + bigrams)


_documents = [
    (label, _features(sample))
    for label, samples in TRAINING.items()
    for sample in samples
]
_df = Counter(feature for _, features in _documents for feature in features)
_idf = {
    feature: 1.0 + math.log((1.0 + len(_documents)) / (1.0 + freq))
    for feature, freq in _df.items()
}


def _vector(features: set[str]) -> dict[str, float]:
    values = {f: _idf[f] for f in features if f in _idf}
    norm = math.sqrt(sum(v * v for v in values.values()))
    return {f: v / norm for f, v in values.items()} if norm else {}


_model = [(label, _vector(features)) for label, features in _documents]

# Build normalized class centroids for better generalization to unseen phrasings
_centroid_acc: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
for label, vec in _model:
    for f, w in vec.items():
        _centroid_acc[label][f] += w
_centroids: dict[str, dict[str, float]] = {}
for label, acc in _centroid_acc.items():
    norm = math.sqrt(sum(v * v for v in acc.values()))
    _centroids[label] = {f: v / norm for f, v in acc.items()} if norm else {}


def classify_intent_with_score(text: str) -> tuple[str, float, float]:
    """Return (intent_label, top_similarity, margin) or abstain to unsupported_question."""
    q = _vector(_features(text))
    if not q:
        return "unsupported_question", 0.0, 0.0

    max_scores: dict[str, float] = {}
    for label, vector in _model:
        similarity = sum(weight * vector.get(f, 0.0) for f, weight in q.items())
        max_scores[label] = max(max_scores.get(label, 0.0), similarity)

    blended: dict[str, float] = {}
    for label, cvec in _centroids.items():
        csim = sum(weight * cvec.get(f, 0.0) for f, weight in q.items())
        blended[label] = 0.7 * max_scores.get(label, 0.0) + 0.3 * csim

    ranked = sorted(blended.items(), key=lambda pair: pair[1], reverse=True)
    top_label, top_score = ranked[0]
    second_score = ranked[1][1] if len(ranked) > 1 else 0.0
    margin = top_score - second_score

    if top_score < 0.28 or margin < 0.025:
        return "unsupported_question", round(top_score, 4), round(margin, 4)

    # Topic guards prevent generic words such as "current" or "my" from
    # selecting a personal financial calculation.
    guards = {
        "tax_year_changes": r"\b(?:tax(?:es|ation)?|budget|fy|ay|act|rules?)\b",
        "year_explanation": r"\b(?:fy|ay|financial|assessment|tax\s*year)\b",
        "tax_slabs": r"\b(?:slabs?|brackets?|rates?|2024|2025|2026|exemption)\b",
        "rebate_explanation": r"\b(?:87a|rebate|marginal|relief)\b",
        "regime_comparison": r"\b(?:regimes?|old|new|opt|switch|compare)\b",
        "hra_calculation": r"\b(?:hra|rent|house\s*rent|10\s*13a)\b",
        "deductions_summary": r"\b(?:deduct\w*|80c|80d|chapter|ppf|elss|insurance)\b",
        "nps_deduction": r"\b(?:nps|80ccd|pension)\b",
        "home_loan_deduction": r"\b(?:home\s*loan|housing\s*loan|24b|24\s*\(?b\)?|emi)\b",
        "tds_and_refund": r"\b(?:tds|refund|owe|payable|balance|due)\b",
        "salary_and_income": r"\b(?:salary|income|standard\s*deduction|gross|taxable|interest)\b",
        "tax_saving_simulation": r"\b(?:what\s*if|what\s*happens|increase\w*|invest\w*|simulate|another|more|hike|bonus|crosses|goes\s*up)\b",
        "form16_help": r"\b(?:form\s*16|form16|26as|ais|pdf|upload|tan|scanned)\b",
        "clarification": r"\b(?:texas)\b",
    }
    if top_label in guards and not re.search(guards[top_label], text, re.I):
        return "unsupported_question", round(top_score, 4), round(margin, 4)

    return top_label, round(top_score, 4), round(margin, 4)


def classify_intent(text: str) -> str:
    """Return best intent label or abstain to unsupported_question."""
    label, _, _ = classify_intent_with_score(text)
    return label
