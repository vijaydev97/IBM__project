# ResumeIQ - AI Resume Analyzer and Job Recommendation System

Upload a resume (PDF, DOCX, TXT) and get a candidate profile, overall and ATS scores, skills,
strengths, gaps, a machine learning job-role prediction, skill matching, tips and interview questions.

## Folder structure

```
PBL/
├── app.py                  Web server (start here)
├── requirements.txt
├── src/
│   ├── analyzer.py         File handling and the analysis pipeline
│   ├── local_analyzer.py   Offline rules: sections, skills, scores
│   └── ml_model.py         TF-IDF + Logistic Regression role predictor
├── model/
│   ├── make_dataset.py     Builds the training data
│   ├── train_model.py      Trains, tests and saves the metrics
│   └── metrics.txt         Latest test results
├── data/
│   ├── resume_dataset.csv  Training data (synthetic)
│   ├── job_roles.csv       Job roles and required skills
│   └── sample.pdf          Fictional resume for testing
├── static/                 Web interface
└── report/Project_Report.pdf
```

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:8000. No API key is needed.

To retrain and test the model:

```bash
python model/train_model.py
```

## The machine learning model

Resume text is turned into TF-IDF features and classified into one of the job roles with Logistic
Regression. The model trains from `data/resume_dataset.csv` the first time it is used.

The dataset is **synthetic**: it was generated from `job_roles.csv` by `model/make_dataset.py`, not
collected from real resumes. Test accuracy therefore does not show how well it works on real resumes.

## Optional generative AI

If `ANTHROPIC_API_KEY` is set, Claude writes the profile and scores instead of the offline rules, and
the resume is sent to Anthropic's API. The ML prediction is still computed locally.

Automated results can be wrong. Do not use them as the only basis for a hiring decision.
