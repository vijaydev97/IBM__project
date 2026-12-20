"""Build data/resume_dataset.csv: synthetic resume snippets labelled with a job role.

The rows are generated from data/job_roles.csv, so they are not real resumes.
Run with:  python model/make_dataset.py
"""

import csv
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROWS_PER_ROLE = 120

TEMPLATES = [
    "Skills: {skills}.", "Worked on projects using {skills}.", "Internship experience with {skills}.",
    "Final year student with knowledge of {skills}.", "Built applications using {skills}.",
    "Completed coursework and certifications in {skills}.",
]
FILLER = [
    "Good team player.", "Quick learner.", "Participated in college events.", "Looking for an entry level job.",
    "Strong communication skills.", "B.Tech graduate.", "Interested in solving real problems.",
]


def main() -> None:
    random.seed(42)
    with open(os.path.join(ROOT, "data", "job_roles.csv"), newline="", encoding="utf-8") as handle:
        roles = {r["role"]: r["skills"].split(";") for r in csv.DictReader(handle)}
    every_skill = sorted({s for skills in roles.values() for s in skills})

    path = os.path.join(ROOT, "data", "resume_dataset.csv")
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["role", "resume_text"])
        for role, skills in roles.items():
            for _ in range(ROWS_PER_ROLE):
                own = random.sample(skills, random.randint(2, min(5, len(skills))))
                noise = random.sample([s for s in every_skill if s not in skills], random.randint(0, 3))
                picked = own + noise
                random.shuffle(picked)
                text = random.choice(TEMPLATES).format(skills=", ".join(picked))
                writer.writerow([role, f"{text} {random.choice(FILLER)}"])
    print(f"Wrote {len(roles) * ROWS_PER_ROLE} rows to {path}")


if __name__ == "__main__":
    main()
