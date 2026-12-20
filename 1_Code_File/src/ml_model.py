"""Machine learning model that predicts a job role from resume text.

TF-IDF turns text into numbers; Logistic Regression learns which words go with which role.
The model trains from data/resume_dataset.csv on first use (under a few seconds).
"""

import csv
import os
from functools import lru_cache

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASET = os.path.join(ROOT, "data", "resume_dataset.csv")


def load_dataset() -> tuple:
    with open(DATASET, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    return [r["resume_text"] for r in rows], [r["role"] for r in rows]


def build_model():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline

    # The token pattern keeps names such as C++, C# and Node.js whole.
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), token_pattern=r"(?u)\b\w[\w+#]*(?:\.\w+)*", sublinear_tf=True)
    return make_pipeline(vectorizer, LogisticRegression(max_iter=1000))


@lru_cache(maxsize=1)
def trained_model():
    texts, labels = load_dataset()
    return build_model().fit(texts, labels)


def predict(text: str, top: int = 3) -> list:
    model = trained_model()
    probabilities = model.predict_proba([text])[0]
    ranked = sorted(zip(model.classes_, probabilities), key=lambda pair: pair[1], reverse=True)
    return [{"role": str(role), "probability": round(100 * float(p))} for role, p in ranked[:top]]
