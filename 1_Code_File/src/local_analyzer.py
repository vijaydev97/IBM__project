"""Offline resume analysis (no API key): text extraction, NLP-style rules and scoring."""

import csv
import io
import re

EXTRA_SKILLS = [
    "C", "C++", "C#", "PHP", "Ruby", "Go", "Rust", "Swift", "R", "MATLAB", "Bootstrap", "Express",
    "MySQL", "PostgreSQL", "MongoDB", "Oracle", "Matplotlib", "Seaborn", "Plotly", "Streamlit",
    "Keras", "OpenCV", "NLP", "Deep Learning", "Tableau", "Jupyter", "GitHub", "Jenkins", "GraphQL",
]
SOFT_SKILLS = [
    "Communication", "Teamwork", "Leadership", "Problem Solving", "Time Management",
    "Adaptability", "Creativity", "Critical Thinking", "Public Speaking", "Management",
]
HEADINGS = {
    "summary": ("summary", "profile", "objective", "career objective", "about me", "about"),
    "skills": ("skills", "technical skills", "key skills", "core competencies"),
    "experience": ("experience", "work experience", "professional experience", "internship",
                   "internships", "employment history"),
    "education": ("education", "academic background", "qualifications", "academics"),
    "projects": ("projects", "academic projects", "personal projects"),
    "other": ("certifications", "certificates", "achievements", "awards", "hobbies", "languages",
              "interests", "activities", "declaration", "references"),
}
DEGREE = re.compile(
    r"\b(b\.?\s?tech|m\.?\s?tech|b\.?e\.|bca|mca|b\.?sc|m\.?sc|mba|bba|b\.?com|diploma|bachelor|master|ph\.?d|hsc|ssc|12th|10th)\b",
    re.IGNORECASE,
)
ACTION_VERBS = re.compile(
    r"\b(built|developed|designed|created|led|managed|implemented|improved|automated|analy[sz]ed|reduced|increased|deployed)\b",
    re.IGNORECASE,
)


def pdf_to_text(data: bytes) -> str:
    from pypdf import PdfReader  # imported lazily: only PDF files need it

    return "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)


def split_sections(text: str) -> dict:
    """Group resume lines under the heading they follow. Lines before any heading go to 'top'."""
    sections = {"top": []}
    current = "top"
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        key = line.lower().strip(" :-|")
        match = next((name for name, words in HEADINGS.items() if key in words), None)
        if match:
            current = match
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(line)
    return sections


def has_skill(skill: str, text: str) -> bool:
    # Short names such as "C", "R" and "Go" are case sensitive to avoid false matches.
    flags = 0 if len(skill) <= 2 else re.IGNORECASE
    pattern = r"(?<![A-Za-z0-9+#])" + re.escape(skill) + r"(?![A-Za-z0-9+#])"
    return re.search(pattern, text, flags) is not None


def dataset_skills(roles_csv: str) -> list:
    skills = []
    with open(roles_csv, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            for skill in row["skills"].split(";"):
                if skill.strip() and skill.strip() not in skills:
                    skills.append(skill.strip())
    return skills


def guess_name(lines: list) -> str:
    for line in lines[:5]:
        words = line.split()
        if 1 < len(words) <= 4 and all(w.replace(".", "").replace("'", "").isalpha() for w in words):
            return line.title() if line.isupper() else line
    return "Candidate"


def clean(line: str) -> str:
    return line.lstrip("•●▪-*‣· \t").strip()


def analyse_text(text: str, roles_csv: str, target_role: str = "") -> dict:
    if len(text.split()) < 20:
        return {"is_resume": False}
    sections = split_sections(text)
    experience_lines = [clean(l) for l in sections.get("experience", [])]
    education_lines = [clean(l) for l in sections.get("education", [])]
    project_lines = [clean(l) for l in sections.get("projects", [])]

    vocabulary = dataset_skills(roles_csv) + EXTRA_SKILLS
    # Links and email addresses are not skills (a github.com URL does not mean "GitHub" skill).
    prose = re.sub(r"\S+@\S+|\S*(?:\.com|://)\S*", " ", text)
    soft = [s for s in SOFT_SKILLS if has_skill(s, prose)]
    technical = []
    for skill in vocabulary:
        if skill not in SOFT_SKILLS and skill not in technical and has_skill(skill, prose):
            technical.append(skill)

    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
    phone = re.search(r"\+?\d[\d \-]{8,13}\d", text)
    link = re.search(r"(github\.com|linkedin\.com)", text, re.IGNORECASE)
    numbers = re.search(r"\d+\s?%|\b\d+\+|\b(?:by|of) \d+", " ".join(experience_lines + project_lines))
    verbs = len(ACTION_VERBS.findall(text))
    words = len(text.split())

    # Each check: (passed, ATS points, strength when passed, gap when failed, suggestion when failed)
    checks = [
        (bool(email), 15, "Email address is included", "No email address found", "Add a professional email address at the top."),
        (bool(phone), 10, "Phone number is included", "No phone number found", "Add your phone number."),
        (bool(link), 10, "Links to GitHub or LinkedIn", "No GitHub or LinkedIn link", "Add your GitHub and LinkedIn links."),
        ("skills" in sections, 15, "Has a clear skills section", "No skills section heading found", "Add a section headed 'Skills'."),
        (bool(education_lines), 15, "Has an education section", "No education section found", "Add a section headed 'Education' with degree and year."),
        (bool(experience_lines or project_lines), 15, "Shows experience or projects", "No experience or projects section", "Add internships or 2-3 projects."),
        (bool(numbers), 10, "Uses measurable results", "Few measurable results", "Quantify results, for example 'reduced load time by 30%'."),
        (150 <= words <= 900, 10, "Resume length is appropriate", "Resume is too short or too long", "Keep the resume to one or two pages of relevant content."),
    ]
    ats = sum(points for passed, points, *_ in checks if passed)
    overall = round(0.5 * ats + min(len(technical), 12) * 2.5 + min(verbs, 5) * 2 + (10 if project_lines else 0))

    roles = []
    with open(roles_csv, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            roles.append((row["role"], [s.strip() for s in row["skills"].split(";")]))
    gaps = [c[3] for c in checks if not c[0]]
    suggestions = [c[4] for c in checks if not c[0]]
    wanted = target_role.strip().lower()
    target = next((r for r in roles if wanted and wanted in r[0].lower()), None)
    if target:
        missing = [s for s in target[1] if not has_skill(s, text)]
        if missing:
            gaps.append(f"Missing for {target[0]}: {', '.join(missing)}")
            suggestions.append(f"Learn and show these for {target[0]}: {', '.join(missing[:4])}.")
    elif wanted:
        gaps.append(f"'{target_role.strip()}' is not in the job dataset, so it was not compared.")
    if verbs < 3:
        suggestions.append("Start bullet points with action verbs such as Built, Designed or Improved.")

    level = "Experienced" if len(experience_lines) > 6 else "Early career" if experience_lines else "Fresher"
    name = guess_name(sections["top"])
    about = f"{name} appears to be {'an' if level[0] in 'AE' else 'a'} {level.lower()} candidate"
    about += f" with skills in {', '.join(technical[:5])}." if technical else "."
    if project_lines:
        about += " The resume describes project work."
    if soft:
        about += f" Listed soft skills include {', '.join(soft[:3])}."

    experience = []
    if experience_lines:
        experience.append({"role": experience_lines[0], "organisation": "", "duration": "",
                           "highlights": experience_lines[1:6]})
    if project_lines:
        experience.append({"role": "Projects", "organisation": "", "duration": "",
                           "highlights": project_lines[:6]})

    questions = [f"Describe a project where you used {s}." for s in technical[:3]]
    questions += ["Tell me about a difficult problem you solved.", "Why are you interested in this role?"]

    return {
        "is_resume": True,
        "name": name,
        "headline": sections["top"][1][:90] if len(sections["top"]) > 1 and "@" not in sections["top"][1] else "",
        "about": about,
        "experience_level": level,
        "overall_score": overall,
        "ats_score": ats,
        "technical_skills": technical,
        "soft_skills": soft,
        "experience": experience,
        "education": [{"degree": l, "institution": "", "year": ""}
                      for l in education_lines if DEGREE.search(l) or len(education_lines) <= 3],
        "strengths": [c[2] for c in checks if c[0]],
        "gaps": gaps,
        "recommended_roles": [],
        "suggestions": suggestions,
        "interview_questions": questions,
    }
