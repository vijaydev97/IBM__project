const $ = (id) => document.getElementById(id);
const fileInput = $("file");
const drop = $("drop");
let selected = null;

// All resume-derived text is inserted with textContent, never as HTML.
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function showError(message) {
  $("error").textContent = message;
  $("error").hidden = !message;
}

function choose(file) {
  if (!file) return;
  showError("");
  if (file.size > 10 * 1024 * 1024) return showError("The file is larger than 10 MB.");
  selected = file;
  $("file-name").textContent = file.name;
  $("submit").disabled = false;
}

fileInput.addEventListener("change", () => choose(fileInput.files[0]));
["dragenter", "dragover"].forEach((type) => drop.addEventListener(type, (e) => {
  e.preventDefault();
  drop.classList.add("over");
}));
["dragleave", "drop"].forEach((type) => drop.addEventListener(type, (e) => {
  e.preventDefault();
  drop.classList.remove("over");
}));
drop.addEventListener("drop", (e) => choose(e.dataTransfer.files[0]));

const toBase64 = (file) => new Promise((resolve, reject) => {
  const reader = new FileReader();
  reader.onload = () => resolve(reader.result.split(",")[1] || "");
  reader.onerror = () => reject(new Error("Could not read the file."));
  reader.readAsDataURL(file);
});

function view(name) {
  ["intake", "loading", "report"].forEach((id) => ($(id).hidden = id !== name));
  window.scrollTo(0, 0);
}

$("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!selected) return;
  showError("");
  view("loading");
  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename: selected.name, data: await toBase64(selected), role: $("role").value }),
    });
    const report = await response.json();
    if (!response.ok) throw new Error(report.error || "Analysis failed.");
    render(report);
    view("report");
  } catch (error) {
    view("intake");
    showError(error.message);
  }
});

const ICONS = {
  "Skills": "🧠", "Strengths": "💪", "Gaps": "🚧", "Experience": "💼", "Education": "🎓",
  "AI role recommendations": "🤖", "Machine learning prediction": "🤖", "Skill match from job dataset": "🎯",
  "How to improve": "💡", "Likely interview questions": "🎤",
};

function verdict(score) {
  if (score >= 80) return "🏆 Excellent profile";
  if (score >= 60) return "👍 Good profile";
  return "🌱 Room to grow";
}

function card(title, className) {
  const node = el("div", "card " + (className || ""));
  if (title) {
    const heading = el("h3");
    const icon = el("span", "icon", ICONS[title] || "✨");
    icon.setAttribute("aria-hidden", "true");
    heading.append(icon, el("span", "", title));
    node.appendChild(heading);
  }
  return node;
}

function list(title, items, className) {
  const node = card(title, className);
  const ul = el("ul");
  items.forEach((item) => ul.appendChild(el("li", "", item)));
  node.appendChild(items.length ? ul : el("p", "sub", "Nothing found in the resume."));
  return node;
}

function ring(score, label, color) {
  const node = el("div", "ring");
  node.style.setProperty("--p", score);
  node.style.setProperty("--c", color);
  const inner = el("div");
  inner.append(el("b", "", score), el("small", "", label));
  node.appendChild(inner);
  return node;
}

function bar(title, percent, detail) {
  const row = el("div", "bar-row");
  const head = el("div", "bar-head");
  head.append(el("span", "", title), el("span", "", percent + "%"));
  const track = el("div", "bar");
  const fill = el("span");
  fill.style.width = Math.max(0, Math.min(100, percent)) + "%";
  track.appendChild(fill);
  row.append(head, track, el("div", "sub", detail));
  return row;
}

function render(r) {
  const root = $("report");
  root.replaceChildren();

  if (r.engine === "offline") root.appendChild(el("div", "wide banner", "Offline analysis: scores come from rules and the job role prediction from a trained ML model. Check the results."));

  const hero = card("", "wide hero");
  const info = el("div", "hero-info");
  info.append(
    el("h2", "", r.name || "Candidate"),
    el("div", "sub", [r.headline, r.experience_level].filter(Boolean).join(" · ")),
    el("p", "about", r.about),
    el("span", "badge-sticker", verdict(r.overall_score))
  );
  const rings = el("div", "rings");
  rings.append(ring(r.overall_score, "Overall", "#8b5cf6"), ring(r.ats_score, "ATS score", "#22d3ee"));
  const avatar = el("div", "avatar", (r.name || "?").trim().charAt(0).toUpperCase());
  avatar.setAttribute("aria-hidden", "true");
  hero.append(avatar, info, rings);
  root.appendChild(hero);

  const skills = card("Skills", "wide");
  [[r.technical_skills, "chip"], [r.soft_skills, "chip soft"]].forEach(([items, className]) => {
    const chips = el("div", "chips");
    items.forEach((s) => chips.appendChild(el("span", className, s)));
    skills.appendChild(chips);
  });
  root.appendChild(skills);

  root.append(list("Strengths", r.strengths, "good"), list("Gaps", r.gaps, "warn"));

  const experience = card("Experience");
  r.experience.forEach((x) => {
    const item = el("div", "item");
    item.append(el("strong", "", x.role), el("div", "sub", [x.organisation, x.duration].filter(Boolean).join(" · ")));
    const ul = el("ul");
    x.highlights.forEach((h) => ul.appendChild(el("li", "", h)));
    item.appendChild(ul);
    experience.appendChild(item);
  });
  if (!r.experience.length) experience.appendChild(el("p", "sub", "No experience listed."));

  const education = card("Education");
  r.education.forEach((x) => {
    const item = el("div", "item");
    item.append(el("strong", "", x.degree), el("div", "sub", [x.institution, x.year].filter(Boolean).join(" · ")));
    education.appendChild(item);
  });
  if (!r.education.length) education.appendChild(el("p", "sub", "No education listed."));
  root.append(experience, education);

  const roles = card("AI role recommendations");
  r.recommended_roles.forEach((x) => roles.appendChild(bar(x.title, x.match, x.reason)));

  if (r.ml_prediction.length) {
    const model = card("Machine learning prediction", "wide");
    r.ml_prediction.forEach((x) => model.appendChild(bar(x.role, x.probability, "")));
    model.appendChild(el("p", "sub", "TF-IDF + Logistic Regression, trained on a synthetic dataset. Percentages are the model's probabilities."));
    root.appendChild(model);
  }

  const dataset = card("Skill match from job dataset");
  r.dataset_matches.forEach((x) =>
    dataset.appendChild(bar(x.role, x.match, x.missing.length ? "To learn: " + x.missing.join(", ") : "All listed skills found")));
  if (!r.dataset_matches.length) dataset.appendChild(el("p", "sub", "No matching skills in the dataset."));
  if (r.recommended_roles.length) root.appendChild(roles);
  else dataset.className += " wide";
  root.appendChild(dataset);

  root.append(list("How to improve", r.suggestions), list("Likely interview questions", r.interview_questions));

  const actions = el("div", "wide actions");
  const print = el("button", "btn save", "📥 Save as PDF");
  print.addEventListener("click", () => window.print());
  const again = el("button", "btn ghost", "Analyze another");
  again.addEventListener("click", () => view("intake"));
  actions.append(print, again);
  root.appendChild(actions);
}

fetch("/api/mode").then((res) => res.json()).then((mode) => {
  const offline = mode.engine === "offline";
  $("mode").textContent = offline ? "Offline mode: your resume stays on this computer." : "The resume is sent to the Claude API for analysis.";
  $("badge").textContent = offline ? "Offline analysis" : "AI-powered analysis";
}).catch(() => {});
