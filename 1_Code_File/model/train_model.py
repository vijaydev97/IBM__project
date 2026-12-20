"""Train the job-role model, test it on unseen rows and save the results to model/metrics.txt.

Run with:  python model/train_model.py
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sklearn.metrics import accuracy_score, classification_report  # noqa: E402
from sklearn.model_selection import train_test_split  # noqa: E402

from src.ml_model import build_model, load_dataset  # noqa: E402


def main() -> None:
    texts, labels = load_dataset()
    # Identical rows must not appear in both training and test data.
    unique = dict(zip(texts, labels))
    x_train, x_test, y_train, y_test = train_test_split(
        list(unique), list(unique.values()), test_size=0.2, random_state=42, stratify=list(unique.values()))
    predicted = build_model().fit(x_train, y_train).predict(x_test)

    report = (
        f"Training rows: {len(x_train)}\nTest rows: {len(x_test)}\n"
        f"Test accuracy: {accuracy_score(y_test, predicted):.2%}\n"
        "Note: the data is synthetic, so accuracy on real resumes will differ.\n\n"
        + classification_report(y_test, predicted, zero_division=0)
    )
    print(report)
    with open(os.path.join(ROOT, "model", "metrics.txt"), "w", encoding="utf-8") as handle:
        handle.write(report)


if __name__ == "__main__":
    main()
