# ResumeIQ - AI Resume Analyzer and Job Recommendation System

Upload a resume (PDF, DOCX, TXT) and get a candidate profile, scores, skills, gaps, a machine
learning job-role prediction (TF-IDF + Logistic Regression), skill matching and interview questions.

## Folders

| Folder | Contents |
|---|---|
| `1_Code_File/` | Python source code and web interface |
| `2_Dataset/` | Training data (synthetic), job roles and a fictional sample resume |
| `3_Requirements_File/` | `requirements.txt` |
| `4_Project_Report/` | Project report with screenshots |

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r 3_Requirements_File/requirements.txt
python 1_Code_File/app.py
```

Open http://127.0.0.1:8000. No API key is needed.

To retrain and test the model: `python 1_Code_File/model/train_model.py`

The training data is synthetic, so the test accuracy does not show performance on real resumes.
