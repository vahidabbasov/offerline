"use strict";

const STAGES = [
  ["saved", "Saved", "--st-saved"],
  ["applied", "Applied", "--st-applied"],
  ["interview", "Interview", "--st-interview"],
  ["offer", "Offer", "--st-offer"],
  ["closed", "Closed", "--st-closed"],
];
const TONES = [["professional", "Professional"], ["warm", "Warm"], ["direct", "Direct"]];
const DETAIL_FIELDS = ["title", "company", "location", "work_type", "salary", "contact", "url", "follow_up_days", "notes", "description"];
const VIEW_TITLES = { board: "Board", letters: "Cover letters", sources: "Job Sources", cv: "My CV", profile: "Profile", settings: "Settings" };

const ICONS = {
  pin: '<path d="M12 21s-6-5.6-6-11a6 6 0 0 1 12 0c0 5.4-6 11-6 11z"/><circle cx="12" cy="10" r="2.2"/>',
  pay: '<path d="M12 3v18M16.5 7.5c0-1.7-2-3-4.5-3s-4.5 1.3-4.5 3S9.5 10.5 12 11s4.5 1.3 4.5 3.5-2 3-4.5 3-4.5-1.3-4.5-3"/>',
  home: '<path d="M4 11 12 4l8 7v9H4z"/><path d="M10 20v-5h4v5"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  briefcase: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5h6v2"/>',
  send: '<path d="M4 12 20 4l-6 16-3-7z"/>',
  chat: '<path d="M5 5h14v10H9l-4 4z"/>',
  bell: '<path d="M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15z"/><path d="M10 20a2 2 0 0 0 4 0"/>',
  file: '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5"/>',
  mail: '<path d="M4 6h16v12H4z"/><path d="m4 7 8 6 8-6"/>',
  check: '<path d="m5 12 4 4 10-10"/>',
  alert: '<path d="M12 8v5M12 16.5v.5"/><circle cx="12" cy="12" r="9"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 20c1.5-4 4.5-6 8-6s6.5 2 8 6"/>',
  camera: '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M12 2.5v3M12 18.5v3M4.2 6.2l2.1 2.1M17.7 15.7l2.1 2.1M2.5 12h3M18.5 12h3M4.2 17.8l2.1-2.1M17.7 8.3l2.1-2.1"/>',
  keyboard: '<rect x="2.5" y="6" width="19" height="12" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10"/>',
  spark: '<path d="M12 3l2.2 5.8L20 11l-5.8 2.2L12 19l-2.2-5.8L4 11l5.8-2.2z"/>',
  logout: '<path d="M15 4h4v16h-4"/><path d="M10 8l-4 4 4 4"/><path d="M6 12h10"/>',
  monitor: '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  moon: '<path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z"/>',
  download: '<path d="M12 4v11M7 10l5 5 5-5"/><path d="M5 20h14"/>',
  word: '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5"/><path d="m9.5 12 1.2 5 1.3-3.5 1.3 3.5 1.2-5"/>',
  pdf: '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5"/><path d="M9.5 17v-4h1.5a1.2 1.2 0 0 1 0 2.5H9.5"/>',
  text: '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 12h6M10 15h6M10 18h4"/>',
  chevron: '<path d="m7 10 5 5 5-5"/>',
  upload: '<path d="M12 16V4M7 9l5-5 5 5"/><path d="M4 16v4h16v-4"/>',
  external: '<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
  search: '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4-4"/>',
  flag: '<path d="M5 21V4h11l-1.5 4L16 12H5"/>',
  dots: '<circle cx="5" cy="12" r="1.3"/><circle cx="12" cy="12" r="1.3"/><circle cx="19" cy="12" r="1.3"/>',
  star: '<path d="m12 3.5 2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8-4.3-4.1 5.9-.9z"/>',
  pencil: '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="m13.5 6.5 4 4"/>',
  trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>',
};

const state = { jobs: [], letters: [], resumes: [], undo: null, status: null, profile: null, account: null, job: null, tab: "details", tone: "professional", letterId: null, view: "board", query: "" };
const $ = (id) => document.getElementById(id);

// ---------- small helpers ----------

function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === null || value === undefined || value === false) continue;
    if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else if (key === "class") el.className = value;
    else el.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    el.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return el;
}

function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.innerHTML = ICONS[name];
  return svg;
}

function companyMark(name, big = false) {
  const text = (name || "?").trim();
  let hash = 0;
  for (const ch of text.toLowerCase()) hash = (hash * 31 + ch.charCodeAt(0)) % 360;
  return h("span", { class: `company-mark${big ? " big" : ""}`, style: `--h: ${hash}`, "aria-hidden": "true" }, text.charAt(0).toUpperCase());
}

class ApiError extends Error {
  constructor(message, status, code) { super(message); this.status = status; this.code = code; }
}

async function api(method, path, body) {
  const options = { method, headers: {} };
  if (body instanceof FormData) options.body = body;
  else if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new ApiError("Offerline isn't responding. Check that it's still running.", 0);
  }
  if (response.status === 204) return null;
  if (response.status === 401) {
    location.href = "/signin";
    throw new ApiError("Please sign in.", 401);
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    let message = data.detail;
    if (Array.isArray(message)) message = "Some fields aren't valid: " + message.map((d) => d.loc.at(-1)).join(", ");
    throw new ApiError(message || "Something went wrong. Try again.", response.status, data.code);
  }
  return data;
}

let toastTimer;
function toast(message, isError = false) {
  const el = $("toast");
  el.textContent = message;
  el.classList.toggle("error", isError);
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (el.hidden = true), isError ? 6000 : 2800);
}

async function busy(button, label, work) {
  const original = [...button.childNodes];
  button.disabled = true;
  button.replaceChildren(h("span", { class: "spinner", "aria-hidden": "true" }), label);
  try {
    return await work();
  } finally {
    button.disabled = false;
    button.replaceChildren(...original);
  }
}

const fitClass = (score) => (score >= 75 ? "hi" : score >= 55 ? "mid" : "lo");
const ago = (days) => (days <= 0 ? "today" : days === 1 ? "yesterday" : `${days} days ago`);
const firstName = (user) => (user.name || user.email).split(/[\s@]/)[0];

function greeting() {
  const hour = new Date().getHours();
  return hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";
}

// ---------- views ----------

function showView(view) {
  state.view = view;
  for (const item of document.querySelectorAll(".nav-item")) item.classList.toggle("on", item.dataset.view === view);
  for (const name of Object.keys(VIEW_TITLES)) $(`view-${name}`).hidden = name !== view;
  $("search-wrap").hidden = view !== "board";
  renderHeader();
  closeMenu();
  if (view === "letters") loadLetters();
  if (view === "sources") loadSources();
  if (view === "cv") loadCvs();
  if (view === "profile") loadPage(renderProfile);
  if (view === "settings") loadPage(renderSettings);
}

for (const item of document.querySelectorAll(".nav-item")) item.addEventListener("click", () => showView(item.dataset.view));

function renderHeader() {
  $("today").textContent = new Date().toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" });
  $("page-title").textContent = state.view === "board" && state.status
    ? `${greeting()}, ${firstName(state.status.user)}`
    : VIEW_TITLES[state.view];
}

// ---------- loading ----------

async function refresh() {
  const [jobs, status, stats] = await Promise.all([api("GET", "/api/jobs"), api("GET", "/api/status"), api("GET", "/api/stats")]);
  state.jobs = jobs;
  state.status = status;
  state.stats = stats;
  renderHeader();
  renderSidebar();
  renderKpis(stats);
  renderSetup();
  renderBoard();
}

function renderSidebar() {
  const { user, usage, has_resume } = state.status;
  paintAvatar($("avatar"), user);
  $("me-name").textContent = user.name || firstName(user);
  $("me-email").textContent = user.email;
  $("nav-jobs").textContent = state.jobs.length || "";
  $("nav-cv-dot").hidden = has_resume;

  const card = $("plan-card");
  if (usage.plan === "pro") {
    const pct = Math.min(100, (100 * usage.month_actions) / usage.month_cap);
    card.replaceChildren(
      h("div", { class: "row" }, h("b", {}, "Pro plan"), h("span", { class: "muted" }, `${usage.month_actions}/${usage.month_cap}`)),
      h("div", { class: "meter" }, h("i", { style: `width: ${pct}%` })),
      h("span", { class: "muted small" }, "AI actions this month"),
    );
  } else {
    const left = Math.max(0, usage.week_limits.letter - usage.week_used.letter);
    const pct = (100 * usage.week_used.letter) / usage.week_limits.letter;
    card.replaceChildren(
      h("div", { class: "row" }, h("b", {}, "Free plan"), h("span", { class: "muted" }, `${left} letters left`)),
      h("div", { class: "meter" }, h("i", { style: `width: ${pct}%` })),
      h("span", { class: "muted small" }, `Resets ${usage.resets}`),
      h("button", { class: "btn primary small", type: "button", onclick: upgrade }, "Upgrade to Pro"),
    );
  }
}

const PRO_SOON = ["Pro is coming soon", "We're still building payments. Until then, the Free plan gives you 3 cover letters and 3 fit checks every week."];

function upgrade() {
  if (state.status.plan_switch) showView("settings");
  else comingSoon(...PRO_SOON);
}

function renderKpis(stats) {
  const active = state.jobs.filter((j) => j.status !== "closed").length;
  const kpi = (iconName, label, value, note, cls = "") =>
    h("div", { class: `kpi ${cls}` }, h("span", { class: "label" }, icon(iconName), label), h("span", { class: "value" }, value), h("span", { class: "note" }, note));
  $("kpis").replaceChildren(
    kpi("briefcase", "Active jobs", active, `${state.jobs.length} in total`),
    kpi("send", "Applied this week", stats.applied_this_week, "Applications sent since Monday"),
    kpi("chat", "Reply rate", stats.reply_rate === null ? "–" : `${stats.reply_rate}%`, "Applications that reached an interview"),
    kpi("bell", "Follow-ups due", stats.follow_ups_due, stats.follow_ups_due ? "Nudge these recruiters today" : "You're all caught up", stats.follow_ups_due ? "alert" : ""),
  );
}

function renderSetup() {
  const { has_resume } = state.status;
  const hasJobs = state.jobs.length > 0;
  const box = $("setup");
  box.hidden = has_resume && hasJobs;
  if (box.hidden) return;
  const step = (n, done, title, text, action) =>
    h("div", { class: `step ${done ? "done" : ""}` },
      h("span", { class: "num" }, done ? icon("check") : n),
      h("div", {}, h("b", {}, title), h("span", {}, text)),
      done ? null : action,
    );
  box.replaceChildren(
    h("div", {}, h("h2", {}, "Get set up in two steps"), h("p", { class: "muted" }, "Then check your fit and write cover letters for any job.")),
    h("div", { class: "steps" },
      step(1, has_resume, "Add your CV", "So Offerline knows your experience", h("button", { class: "btn ghost small", type: "button", onclick: () => showView("cv") }, "Add CV")),
      step(2, hasJobs, "Add a job", "Paste a link or the job description", h("button", { class: "btn primary small", type: "button", onclick: openAdd }, "Add job")),
    ),
  );
}

// ---------- board ----------

function statusLine(job) {
  switch (job.status) {
    case "saved": return `Saved ${ago(job.days_in_status)}`;
    case "applied": return job.follow_up_due ? "Follow up now" : `Applied ${ago(job.days_in_status)}`;
    case "interview": return `Interviewing · ${ago(job.days_in_status)}`;
    case "offer": return "Offer received";
    default: return `Closed ${ago(job.days_in_status)}`;
  }
}

function matches(job) {
  if (!state.query) return true;
  const hay = [job.title, job.company, job.location, job.notes].join(" ").toLowerCase();
  return hay.includes(state.query);
}

function renderBoard() {
  const columns = STAGES.map(([key, label, color]) => {
    const all = state.jobs.filter((j) => j.status === key);
    const jobs = all.filter(matches).sort((a, b) => (b.follow_up_due - a.follow_up_due) || b.updated_at.localeCompare(a.updated_at));
    const column = h("section", { class: "column", "data-status": key, "aria-label": label },
      h("div", { class: "col-head", style: `--c: var(${color})` },
        h("span", { class: "dot" }), label, h("span", { class: "count" }, all.length),
        key === "saved" ? h("button", { class: "icon-btn", type: "button", "aria-label": "Add job", title: "Add job", onclick: openAdd }, icon("plus")) : null,
      ),
      jobs.length ? jobs.map(card) : h("p", { class: "empty" }, state.query ? "No matches" : key === "saved" ? "Jobs you add land here" : "Drag a job here"),
    );
    column.addEventListener("dragover", (e) => { e.preventDefault(); column.classList.add("drop"); });
    column.addEventListener("dragleave", (e) => { if (!column.contains(e.relatedTarget)) column.classList.remove("drop"); });
    column.addEventListener("drop", async (e) => {
      e.preventDefault();
      column.classList.remove("drop");
      const id = Number(e.dataTransfer.getData("text/plain"));
      const job = state.jobs.find((j) => j.id === id);
      if (job && job.status !== key) await moveJob(id, key);
    });
    return column;
  });
  $("board").replaceChildren(...columns);
}

function card(job) {
  const classes = ["card", job.follow_up_due ? "due" : "", job.status === "offer" ? "offer" : ""].join(" ");
  const chips = [
    job.location ? h("span", { class: "chip" }, icon("pin"), job.location) : null,
    job.work_type ? h("span", { class: "chip" }, icon("home"), job.work_type) : null,
    job.salary ? h("span", { class: "chip pay" }, icon("pay"), job.salary) : null,
  ].filter(Boolean);
  const el = h("button", { class: classes, type: "button", draggable: "true", onclick: () => openJob(job.id) },
    h("div", { class: "card-top" },
      companyMark(job.company || job.title),
      h("div", { class: "card-titles" }, h("b", {}, job.title), h("span", {}, job.company || "Company not set")),
    ),
    chips.length ? h("div", { class: "chips" }, chips) : null,
    h("div", { class: "card-foot" },
      h("span", { class: "when" }, statusLine(job)),
      job.fit_score !== null ? h("span", { class: `fit ${fitClass(job.fit_score)}` }, `${job.fit_score}% fit`) : null,
    ),
  );
  el.addEventListener("dragstart", (e) => { e.dataTransfer.setData("text/plain", String(job.id)); el.classList.add("dragging"); });
  el.addEventListener("dragend", () => el.classList.remove("dragging"));
  return el;
}

$("search").addEventListener("input", (e) => {
  state.query = e.target.value.trim().toLowerCase();
  renderBoard();
});

async function moveJob(id, status) {
  try {
    await api("PATCH", `/api/jobs/${id}`, { status });
    await refresh();
    if (state.job && state.job.id === id) await openJob(id, state.tab);
    toast(`Moved to ${STAGES.find(([k]) => k === status)[1]}`);
  } catch (e) {
    toast(e.message, true);
  }
}

// ---------- job drawer ----------

async function openJob(id, tab = "details") {
  try {
    state.job = await api("GET", `/api/jobs/${id}`);
  } catch (e) {
    toast(e.message, true);
    return;
  }
  const job = state.job;
  if (!job.letters.some((l) => l.id === state.letterId)) state.letterId = job.letters[0]?.id ?? null;
  $("d-mark").replaceWith(Object.assign(companyMark(job.company || job.title, true), { id: "d-mark" }));
  $("d-title").textContent = job.title;
  $("d-sub").textContent = [job.company, job.location, job.work_type, job.salary].filter(Boolean).join(" · ") || "Add the company, pay and location under Details";
  $("d-followup").hidden = !job.follow_up_due;
  $("stage-picker").replaceChildren(...STAGES.map(([key, label, color]) => h("button", {
    type: "button", role: "radio", "aria-checked": String(job.status === key), class: job.status === key ? "on" : "",
    style: `--c: var(${color})`, onclick: () => job.status !== key && moveJob(job.id, key),
  }, h("i"), label)));
  for (const field of DETAIL_FIELDS) $(`f-${field}`).value = job[field] ?? "";
  resetDelete();
  $("drawer").hidden = false;
  $("scrim").hidden = false;
  showTab(tab);
}

function closeJob() {
  $("drawer").hidden = true;
  $("scrim").hidden = true;
  state.job = null;
  if (state.view === "letters") loadLetters();
}

function showTab(tab) {
  state.tab = tab;
  for (const el of document.querySelectorAll(".tab")) el.classList.toggle("on", el.dataset.tab === tab);
  for (const name of ["details", "fit", "letter"]) $(`tab-${name}`).hidden = name !== tab;
  if (tab === "fit") renderFit();
  if (tab === "letter") renderLetter();
}

$("details-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const body = {};
  for (const field of DETAIL_FIELDS) body[field] = field === "follow_up_days" ? Number($(`f-${field}`).value) || 7 : $(`f-${field}`).value.trim();
  try {
    await api("PATCH", `/api/jobs/${state.job.id}`, body);
    closeJob();
    await refresh();
    toast("Changes saved");
  } catch (err) {
    toast(err.message, true);
  }
});

function resetDelete() {
  const button = $("delete-job");
  button.classList.remove("armed");
  button.textContent = "Delete job";
}

$("delete-job").addEventListener("click", async () => {
  const button = $("delete-job");
  if (!button.classList.contains("armed")) {
    button.classList.add("armed");
    button.textContent = "Click again to delete";
    setTimeout(resetDelete, 4000);
    return;
  }
  try {
    await api("DELETE", `/api/jobs/${state.job.id}`);
    closeJob();
    await refresh();
    toast("Job deleted");
  } catch (err) {
    toast(err.message, true);
  }
});

$("close-drawer").addEventListener("click", closeJob);
$("scrim").addEventListener("click", closeJob);
for (const tab of document.querySelectorAll(".tab")) tab.addEventListener("click", () => showTab(tab.dataset.tab));
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !openMenuState && !$("drawer").hidden && !document.querySelector("dialog[open]")) closeJob();
});

// ---------- AI readiness ----------

function aiBlocker() {
  if (!state.status.has_resume) return ["Add your CV first, so Offerline knows your experience.", "cv"];
  if (!state.status.ai_available) return ["AI features are switched off right now. Please try again later.", null];
  if ((state.job.description || "").trim().length < 100)
    return ["Add the job description under Details first, so there's something to compare with.", "details"];
  return null;
}

function blockerCallout([message, action]) {
  const button = action === "cv"
    ? h("button", { class: "btn primary", type: "button", onclick: () => { closeJob(); showView("cv"); } }, "Add your CV")
    : action === "details" ? h("button", { class: "btn ghost", type: "button", onclick: () => showTab("details") }, "Go to Details") : null;
  return h("div", { class: "callout" }, h("p", {}, message), button);
}

function limitNote(kind) {
  const usage = state.status.usage;
  if (usage.plan === "pro") return `Pro · ${usage.month_actions} of ${usage.month_cap} AI actions used this month`;
  const left = Math.max(0, usage.week_limits[kind] - usage.week_used[kind]);
  return `${left} of ${usage.week_limits[kind]} free ${kind === "fit" ? "fit checks" : "letters"} left this week`;
}

// ---------- fit check ----------

function renderFit() {
  const job = state.job;
  const blocker = aiBlocker();
  const run = h("button", { class: "btn primary", type: "button" }, job.fit ? "Check again" : "Check my fit");
  run.addEventListener("click", () => busy(run, "Comparing your CV with the job…", async () => {
    try {
      await api("POST", `/api/jobs/${job.id}/fit`);
      await refresh();
      await openJob(job.id, "fit");
    } catch (e) {
      toast(e.message, true);
    }
  }));

  const parts = [];
  if (job.fit) {
    const fit = job.fit;
    parts.push(
      h("div", { class: "fit-hero" },
        h("div", { class: `score-ring ${fitClass(fit.score)}`, style: `--p: ${fit.score}`, "aria-label": `Fit score ${fit.score} out of 100` }, h("span", {}, fit.score)),
        h("div", { class: "stack" }, h("h3", {}, fitLabel(fit.score)), h("p", { class: "muted" }, fit.summary)),
      ),
      h("div", { class: "fit-lists" },
        fitBox("good", "What you have", fit.strengths),
        fitBox("gap", "What's missing", fit.gaps),
        fitBox("tip", "Put these first in your application", fit.highlight),
      ),
    );
  } else if (!blocker) {
    parts.push(h("div", { class: "callout" },
      h("h3", {}, "How well do you match this job?"),
      h("p", { class: "muted" }, "Offerline compares your CV with the job description: a score from 0 to 100, what you have, what's missing, and what to put first."),
    ));
  }
  parts.push(blocker ? blockerCallout(blocker) : h("div", { class: "toolbar" }, run, h("span", { class: "limit-note" }, limitNote("fit"))));
  $("tab-fit").replaceChildren(...parts);
}

function fitLabel(score) {
  return score >= 85 ? "Strong match" : score >= 70 ? "Good match" : score >= 50 ? "Partial match" : "Weak match";
}

function fitBox(kind, title, items) {
  if (!items || !items.length) return null;
  return h("div", { class: `fit-box ${kind}` }, h("h3", {}, title), h("ul", {}, items.map((item) => h("li", {}, item))));
}

// ---------- cover letter tab ----------

let saveTimer;

function renderLetter() {
  const job = state.job;
  const blocker = aiBlocker();
  const letter = job.letters.find((l) => l.id === state.letterId) || null;

  const tones = h("div", { class: "tones", role: "radiogroup", "aria-label": "Tone" },
    TONES.map(([key, label]) => h("button", {
      class: `tone ${state.tone === key ? "on" : ""}`, type: "button", role: "radio", "aria-checked": String(state.tone === key),
      onclick: () => { state.tone = key; renderLetter(); },
    }, label)),
  );
  const write = h("button", { class: "btn primary", type: "button" }, letter ? "Write a new version" : "Write cover letter");
  write.addEventListener("click", () => busy(write, "Writing your letter…", async () => {
    try {
      const created = await api("POST", `/api/jobs/${job.id}/letters`, { tone: state.tone });
      state.letterId = created.id;
      await refresh();
      await openJob(job.id, "letter");
    } catch (e) {
      toast(e.message, true);
    }
  }));

  const parts = [];
  if (!letter) {
    parts.push(h("div", { class: "callout" },
      h("h3", {}, "A one-page cover letter for this job"),
      h("p", { class: "muted" }, "Written from your CV and this job description, using only true facts from your CV. Pick a tone, then read and adjust it."),
    ));
  }
  parts.push(blocker ? blockerCallout(blocker) : h("div", { class: "toolbar" }, tones, h("span", { class: "spacer" }), write));
  if (!blocker) parts.push(h("span", { class: "limit-note" }, limitNote("letter")));

  if (letter) {
    if (job.letters.length > 1) {
      const pick = h("select", { "aria-label": "Choose a letter version", onchange: (e) => { state.letterId = Number(e.target.value); renderLetter(); } },
        job.letters.map((l, i) => {
          const option = h("option", { value: l.id }, `Version ${job.letters.length - i} · ${l.tone} · ${new Date(l.created_at).toLocaleDateString()}`);
          option.selected = l.id === letter.id;
          return option;
        }),
      );
      parts.push(pick);
    }
    const text = h("textarea", { class: "letter-text", "aria-label": "Cover letter text", spellcheck: "true" });
    text.value = letter.body;
    const words = h("span", {}, wordCount(letter.body));
    const saved = h("span", {}, "Saved");
    text.addEventListener("input", () => {
      if (state.undo?.letterId === letter.id) { state.undo = null; meta.replaceChild(saved, meta.children[1]); }
      words.textContent = wordCount(text.value);
      saved.textContent = "Saving…";
      clearTimeout(saveTimer);
      saveTimer = setTimeout(async () => {
        try {
          const updated = await api("PUT", `/api/letters/${letter.id}`, { body: text.value });
          letter.body = updated.body;
          saved.textContent = "Saved";
        } catch (e) {
          saved.textContent = "Not saved";
          toast(e.message, true);
        }
      }, 700);
    });

    const revise = (change, label) => {
      const button = h("button", { class: "btn ghost small", type: "button" }, label);
      button.addEventListener("click", async () => {
        const [title, what] = REVISE_TEXT[change];
        const ok = await ask({
          title,
          message: `Offerline will ${what}. Your current text, including any edits you made, will be replaced. You can undo it right after.`,
          ok: "Rewrite letter",
        });
        if (!ok) return;
        await busy(button, "…", async () => {
          try {
            const before = text.value;
            const updated = await api("POST", `/api/letters/${letter.id}/revise`, { change });
            state.undo = { letterId: letter.id, body: before, label: REVISE_TEXT[change][2] };
            letter.body = updated.body;
            renderLetter();
          } catch (e) {
            toast(e.message, true);
          }
        });
      });
      return button;
    };
    const undo = state.undo?.letterId === letter.id
      ? h("span", { class: "undo-note" }, state.undo.label, h("button", { class: "link-btn", type: "button", onclick: async () => {
          try {
            const restored = await api("PUT", `/api/letters/${letter.id}`, { body: state.undo.body });
            letter.body = restored.body;
            state.undo = null;
            renderLetter();
            toast("Your previous text is back");
          } catch (e) { toast(e.message, true); }
        } }, "Undo"))
      : null;
    const copy = h("button", { class: "btn ghost small", type: "button", onclick: async () => {
      try { await navigator.clipboard.writeText(text.value); toast("Copied"); }
      catch { text.select(); toast("Press Ctrl+C to copy"); }
    } }, "Copy");
    const remove = h("button", { class: "btn danger-ghost small", type: "button", onclick: async () => {
      const ok = await ask({ title: "Delete this letter?", message: "This version of the letter is deleted for good. Other versions stay.", ok: "Delete letter", danger: true });
      if (!ok) return;
      try {
        await api("DELETE", `/api/letters/${letter.id}`);
        state.letterId = null;
        await openJob(job.id, "letter");
      } catch (e) { toast(e.message, true); }
    } }, "Delete letter");

    const meta = h("div", { class: "letter-meta" }, words, undo || saved, remove);
    parts.push(
      h("div", { class: "toolbar" },
        state.status.ai_available ? [revise("shorter", "Shorter"), revise("formal", "More formal"), revise("warmer", "Warmer")] : null,
        h("span", { class: "spacer" }),
        copy,
        downloadButton(letter.id),
      ),
      h("div", { class: "letter-sheet" }, text),
      meta,
    );
  }
  $("tab-letter").replaceChildren(...parts);
}

// Title, what will happen, and the note shown next to Undo afterwards.
const REVISE_TEXT = {
  shorter: ["Make this letter shorter?", "rewrite your letter to be about 30% shorter", "Made shorter."],
  formal: ["Make this letter more formal?", "rewrite your letter in a more formal tone", "Made more formal."],
  warmer: ["Make this letter warmer?", "rewrite your letter in a warmer, friendlier tone", "Made warmer."],
};

// A small yes/no window. Resolves to true only when the person confirms.
function ask({ title, message, ok = "Continue", danger = false }) {
  const dialog = $("confirm-dialog");
  $("confirm-title").textContent = title;
  $("confirm-message").textContent = message;
  const yes = $("confirm-ok");
  yes.textContent = ok;
  yes.className = `btn ${danger ? "danger-solid" : "primary"}`;
  dialog.returnValue = "";
  dialog.showModal();
  yes.focus();
  return new Promise((resolve) => dialog.addEventListener("close", () => resolve(dialog.returnValue === "ok"), { once: true }));
}

$("confirm-ok").addEventListener("click", () => $("confirm-dialog").close("ok"));
$("confirm-cancel").addEventListener("click", () => $("confirm-dialog").close("cancel"));

const DOWNLOADS = [["docx", "Word document", ".docx · edit before sending", "word"], ["pdf", "PDF", ".pdf · ready to upload", "pdf"], ["txt", "Plain text", ".txt · for online forms", "text"]];

function downloadButton(letterId) {
  const button = h("button", { class: "btn primary small", type: "button", "aria-haspopup": "menu", "aria-expanded": "false" }, icon("download"), "Download", icon("chevron"));
  button.addEventListener("click", () => openMenu(button, DOWNLOADS.map(([fmt, label, note, iconName]) =>
    menuItem(iconName, h("span", { class: "two-line" }, h("b", {}, label), h("span", {}, note)), () => {
      downloadUrl(`/api/letters/${letterId}/${fmt}`);
    })), { align: "end" }));
  return button;
}

function downloadUrl(href) {
  const link = h("a", { href, download: "" });
  document.body.append(link);
  link.click();
  link.remove();
}

function wordCount(text) {
  const n = (text.trim().match(/\S+/g) || []).length;
  return `${n} words${n > 380 ? " · a bit long for one page" : ""}`;
}

// ---------- cover letters page ----------

async function loadLetters() {
  try {
    state.letters = await api("GET", "/api/letters");
  } catch (e) {
    toast(e.message, true);
    return;
  }
  $("nav-letters").textContent = state.letters.length || "";
  const list = $("letters-list");
  if (!state.letters.length) {
    list.replaceChildren(h("div", { class: "empty-state" },
      icon("mail"),
      h("h2", {}, "No cover letters yet"),
      h("p", { class: "muted" }, "Open any job on your board and choose Cover letter to write one in seconds."),
      h("button", { class: "btn primary", type: "button", onclick: () => showView("board") }, "Go to your board"),
    ));
    return;
  }
  list.replaceChildren(...state.letters.map((l) => h("button", {
    class: "letter-card", type: "button",
    onclick: () => { state.letterId = l.id; openJob(l.job_id, "letter"); },
  },
    h("div", { class: "card-top" }, companyMark(l.company || l.title), h("div", { class: "card-titles" }, h("b", {}, l.title), h("span", {}, l.company || "Company not set"))),
    h("p", { class: "preview" }, l.body),
    h("div", { class: "foot" }, h("span", {}, `${l.tone.charAt(0).toUpperCase()}${l.tone.slice(1)} tone`), h("span", {}, new Date(l.updated_at).toLocaleDateString())),
  )));
}

// ---------- add job ----------

function openAdd() {
  $("add-form").reset();
  $("add-notice").hidden = true;
  $("add-text-label").textContent = "Or paste the job description";
  $("add-dialog").showModal();
  $("add-url").focus();
}

$("open-add").addEventListener("click", openAdd);
$("close-add").addEventListener("click", () => $("add-dialog").close());

$("add-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const url = $("add-url").value.trim();
  const text = $("add-text").value.trim();
  if (!url && !text) {
    showNotice("Paste a job link, or copy the job description from the posting and paste it below.");
    return;
  }
  const button = $("add-submit");
  await busy(button, text ? "Adding the job…" : "Reading the job…", async () => {
    try {
      const job = await api("POST", "/api/jobs/import", { url, text });
      $("add-dialog").close();
      if (state.view !== "board") showView("board");
      await refresh();
      await openJob(job.id);
      toast("Job added");
    } catch (err) {
      showNotice(err.message);
      if (err.status === 422) {
        $("add-text-label").textContent = "Paste the job description here";
        $("add-text").focus();
      }
    }
  });
});

function showNotice(message) {
  $("add-notice").textContent = message;
  $("add-notice").hidden = false;
}

// ---------- avatars ----------

const AVATAR_COLORS = ["#3B5BDB", "#8A5CF5", "#D6336C", "#E8590C", "#E59A1C", "#2F9E44", "#0C8599", "#495057"];

function initials(user) {
  const parts = (user.name || user.email || "?").split(/[\s@]+/).filter(Boolean);
  return ((parts[0]?.[0] || "") + (parts.length > 1 && user.name ? parts.at(-1)[0] : "")).toUpperCase() || "?";
}

function paintAvatar(el, user) {
  el.style.background = user.avatar ? "none" : user.avatar_color || "";
  el.replaceChildren(user.avatar ? h("img", { src: user.avatar, alt: "" }) : initials(user));
}

// ---------- popover menus ----------

let openMenuState = null;

function closeMenu() {
  if (!openMenuState) return;
  openMenuState.menu.remove();
  openMenuState.anchor.setAttribute("aria-expanded", "false");
  document.removeEventListener("pointerdown", openMenuState.outside, true);
  openMenuState = null;
}

function openMenu(anchor, content, { place = "below", align = "start" } = {}) {
  if (openMenuState?.anchor === anchor) { closeMenu(); return; }
  closeMenu();
  const menu = h("div", { class: `menu ${place}`, role: "menu" }, content);
  document.body.append(menu);
  const r = anchor.getBoundingClientRect();
  const w = menu.offsetWidth;
  const left = align === "end" ? r.right - w : r.left;
  menu.style.left = `${Math.max(8, Math.min(left, innerWidth - w - 8))}px`;
  if (place === "above") menu.style.bottom = `${innerHeight - r.top + 8}px`;
  else menu.style.top = `${r.bottom + 6}px`;
  const outside = (e) => { if (!menu.contains(e.target) && !anchor.contains(e.target)) closeMenu(); };
  document.addEventListener("pointerdown", outside, true);
  anchor.setAttribute("aria-expanded", "true");
  openMenuState = { menu, anchor, outside };
  menu.addEventListener("keydown", (e) => {
    const items = [...menu.querySelectorAll(".menu-item")];
    const i = items.indexOf(document.activeElement);
    if (e.key === "ArrowDown") { e.preventDefault(); items[(i + 1) % items.length]?.focus(); }
    if (e.key === "ArrowUp") { e.preventDefault(); items[(i - 1 + items.length) % items.length]?.focus(); }
    if (e.key === "Tab") closeMenu();
  });
  menu.querySelector(".menu-item")?.focus({ preventScroll: true });
}

function menuItem(iconName, label, action, extra = null, cls = "") {
  return h("button", { class: `menu-item ${cls}`, type: "button", role: "menuitem", onclick: () => { closeMenu(); action(); } },
    icon(iconName), h("span", { class: "grow" }, label), extra);
}

// ---------- theme ----------

const THEMES = [["system", "System", "monitor"], ["light", "Light", "sun"], ["dark", "Dark", "moon"]];

function currentTheme() {
  try { return localStorage.getItem("offerline-theme") || "system"; } catch { return "system"; }
}

function setTheme(theme) {
  try { localStorage.setItem("offerline-theme", theme); } catch { /* only lasts this visit */ }
  if (theme === "system") delete document.documentElement.dataset.theme;
  else document.documentElement.dataset.theme = theme;
  renderThemePicker();
}

function themeButtons(onPick) {
  const now = currentTheme();
  return THEMES.map(([key, label, iconName]) => h("button", {
    type: "button", role: "radio", "aria-checked": String(now === key), class: now === key ? "on" : "",
    title: label, "aria-label": label, onclick: (e) => { e.stopPropagation(); setTheme(key); onPick?.(); },
  }, icon(iconName), h("span", {}, label)));
}

function renderThemePicker() {
  $("theme-picker").replaceChildren(...themeButtons());
}

// ---------- the account menu ----------

function openAccountMenu() {
  const { user, usage } = state.status;
  const stats = state.stats || {};
  const isPro = usage.plan === "pro";
  const themeRow = h("div", { class: "menu-theme" }, h("span", { class: "grow" }, "Theme"),
    h("div", { class: "segmented mini", role: "radiogroup", "aria-label": "Theme" }, themeButtons(() => {
      for (const [i, b] of [...themeRow.querySelectorAll("button")].entries()) {
        const on = THEMES[i][0] === currentTheme();
        b.classList.toggle("on", on);
        b.setAttribute("aria-checked", String(on));
      }
    })));
  const head = h("div", { class: "menu-head" },
    (() => { const a = h("span", { class: "avatar lg" }); paintAvatar(a, user); return a; })(),
    h("div", { class: "menu-id" },
      h("b", {}, user.name || firstName(user)),
      h("span", {}, user.email),
      h("span", { class: `plan-badge ${isPro ? "pro" : ""}` }, isPro ? "Pro" : "Free plan"),
    ),
  );
  const week = h("div", { class: "menu-week" },
    h("div", {}, h("b", {}, stats.applied_this_week ?? 0), h("span", {}, "applied this week")),
    h("div", {}, h("b", {}, state.jobs.filter((j) => j.status === "interview").length), h("span", {}, "interviewing")),
    h("div", {}, h("b", {}, stats.follow_ups_due ?? 0), h("span", {}, "follow-ups due")),
  );
  openMenu($("me-button"), [
    head,
    week,
    h("div", { class: "menu-sep" }),
    menuItem("user", "Profile", () => showView("profile")),
    menuItem("file", "My CV", () => showView("cv"), state.status.has_resume ? null : h("span", { class: "nav-dot" })),
    menuItem("camera", "Change picture", openAvatarDialog),
    menuItem("gear", "Settings", () => showView("settings")),
    h("div", { class: "menu-sep" }),
    themeRow,
    menuItem("keyboard", "Keyboard shortcuts", () => $("keys-dialog").showModal(), h("kbd", {}, "?")),
    isPro ? null : menuItem("spark", "Upgrade to Pro", upgrade, h("span", { class: "price-tag" }, "$12/mo"), "upgrade"),
    h("div", { class: "menu-sep" }),
    menuItem("logout", "Sign out", signOut),
  ], { place: matchMedia("(max-width: 860px)").matches ? "below" : "above", align: matchMedia("(max-width: 860px)").matches ? "end" : "start" });
}

$("me-button").addEventListener("click", openAccountMenu);

// ---------- change picture ----------

function openAvatarDialog() {
  renderAvatarStudio();
  $("avatar-dialog").showModal();
}

function renderAvatarStudio() {
  const user = state.status.user;
  paintAvatar($("avatar-preview"), user);
  $("avatar-remove").hidden = !user.avatar;
  const current = user.avatar ? null : user.avatar_color || AVATAR_COLORS[0];
  $("swatches").replaceChildren(...AVATAR_COLORS.map((color) => h("button", {
    type: "button", role: "radio", class: `swatch ${color === current ? "on" : ""}`, style: `--sw: ${color}`,
    "aria-checked": String(color === current), "aria-label": `Color ${color}`,
    // Picking a color means "use my initials", so it also clears the photo.
    onclick: () => saveAvatar({ avatar_color: color, avatar: "" }, "Color saved"),
  })));
}

async function saveAvatar(changes, message) {
  try {
    state.profile = await api("PUT", "/api/profile", changes);
    state.status = await api("GET", "/api/status");
    renderSidebar();
    renderAvatarStudio();
    if (state.view === "profile") renderHero();
    toast(message);
  } catch (e) {
    toast(e.message, true);
  }
}

function shrinkImage(file, size = 256) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => {
      // Crop to a centered square, then scale down so the saved picture stays small.
      const side = Math.min(img.width, img.height);
      const canvas = Object.assign(document.createElement("canvas"), { width: size, height: size });
      canvas.getContext("2d").drawImage(img, (img.width - side) / 2, (img.height - side) / 2, side, side, 0, 0, size, size);
      URL.revokeObjectURL(img.src);
      resolve(canvas.toDataURL("image/jpeg", 0.86));
    };
    img.onerror = () => reject(new Error("That image couldn't be opened. Try a JPG or PNG."));
    img.src = URL.createObjectURL(file);
  });
}

$("avatar-file").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  e.target.value = "";
  if (!file) return;
  if (file.size > 15_000_000) { toast("That photo is too large. Pick one under 15 MB.", true); return; }
  try {
    await saveAvatar({ avatar: await shrinkImage(file) }, "Picture saved");
  } catch (err) {
    toast(err.message, true);
  }
});
$("avatar-remove").addEventListener("click", () => saveAvatar({ avatar: "" }, "Picture removed"));
$("close-avatar").addEventListener("click", () => $("avatar-dialog").close());
$("avatar-edit").addEventListener("click", openAvatarDialog);
$("close-keys").addEventListener("click", () => $("keys-dialog").close());

// ---------- shared loading for the account pages ----------

async function loadAccountData() {
  [state.profile, state.status, state.account] = await Promise.all([
    api("GET", "/api/profile"), api("GET", "/api/status"), api("GET", "/api/auth/me"),
  ]);
}

async function loadPage(render) {
  try {
    await loadAccountData();
  } catch (e) {
    toast(e.message, true);
    return;
  }
  render();
}

async function afterProfileChange(message) {
  state.status = await api("GET", "/api/status");
  renderSidebar();
  renderHeader();
  toast(message);
}

// ---------- Job Sources page ----------
// A real search across job sources (results show here), plus job sites ranked for that search.

const sources = { cat: "all", market: "all", favorites: [], filled: false, mode: "both", place: null,
  result: null, shown: 20, sourceFilter: null, saved: new Set(), lastQuery: "" };

async function loadSources() {
  try {
    state.profile = await api("GET", "/api/profile");
  } catch (e) {
    toast(e.message, true);
    return;
  }
  sources.favorites = state.profile.favorite_sites || [];
  // The search starts from what the person told us about themselves.
  if (!sources.filled) {
    $("ss-q").value = state.profile.headline || "";
    const home = [state.profile.city, state.profile.state].filter(Boolean).join(", ");
    $("ss-l").value = home;
    sources.place = home ? { label: home } : null;
    $("ss-l-clear").hidden = !home;
    sources.filled = true;
  }
  for (const job of state.jobs) if (job.url) sources.saved.add(job.url);
  renderSourceFilters();
  renderSources();
}

// ----- where: suggestions as you type -----

let suggestTimer, suggestions = [], activeSuggestion = -1;
const whereInput = $("ss-l");

whereInput.addEventListener("input", () => {
  sources.place = whereInput.value.trim() ? { label: whereInput.value.trim() } : null;
  $("ss-l-clear").hidden = !whereInput.value;
  clearTimeout(suggestTimer);
  suggestTimer = setTimeout(loadSuggestions, 120);
});

async function loadSuggestions() {
  const text = whereInput.value.trim();
  if (text.length < 2) { hideSuggestions(); return; }
  try {
    suggestions = await api("GET", `/api/places?q=${encodeURIComponent(text)}`);
  } catch {
    suggestions = [];
  }
  activeSuggestion = -1;
  renderSuggestions();
}

function renderSuggestions() {
  const list = $("ss-suggest");
  if (!suggestions.length) { hideSuggestions(); return; }
  list.replaceChildren(...suggestions.map((p, i) => h("li", {
    role: "option", id: `ss-opt-${i}`, class: i === activeSuggestion ? "on" : "", "aria-selected": String(i === activeSuggestion),
    onmousedown: (e) => { e.preventDefault(); pickPlace(p); },
  }, icon(p.kind === "zip" ? "pin" : p.kind === "state" ? "flag" : "pin"), h("span", {}, p.label), h("span", { class: "kind" }, p.kind === "zip" ? "ZIP" : p.kind === "state" ? "State" : "City"))));
  list.hidden = false;
  whereInput.setAttribute("aria-expanded", "true");
  whereInput.setAttribute("aria-activedescendant", activeSuggestion >= 0 ? `ss-opt-${activeSuggestion}` : "");
}

function hideSuggestions() {
  $("ss-suggest").hidden = true;
  whereInput.setAttribute("aria-expanded", "false");
  whereInput.removeAttribute("aria-activedescendant");
}

function pickPlace(place) {
  whereInput.value = place.label;
  sources.place = place;
  $("ss-l-clear").hidden = false;
  hideSuggestions();
  renderSources();
}

whereInput.addEventListener("keydown", (e) => {
  if ($("ss-suggest").hidden) return;
  if (e.key === "ArrowDown") { e.preventDefault(); activeSuggestion = (activeSuggestion + 1) % suggestions.length; renderSuggestions(); }
  else if (e.key === "ArrowUp") { e.preventDefault(); activeSuggestion = (activeSuggestion - 1 + suggestions.length) % suggestions.length; renderSuggestions(); }
  else if (e.key === "Enter" && activeSuggestion >= 0) { e.preventDefault(); pickPlace(suggestions[activeSuggestion]); }
  else if (e.key === "Escape") { e.stopPropagation(); hideSuggestions(); }
});
whereInput.addEventListener("blur", () => setTimeout(hideSuggestions, 100));
$("ss-l-clear").addEventListener("click", () => { whereInput.value = ""; sources.place = null; $("ss-l-clear").hidden = true; whereInput.focus(); renderSources(); });

// ----- what kind of job: near, remote or both -----

for (const b of document.querySelectorAll("#ss-mode button")) {
  b.addEventListener("click", () => {
    sources.mode = b.dataset.mode;
    for (const other of document.querySelectorAll("#ss-mode button")) {
      other.classList.toggle("on", other === b);
      other.setAttribute("aria-checked", String(other === b));
    }
    const remote = sources.mode === "remote";
    $("ss-where").classList.toggle("off", remote);
    $("ss-radius").disabled = remote;
    renderSources();
  });
}

// ----- searching -----

$("source-search").addEventListener("submit", async (e) => {
  e.preventDefault();
  hideSuggestions();
  const q = $("ss-q").value.trim();
  const place = whereInput.value.trim();
  if (!q && sources.mode !== "near") { toast("Type a job title or a few keywords to search.", true); $("ss-q").focus(); return; }
  if (sources.mode === "near" && !place) { toast("Pick a city, state or ZIP code to search near.", true); whereInput.focus(); return; }
  const params = new URLSearchParams({ q, place: sources.mode === "remote" ? "" : place, radius: $("ss-radius").value, mode: sources.mode });
  $("results").hidden = false;
  $("results-title").textContent = "Searching…";
  $("results-sub").textContent = "Checking job sources. This takes a few seconds.";
  $("r-sources").replaceChildren();
  $("r-notice").replaceChildren();
  $("r-list").replaceChildren(...Array.from({ length: 4 }, () => h("div", { class: "result-card skeleton" }, h("i"), h("i"), h("i"))));
  $("r-more").hidden = true;
  await busy($("ss-go"), "Searching…", async () => {
    try {
      sources.result = await api("GET", `/api/search/jobs?${params}`);
      sources.lastQuery = q;
      sources.shown = 20;
      sources.sourceFilter = null;
      renderResults();
      renderSources();
    } catch (err) {
      $("results-title").textContent = "The search didn't work";
      $("results-sub").textContent = err.message;
      $("r-list").replaceChildren();
    }
  });
});

const DAY = 86400000;

function visibleResults() {
  const r = sources.result;
  const days = Number($("r-days").value);
  const sort = $("r-sort").value;
  let list = r.jobs.filter((j) =>
    (!sources.sourceFilter || j.source === sources.sourceFilter) &&
    (!days || (j.posted && Date.now() - new Date(j.posted) <= days * DAY)));
  const byDate = (a, b) => (b.posted || "").localeCompare(a.posted || "");
  if (sort === "new") list = [...list].sort(byDate);
  else if (sort === "near") list = [...list].sort((a, b) => (a.distance ?? (a.remote ? 9e4 : 9e5)) - (b.distance ?? (b.remote ? 9e4 : 9e5)) || byDate(a, b));
  // Pay the employer actually listed comes before guessed pay.
  else if (sort === "pay") list = [...list].sort((a, b) => (!!a.salary_estimate - !!b.salary_estimate) || (b.salary_year ?? -1) - (a.salary_year ?? -1) || byDate(a, b));
  return list;
}

function renderResults() {
  const r = sources.result;
  if (!r) return;
  const list = visibleResults();
  const where = sources.mode === "remote" ? "remote" : whereInput.value.trim() ? `near ${whereInput.value.trim()}` : "";
  $("results-title").textContent = `${list.length.toLocaleString()} job${list.length === 1 ? "" : "s"}${sources.lastQuery ? ` for “${sources.lastQuery}”` : ""}`;
  $("results-sub").textContent = [where, sources.mode !== "remote" && whereInput.value.trim() ? `within ${$("ss-radius").value} miles` : "",
    sources.mode === "both" ? "plus remote jobs" : ""].filter(Boolean).join(" · ");

  $("r-sources").replaceChildren(
    h("button", { type: "button", class: `src-pill ${!sources.sourceFilter ? "on" : ""}`, onclick: () => { sources.sourceFilter = null; sources.shown = 20; renderResults(); } }, "All sources"),
    ...r.sources.map((s) => ({ ...s, count: r.jobs.filter((j) => j.source === s.id).length })).map((s) => h("button", {
      type: "button", disabled: !s.ok || !s.count,
      class: `src-pill ${sources.sourceFilter === s.id ? "on" : ""} ${s.ok ? "" : "off"}`,
      title: s.needs_key ? `${s.name} isn't set up yet` : s.ok ? "" : `${s.name} didn't answer this time`,
      onclick: () => { sources.sourceFilter = s.id; sources.shown = 20; renderResults(); },
    }, s.name, h("span", {}, s.needs_key ? "not set up" : s.ok ? s.count : "no answer"))),
  );

  const notice = [];
  if (!r.local_ready && sources.mode !== "remote") {
    notice.push(h("div", { class: "callout local-off" },
      h("b", {}, "Local job results aren't switched on yet"),
      h("p", { class: "muted" }, sources.mode === "near"
        ? "Jobs near a city come from Adzuna and USAJOBS, which need free setup keys. Until then, try Remote only, or use the job sites below: they open with this search filled in."
        : "Showing remote jobs for now. Jobs near a city come from Adzuna and USAJOBS, which need free setup keys."),
    ));
  }
  $("r-notice").replaceChildren(...notice);

  if (!list.length) {
    $("r-list").replaceChildren(h("div", { class: "empty-state" }, icon("search"),
      h("h2", {}, "No jobs found"),
      h("p", { class: "muted" }, r.jobs.length ? "Try a longer time range or another source." : "Try fewer or broader keywords, a bigger distance, or the job sites below.")));
    $("r-more").hidden = true;
    return;
  }
  $("r-list").replaceChildren(...list.slice(0, sources.shown).map(resultCard));
  $("r-more").hidden = list.length <= sources.shown;
  $("r-more").textContent = `Show more jobs (${(list.length - sources.shown).toLocaleString()} more)`;
}

function postedAgo(iso) {
  if (!iso) return "";
  const days = Math.floor((Date.now() - new Date(iso)) / DAY);
  return days <= 0 ? "Today" : days === 1 ? "Yesterday" : days < 30 ? `${days} days ago` : days < 60 ? "A month ago" : `${Math.floor(days / 30)} months ago`;
}

function resultCard(job) {
  const add = h("button", { class: "btn small primary", type: "button" }, icon("plus"), "Add to board");
  const markSaved = () => {
    add.className = "btn small ghost done";
    add.disabled = true;
    add.replaceChildren(icon("check"), "On your board");
  };
  if (sources.saved.has(job.url)) markSaved();
  add.addEventListener("click", async () => {
    const added = await busy(add, "Adding…", async () => {
      try {
        await api("POST", "/api/search/save", {
          title: job.title, company: job.company, location: job.location, salary: job.salary_estimate ? "" : job.salary,
          url: job.url, snippet: job.snippet, remote: job.remote, source_name: job.source_name,
        });
        await refresh();
        toast("Added to your board. Open it there to check your fit.");
        return true;
      } catch (e) {
        if (e.status === 409) return true;
        toast(e.message, true);
        return false;
      }
    });
    if (added) {
      sources.saved.add(job.url);
      markSaved();
    }
  });
  return h("article", { class: "result-card" },
    h("div", { class: "result-top" },
      companyMark(job.company || job.title),
      h("div", { class: "result-titles" },
        h("a", { class: "result-title", href: job.url, target: "_blank", rel: "noopener noreferrer" }, job.title),
        h("span", {}, job.company || "Company not listed"),
      ),
      job.posted ? h("span", { class: `posted ${Date.now() - new Date(job.posted) < 3 * DAY ? "fresh" : ""}` }, postedAgo(job.posted)) : null,
    ),
    h("div", { class: "chips" },
      job.location ? h("span", { class: "chip" }, icon(job.remote ? "home" : "pin"), job.location) : null,
      job.distance != null ? h("span", { class: "chip distance" }, `${job.distance < 1 ? "<1" : Math.round(job.distance)} mi away`) : null,
      job.salary_estimate
        ? h("span", { class: "chip pay est", title: `${job.source_name} estimated this pay; the posting doesn't list it.` }, `≈ ${job.salary} · estimate`)
        : job.salary ? h("span", { class: "chip pay" }, icon("pay"), job.salary) : null,
    ),
    job.snippet ? h("p", { class: "result-snippet" }, job.snippet) : null,
    h("div", { class: "result-actions" },
      h("span", { class: "via" }, `via ${job.source_name}`),
      h("a", { class: "btn ghost small", href: job.url, target: "_blank", rel: "noopener noreferrer" }, "View posting", icon("external")),
      add,
    ),
  );
}

$("r-sort").addEventListener("change", () => { sources.shown = 20; renderResults(); });
$("r-days").addEventListener("change", () => { sources.shown = 20; renderResults(); });
$("r-more").addEventListener("click", () => { sources.shown += 20; renderResults(); });

// ----- job sites, ranked for the search -----

// Words in a search that point to a kind of job site.
const SEARCH_HINTS = [
  [/nurs|\brn\b|lpn|cna|medic|health|clinic|hospital|pharm|therap|dental|caregiver|patient/, "healthcare"],
  [/develop|engineer|software|program|\bit\b|data|network|cyber|devops|cloud|tech|helpdesk|help desk|sysadmin|analyst/, "tech"],
  [/teach|school|tutor|professor|instructor|educat|librar/, "education"],
  [/cashier|retail|warehouse|driver|delivery|stock|sales associate|forklift|janitor|cleaner|security guard/, "hourly"],
  [/cook|chef|server|barista|bartend|hotel|restaurant|host|housekeep|front desk/, "hospitality"],
  [/federal|government|county|city of|state of|public sector|postal/, "government"],
  [/clearance|secret|ts\/sci|veteran|military|defense/, "veterans"],
  [/intern|graduate|entry|student|trainee|junior|apprentice/, "entry"],
  [/freelanc|contract|gig|part.?time|side/, "freelance"],
  [/nonprofit|non-profit|ngo|charity|social work|community/, "nonprofit"],
  [/startup|founding|seed/, "startups"],
];

function searchCategories() {
  const q = $("ss-q").value.toLowerCase();
  return SEARCH_HINTS.filter(([re]) => re.test(q)).map(([, cat]) => cat);
}

// What the job is matters most; remote-friendly sites get a smaller lift when searching remote jobs.
// Specialist sites that match beat general boards, and US sites lead unless another region is picked.
function siteScore(site, cats) {
  const matches = site.cats.filter((c) => cats.includes(c)).length;
  return (sources.favorites.includes(site.id) ? 100 : 0) +
    matches * 10 +
    (matches && site.cats.length <= 2 ? 5 : 0) +
    (sources.market === "all" ? (site.markets.includes("us") ? 5 : site.markets.includes("global") ? 0 : -8) : 0) +
    (sources.mode === "remote" && site.cats.includes("remote") ? 4 : 0) +
    (site.cats.includes("general") ? 3 : 0) + (site.search ? 1 : 0);
}

function renderSourceFilters() {
  $("src-cats").replaceChildren(...SITE_CATEGORIES.map(([key, label]) => h("button", {
    type: "button", role: "radio", class: `chip-choice ${sources.cat === key ? "on" : ""}`, "aria-checked": String(sources.cat === key),
    onclick: () => { sources.cat = key; renderSourceFilters(); renderSources(); },
  }, key === "favorites" ? [icon("star"), label] : label, key === "favorites" && sources.favorites.length ? h("span", { class: "chip-count" }, sources.favorites.length) : null)));
  $("src-markets").replaceChildren(...SITE_MARKETS.map(([key, label]) => h("button", {
    type: "button", role: "radio", class: sources.market === key ? "on" : "", "aria-checked": String(sources.market === key),
    onclick: () => { sources.market = key; renderSourceFilters(); renderSources(); },
  }, label)));
}

function siteLink(site) {
  if (!site.search) return site.url;
  const remote = sources.mode === "remote";
  const q = [$("ss-q").value.trim(), remote && !site.cats.includes("remote") ? "remote" : ""].filter(Boolean).join(" ");
  const l = remote ? "" : whereInput.value.trim();
  const link = site.search.replace("{q}", encodeURIComponent(q)).replace("{l}", encodeURIComponent(l)).replace("{r}", $("ss-radius").value);
  // Without a search, send people to the site's own search page rather than an empty results page.
  return q || l ? link : site.url || new URL(link).origin + new URL(link).pathname;
}

function renderSources() {
  const cats = searchCategories();
  const q = $("ss-q").value.trim();
  const list = JOB_SITES.filter((s) =>
    (sources.cat === "all" || (sources.cat === "favorites" ? sources.favorites.includes(s.id) : s.cats.includes(sources.cat))) &&
    (sources.market === "all" || s.markets.includes(sources.market)) &&
    (sources.mode !== "remote" || s.cats.includes("remote") || s.search))
    .map((s) => ({ site: s, score: siteScore(s, cats) }))
    .sort((a, b) => b.score - a.score)
    .map(({ site }) => site);
  $("sites-title").textContent = q && cats.length ? `Best sites for “${q}”` : "Job sites to explore";
  $("sites-sub").textContent = q
    ? "Sites marked ⚡ open with your search already filled in."
    : "Big boards, niche sites and government jobs, all in one place.";
  $("src-count").textContent = `${list.length} site${list.length === 1 ? "" : "s"}`;
  if (!list.length) {
    $("source-grid").replaceChildren(h("div", { class: "empty-state" }, icon("star"),
      h("h2", {}, sources.cat === "favorites" ? "No favorites yet" : "No sites match"),
      h("p", { class: "muted" }, sources.cat === "favorites" ? "Tap the star on any site to keep it here." : "Try another filter.")));
    return;
  }
  $("source-grid").replaceChildren(...list.map((site) => siteCard(site, site.cats.some((c) => cats.includes(c)))));
}

function siteCard(site, matched = false) {
  const fav = sources.favorites.includes(site.id);
  const marketNames = site.markets.map((m) => SITE_MARKETS.find(([k]) => k === m)[1]).join(" · ");
  const filled = site.search && ($("ss-q").value.trim() || whereInput.value.trim());
  return h("article", { class: `site-card ${fav ? "fav" : ""} ${matched ? "match" : ""}` },
    h("div", { class: "site-top" },
      h("span", { class: "site-logo", style: `background: ${site.color}; color: ${site.ink || "#fff"}`, "aria-hidden": "true" }, site.name.charAt(0)),
      h("div", { class: "site-name" }, h("b", {}, site.name), h("span", {}, marketNames)),
      h("button", {
        class: `star-btn ${fav ? "on" : ""}`, type: "button", "aria-pressed": String(fav),
        "aria-label": fav ? `Remove ${site.name} from favorites` : `Add ${site.name} to favorites`,
        onclick: () => toggleFavorite(site.id),
      }, icon("star")),
    ),
    h("p", { class: "site-about" }, site.about),
    h("div", { class: "site-tags" },
      matched ? h("span", { class: "tag match" }, "Good fit for your search") : null,
      site.search ? h("span", { class: "tag ready" }, "⚡ Search ready") : null,
      site.paid ? h("span", { class: "tag paid" }, "Paid") : null,
      site.paste ? h("span", { class: "tag warn", title: "This site blocks apps from reading its job pages, so paste the job description when you add a job." }, "Paste job text to add") : null,
    ),
    h("a", { class: "btn ghost site-go", href: siteLink(site), target: "_blank", rel: "noopener noreferrer" },
      filled ? `Search ${site.name}` : `Open ${site.name}`, icon("external")),
  );
}

async function toggleFavorite(id) {
  const next = sources.favorites.includes(id) ? sources.favorites.filter((f) => f !== id) : [...sources.favorites, id];
  sources.favorites = next;
  renderSourceFilters();
  renderSources();
  try {
    state.profile = await api("PUT", "/api/profile", { favorite_sites: next });
  } catch (e) {
    toast(e.message, true);
  }
}

// Site links follow the search box as the person types.
let sitesTimer;
$("ss-q").addEventListener("input", () => { clearTimeout(sitesTimer); sitesTimer = setTimeout(renderSources, 200); });
$("ss-radius").addEventListener("change", renderSources);

// ---------- My CV page ----------

async function loadCvs() {
  try {
    [state.resumes, state.status] = await Promise.all([api("GET", "/api/resumes"), api("GET", "/api/status")]);
  } catch (e) {
    toast(e.message, true);
    return;
  }
  renderCvs();
}

function renderCvs() {
  const list = state.resumes;
  $("dz-title").textContent = list.length ? "Drop another CV here, or click to upload" : "Drop your CV here, or click to upload";
  $("dropzone").classList.toggle("big", !list.length);
  $("cv-list").replaceChildren(...list.map(cvCard));
  $("nav-cv-dot").hidden = state.status.has_resume;
}

function fileKind(resume) {
  const ext = (resume.filename.split(".").pop() || "").toLowerCase();
  return resume.filename && ["pdf", "docx", "txt", "md"].includes(ext) ? (ext === "md" ? "txt" : ext) : "text";
}

function cvCard(resume) {
  const words = (resume.text.match(/\S+/g) || []).length;
  const kind = fileKind(resume);
  const pick = h("button", {
    class: "main-pick", type: "button", role: "radio", "aria-checked": String(resume.is_main),
    "aria-label": resume.is_main ? `${resume.name} is your main CV` : `Make ${resume.name} your main CV`,
    title: resume.is_main ? "Your main CV" : "Make this your main CV",
    onclick: () => !resume.is_main && makeMainCv(resume),
  }, icon("check"));
  const more = h("button", { class: "icon-btn", type: "button", "aria-label": `More for ${resume.name}`, "aria-haspopup": "menu", "aria-expanded": "false" }, icon("dots"));
  more.addEventListener("click", () => openMenu(more, [
    resume.is_main ? null : menuItem("star", "Make main CV", () => makeMainCv(resume)),
    h("div", { class: "menu-sep" }),
    menuItem("pdf", "Download as PDF", () => downloadUrl(`/api/resumes/${resume.id}/pdf`)),
    resume.file_size && kind !== "pdf"
      ? menuItem(kind === "docx" ? "word" : "text", `Download original (.${kind})`, () => downloadUrl(`/api/resumes/${resume.id}/file`))
      : null,
    h("div", { class: "menu-sep" }),
    menuItem("trash", "Delete CV", () => deleteCv(resume), null, "danger"),
  ], { align: "end" }));

  return h("article", { class: `cv-card ${resume.is_main ? "main" : ""}` },
    pick,
    h("span", { class: `file-badge ${kind}` }, kind === "text" ? "TXT" : kind.toUpperCase()),
    h("div", { class: "cv-info" },
      h("div", { class: "cv-title" },
        h("b", {}, resume.name),
        resume.is_main ? h("span", { class: "main-tag" }, icon("star"), "Main CV") : null,
      ),
      h("span", { class: "muted small" },
        [resume.filename || "Pasted text", `${words.toLocaleString()} words`, `updated ${new Date(resume.updated_at).toLocaleDateString()}`].join(" · ")),
      resume.is_main ? h("div", { class: "cv-health" }, cvChecks(resume.text)) : null,
    ),
    h("div", { class: "cv-actions" },
      resume.is_main ? null : h("button", { class: "btn ghost small", type: "button", onclick: () => makeMainCv(resume) }, "Make main"),
      more,
    ),
  );
}

// Quick checks people can act on, so the AI has what it needs.
function cvChecks(text) {
  const words = (text.match(/\S+/g) || []).length;
  const checks = [
    [/@|\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}/.test(text), "Contact details"],
    [/experience|employment|work history|worked|manager|assistant|associate|\b(19|20)\d{2}\b/i.test(text), "Work history"],
    [/education|degree|diploma|school|university|college|certif|licen/i.test(text), "Education or certificates"],
    [/skills?|proficien|fluent|languages?/i.test(text), "Skills"],
    [words >= 150 && words <= 1500, words < 150 ? "Looks short" : words > 1500 ? "Very long" : "Good length"],
  ];
  return checks.map(([ok, label]) => h("span", { class: `check ${ok ? "ok" : "warn"}` }, icon(ok ? "check" : "alert"), label));
}

async function cvChanged(list, message) {
  state.resumes = list;
  state.status = await api("GET", "/api/status");
  renderCvs();
  renderSidebar();
  renderSetup();
  toast(message);
}

async function makeMainCv(resume) {
  try {
    await cvChanged(await api("POST", `/api/resumes/${resume.id}/main`), `"${resume.name}" is now your main CV`);
  } catch (e) { toast(e.message, true); }
}

async function deleteCv(resume) {
  const others = state.resumes.length - 1;
  const ok = await ask({
    title: `Delete "${resume.name}"?`,
    message: resume.is_main && others
      ? "This is your main CV. It's deleted for good, and your most recently updated CV becomes the main one."
      : resume.is_main ? "This is your only CV. Fit checks and cover letters won't work until you add another." : "This CV is deleted for good.",
    ok: "Delete CV",
    danger: true,
  });
  if (!ok) return;
  try {
    await cvChanged(await api("DELETE", `/api/resumes/${resume.id}`), "CV deleted");
  } catch (e) { toast(e.message, true); }
}

async function uploadCv(file) {
  const form = new FormData();
  form.append("file", file);
  const placeholder = h("article", { class: "cv-card loading" }, h("span", { class: "spinner" }), h("b", {}, `Reading ${file.name}…`));
  $("cv-list").append(placeholder);
  try {
    const list = await api("POST", "/api/resumes", form);
    await cvChanged(list, list.length === 1 ? "CV saved. It's your main CV." : "CV added");
  } catch (err) {
    placeholder.remove();
    toast(err.message, true);
  }
}

for (const id of ["cv-file", "cv-drop-file"]) {
  $(id).addEventListener("change", (e) => {
    const file = e.target.files[0];
    e.target.value = "";
    if (file) uploadCv(file);
  });
}

const dropzone = $("dropzone");
for (const type of ["dragenter", "dragover"]) dropzone.addEventListener(type, (e) => { e.preventDefault(); dropzone.classList.add("over"); });
for (const type of ["dragleave", "drop"]) dropzone.addEventListener(type, () => dropzone.classList.remove("over"));
dropzone.addEventListener("drop", (e) => {
  e.preventDefault();
  const file = e.dataTransfer.files[0];
  if (file) uploadCv(file);
});

// ---------- Profile page ----------

const PROFILE_FIELDS = ["name", "headline", "email", "phone", "city", "state", "linkedin", "clearance"];
const US_STATES = ["AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "PR", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY"];
const WORK_AUTH = [["", "Don't show"], ["citizen", "U.S. Citizen"], ["green_card", "Permanent Resident"], ["authorized", "Authorized to work in the U.S."]];
const WORK_AUTH_LINE = { citizen: "U.S. Citizen", green_card: "U.S. Permanent Resident", authorized: "Authorized to work in the U.S." };
const LETTER_FONTS = [["classic", "Classic", "Georgia, 'Times New Roman', serif"], ["modern", "Modern", "Calibri, Carlito, 'Segoe UI', sans-serif"], ["clean", "Clean", "Arial, Helvetica, sans-serif"]];
const ACCENTS = ["#3B5BDB", "#1A1A1A", "#0C8599", "#2F9E44", "#8A5CF5", "#C2255C", "#E8590C"];
const SIZES = [[10.5, "Small"], [11, "Normal"], [12, "Large"]];
const DESIGN_SWITCHES = ["show_header", "show_date", "show_headline", "show_extras", "show_rule"];

// What's on screen; saved only when the person clicks Save profile.
let draft = null;

$("p-state").replaceChildren(h("option", { value: "" }, "—"), ...US_STATES.map((s) => h("option", { value: s }, s)));

function renderProfile() {
  const p = state.profile;
  draft = {
    ...Object.fromEntries(PROFILE_FIELDS.map((f) => [f, p[f] || ""])),
    work_auth: p.work_auth || "",
    relocate: !!p.relocate,
    letter_style: { ...p.letter_style },
  };
  renderHero();
  for (const field of PROFILE_FIELDS) $(`p-${field}`).value = draft[field];
  $("p-relocate").checked = draft.relocate;
  for (const key of DESIGN_SWITCHES) $(`d-${key}`).checked = draft.letter_style[key];
  renderDesignControls();
  renderLetterhead();
  markDirty(false);
}

function renderHero() {
  const p = state.profile;
  const user = state.status.user;
  paintAvatar($("profile-avatar"), user);
  $("hero-name").textContent = p.name || user.name || firstName(user);
  $("hero-headline").textContent = p.headline || "Add a headline, like the job you're looking for";
  $("hero-headline").classList.toggle("placeholder", !p.headline);
  const total = state.jobs.length;
  const letters = state.letters.length;
  $("hero-badges").replaceChildren(
    h("span", { class: "hero-badge" }, icon("briefcase"), `${total} job${total === 1 ? "" : "s"}`),
    h("span", { class: "hero-badge" }, icon("mail"), `${letters} letter${letters === 1 ? "" : "s"}`),
    h("span", { class: `hero-badge ${state.status.has_resume ? "" : "warn"}` }, icon("file"), state.status.has_resume ? "CV added" : "No CV yet"),
    h("span", { class: `hero-badge ${state.status.usage.plan === "pro" ? "pro" : ""}` }, icon("spark"), state.status.usage.plan === "pro" ? "Pro" : "Free plan"),
  );
}

function radioButtons(options, current, onPick, cls = "") {
  return options.map(([value, label, extra]) => h("button", {
    type: "button", role: "radio", class: `${cls} ${value === current ? "on" : ""}`, "aria-checked": String(value === current),
    style: extra || null, onclick: () => { onPick(value); markDirty(true); renderDesignControls(); renderLetterhead(); },
  }, label));
}

function renderDesignControls() {
  const st = draft.letter_style;
  $("p-work_auth").replaceChildren(...radioButtons(WORK_AUTH, draft.work_auth, (v) => (draft.work_auth = v), "chip-choice"));
  $("d-font").replaceChildren(...LETTER_FONTS.map(([value, label, family]) => h("button", {
    type: "button", role: "radio", class: `font-card ${st.font === value ? "on" : ""}`, "aria-checked": String(st.font === value),
    onclick: () => { st.font = value; markDirty(true); renderDesignControls(); renderLetterhead(); },
  }, h("span", { class: "font-sample", style: `font-family: ${family}` }, "Aa"), h("span", {}, label))));
  $("d-accent").replaceChildren(...ACCENTS.map((color) => h("button", {
    type: "button", role: "radio", class: `swatch ${st.accent.toUpperCase() === color.toUpperCase() ? "on" : ""}`, style: `--sw: ${color}`,
    "aria-checked": String(st.accent === color), "aria-label": `Accent ${color}`,
    onclick: () => { st.accent = color; markDirty(true); renderDesignControls(); renderLetterhead(); },
  })));
  $("d-layout").replaceChildren(...radioButtons([["left", "Left"], ["center", "Centered"]], st.layout, (v) => (st.layout = v)));
  $("d-size").replaceChildren(...radioButtons(SIZES, st.size, (v) => (st.size = v)));
}

function renderLetterhead() {
  const st = draft.letter_style;
  const place = [draft.city, draft.state].filter(Boolean).join(", ");
  const contact = [draft.email, draft.phone, place, draft.linkedin].filter(Boolean).join(" · ");
  const extras = [WORK_AUTH_LINE[draft.work_auth], draft.clearance && `${draft.clearance} clearance`, draft.relocate && "Open to relocation"].filter(Boolean).join(" · ");
  const family = LETTER_FONTS.find(([k]) => k === st.font)[2];
  const sheet = $("letterhead");
  sheet.style.setProperty("--lh-font", family);
  sheet.style.setProperty("--lh-accent", st.accent);
  sheet.style.setProperty("--lh-scale", st.size / 11);
  sheet.classList.toggle("center", st.layout === "center");
  // Header-only settings don't apply when there's no header, so they're dimmed.
  $("panel-design").classList.toggle("header-off", !st.show_header);
  for (const el of document.querySelectorAll("#panel-design .hdr-only input")) el.disabled = !st.show_header;
  const today = new Date().toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" });
  if (!st.show_header) {
    sheet.replaceChildren(...[
      st.show_date ? h("span", { class: "date" }, today) : null,
      h("span", {}, "Dear Hiring Manager,"),
      h("span", { class: "lines" }, h("i"), h("i"), h("i"), h("i", { class: "short" })),
      h("span", { class: "lines" }, h("i"), h("i"), h("i"), h("i", { class: "short" })),
      h("span", { class: "lines" }, h("i"), h("i", { class: "short" })),
    ].filter(Boolean));
    return;
  }
  sheet.replaceChildren(...[
    h("div", { class: "lh-top" },
      h("b", { class: draft.name ? "" : "ph" }, draft.name || "Your name"),
      st.show_headline && draft.headline ? h("span", { class: "lh-headline" }, draft.headline) : null,
      h("span", { class: contact ? "" : "ph" }, contact || "email · phone · city, state"),
      st.show_extras && extras ? h("span", {}, extras) : null,
    ),
    st.show_rule ? h("i", { class: "lh-rule" }) : h("span", { class: "lh-gap" }),
    st.show_date ? h("span", { class: "date" }, today) : null,
    h("span", {}, "Dear Hiring Manager,"),
    h("span", { class: "lines" }, h("i"), h("i"), h("i"), h("i", { class: "short" })),
    h("span", { class: "lines" }, h("i"), h("i"), h("i", { class: "short" })),
  ].filter(Boolean));
}

function markDirty(dirty) {
  $("save-bar").classList.toggle("dirty", dirty);
  $("save-state").textContent = dirty ? "Unsaved changes" : "All changes saved";
  $("profile-reset").hidden = !dirty;
}

for (const field of PROFILE_FIELDS) {
  $(`p-${field}`).addEventListener("input", () => { draft[field] = $(`p-${field}`).value.trim(); markDirty(true); renderLetterhead(); });
}
$("p-relocate").addEventListener("change", () => { draft.relocate = $("p-relocate").checked; markDirty(true); renderLetterhead(); });
for (const key of DESIGN_SWITCHES) {
  $(`d-${key}`).addEventListener("change", () => { draft.letter_style[key] = $(`d-${key}`).checked; markDirty(true); renderLetterhead(); });
}
$("profile-reset").addEventListener("click", renderProfile);

async function saveProfile(message = "Profile saved") {
  state.profile = await api("PUT", "/api/profile", draft);
  await afterProfileChange(message);
  renderProfile();
}

$("details-profile").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await saveProfile();
  } catch (err) {
    toast(err.message, true);
  }
});

$("preview-pdf").addEventListener("click", async () => {
  try {
    if ($("save-bar").classList.contains("dirty")) await saveProfile("Profile saved");
    window.open("/api/profile/sample.pdf", "_blank", "noopener");
  } catch (err) {
    toast(err.message, true);
  }
});

// ---------- Settings page ----------

function renderSettings() {
  const p = state.profile;
  const u = state.status.usage;
  // On the live site the plan can't be switched until payments exist.
  const canSwitch = state.status.plan_switch;
  for (const radio of document.querySelectorAll("input[name=plan]")) {
    radio.checked = radio.value === p.plan;
  }
  $("plan-note").textContent = canSwitch ? "A testing switch until payments are built." : "Pro is coming soon. You're on the Free plan for now.";
  $("cost-details").hidden = !canSwitch;

  const meter = (label, used, limit, note) => h("div", { class: "usage-meter" },
    h("div", { class: "row" }, h("b", {}, label), h("span", { class: "muted" }, `${used} of ${limit}`)),
    h("div", { class: "meter" }, h("i", { style: `width: ${Math.min(100, (100 * used) / limit)}%` })),
    h("span", { class: "muted small" }, note));
  $("usage-meters").replaceChildren(...(u.plan === "free"
    ? [meter("Cover letters", u.week_used.letter, u.week_limits.letter, `This week · resets ${u.resets}`),
       meter("Fit checks", u.week_used.fit, u.week_limits.fit, `This week · resets ${u.resets}`)]
    : [meter("AI actions", u.month_actions, u.month_cap, "This month · quick edits are free")]));
  $("usage-box").replaceChildren(...[
    `AI cost this month: $${u.month_cost_usd.toFixed(4)}`,
    ...u.average_cost.map((r) => `Average ${r.kind} on ${r.model}: $${r.avg_cost.toFixed(4)} (${r.calls} calls)`),
  ].map((line) => h("div", {}, line)));

  renderThemePicker();

  const account = state.account;
  $("acct-email").textContent = account.email;
  $("acct-method").textContent = account.google && account.has_password ? "Google, or email and password" : account.google ? "Google" : "Email and password";
  $("acct-password").textContent = account.has_password ? "••••••••••" : "Not set. You sign in with Google.";
  $("pw-toggle-form").textContent = account.has_password ? "Change" : "Add a password";
  $("current-pw-label").hidden = !account.has_password;
  closePasswordForm();
  $("delete-account").hidden = true;
}

function closePasswordForm() {
  $("password-form").reset();
  $("password-form").hidden = true;
  $("pw-toggle-form").hidden = false;
}

$("pw-toggle-form").addEventListener("click", () => {
  $("password-form").hidden = false;
  $("pw-toggle-form").hidden = true;
  (state.account.has_password ? $("pw-current") : $("pw-new")).focus();
});
$("pw-cancel").addEventListener("click", closePasswordForm);

for (const radio of document.querySelectorAll("input[name=plan]")) {
  radio.addEventListener("change", async () => {
    if (!state.status.plan_switch) {
      renderSettings();  // Puts the choice back.
      comingSoon(...PRO_SOON);
      return;
    }
    try {
      state.profile = await api("PUT", "/api/profile", { plan: radio.value });
      await afterProfileChange(radio.value === "pro" ? "Switched to Pro" : "Switched to Free");
      renderSettings();
    } catch (err) {
      toast(err.message, true);
    }
  });
}

$("password-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const newPassword = $("pw-new").value;
  if (newPassword.length < 8) { toast("Use a password with at least 8 characters.", true); return; }
  if (newPassword !== $("pw-again").value) { toast("The two new passwords don't match.", true); return; }
  try {
    await api("POST", "/api/auth/password", { current_password: $("pw-current").value, new_password: newPassword });
    state.account = await api("GET", "/api/auth/me");
    renderSettings();
    toast("Password saved. You've been signed out on other devices.");
  } catch (err) {
    toast(err.message, true);
  }
});

async function signOut() {
  try { await api("POST", "/api/auth/signout"); } catch { /* signing out anyway */ }
  location.href = "/signin";
}
$("sign-out").addEventListener("click", signOut);

$("delete-account-toggle").addEventListener("click", () => {
  $("delete-account").hidden = !$("delete-account").hidden;
  if (!$("delete-account").hidden) $("delete-confirm").focus();
});

$("delete-account-btn").addEventListener("click", async () => {
  const confirm = $("delete-confirm").value.trim();
  if (confirm.toLowerCase() !== state.account.email) { toast("Type your email address exactly to confirm.", true); return; }
  try {
    await api("POST", "/api/auth/delete", { confirm });
    location.href = "/signup";
  } catch (err) {
    toast(err.message, true);
  }
});

// ---------- keyboard shortcuts ----------

const GO_KEYS = { b: "board", l: "letters", j: "sources", c: "cv", p: "profile", s: "settings" };
let goPending = 0;

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && openMenuState) {
    const anchor = openMenuState.anchor;
    closeMenu();
    anchor.focus();
    return;
  }
  const typing = e.target.closest?.("input, textarea, select, [contenteditable]");
  if (typing || e.ctrlKey || e.metaKey || e.altKey || document.querySelector("dialog[open]")) return;
  const key = e.key.toLowerCase();
  if (goPending && Date.now() - goPending < 1200 && GO_KEYS[key]) {
    goPending = 0;
    closeJob();
    showView(GO_KEYS[key]);
    return;
  }
  goPending = key === "g" ? Date.now() : 0;
  if (key === "n") { e.preventDefault(); openAdd(); }
  else if (e.key === "/") { e.preventDefault(); if (state.view !== "board") showView("board"); $("search").focus(); }
  else if (e.key === "?") $("keys-dialog").showModal();
});

// ---------- start ----------

addEventListener("resize", closeMenu);
// ---------- first-time setup ----------
// New accounts walk through the Profile panels one at a time. The panels are moved into the
// setup window while it's open and put back afterwards, so both places share one form.

const SETUP_STEPS = [
  { key: "welcome", label: "Welcome", title: (n) => `Welcome to Offerline, ${n}!`, lede: "Let's set up your profile so every cover letter is ready to send. It takes about two minutes." },
  { key: "details", label: "Your details", panel: "panel-details", title: () => "Your details", lede: "These go at the top of your cover letters, so employers know how to reach you." },
  { key: "eligibility", label: "Work eligibility", panel: "panel-eligibility", title: () => "Work eligibility", lede: "Optional. Some employers screen for this first. Pick \"Don't show\" if you'd rather not say." },
  { key: "design", label: "Letter design", panel: "panel-design", preview: true, title: () => "Design your letters", lede: "Pick how your downloaded letters look. You'll see a preview on the right." },
  { key: "cv", label: "Your CV", title: () => "Add your CV", lede: "Offerline compares it with each job to score your fit and write your letters. You can add more CVs later." },
];
let setupStep = 0;
const panelHomes = new Map();

function moveIntoSetup(id, target) {
  const el = $(id);
  if (!panelHomes.has(el)) panelHomes.set(el, { parent: el.parentNode, next: el.nextSibling });
  target.append(el);
}

function putPanelsBack() {
  for (const [el, home] of panelHomes) home.parent.insertBefore(el, home.next);
  panelHomes.clear();
}

async function maybeStartSetup() {
  if (state.status.user.onboarded) return;
  try { if (sessionStorage.getItem("offerline-setup-later")) return; } catch { /* show it */ }
  await loadAccountData();
  state.resumes = await api("GET", "/api/resumes");
  renderProfile();
  setupStep = 0;
  renderSetupStep();
  $("setup-dialog").showModal();
}

function renderSetupStep() {
  putPanelsBack();
  const step = SETUP_STEPS[setupStep];
  const last = setupStep === SETUP_STEPS.length - 1;
  $("setup-steps").replaceChildren(...SETUP_STEPS.map((s, i) => h("li", { class: i < setupStep ? "done" : i === setupStep ? "on" : "" },
    h("span", { class: "num" }, i < setupStep ? icon("check") : i + 1), s.label)));
  $("setup-bar").style.width = `${(100 * setupStep) / (SETUP_STEPS.length - 1)}%`;
  $("setup-count").textContent = setupStep ? `Step ${setupStep} of ${SETUP_STEPS.length - 1}` : "Getting started";
  $("setup-title").textContent = step.title(firstName(state.status.user));
  $("setup-lede").textContent = step.lede;
  $("setup-back").hidden = setupStep === 0;
  $("setup-next").textContent = setupStep === 0 ? "Let's start" : last ? (state.resumes.length ? "Finish" : "Skip and finish") : "Next";

  const body = $("setup-body");
  body.className = `setup-body ${step.preview ? "with-preview" : ""}`;
  body.replaceChildren();
  if (step.key === "welcome") {
    body.append(h("div", { class: "welcome-grid" },
      welcomeTile("user", "Your details", "Name and contact info for your letters"),
      welcomeTile("check", "Work eligibility", "Citizenship, clearance, relocation"),
      welcomeTile("pencil", "Letter design", "Font, color and layout"),
      welcomeTile("file", "Your CV", "So the AI knows your experience"),
    ));
  } else if (step.panel) {
    const column = h("div", { class: "setup-panels" });
    body.append(column);
    moveIntoSetup(step.panel, column);
    if (step.preview) moveIntoSetup("letterhead-wrap", body);
  } else if (step.key === "cv") {
    body.append(setupCvStep());
  }
  body.scrollTop = 0;
}

function welcomeTile(iconName, title, text) {
  return h("div", { class: "welcome-tile" }, h("span", { class: "wt-icon" }, icon(iconName)), h("b", {}, title), h("span", {}, text));
}

function setupCvStep() {
  const input = h("input", { type: "file", accept: ".pdf,.docx,.txt,.md", "aria-label": "Upload your CV" });
  const zone = h("label", { class: `dropzone ${state.resumes.length ? "" : "big"}` },
    input,
    h("span", { class: "dz-icon" }, icon("upload")),
    h("b", {}, state.resumes.length ? "Add another CV" : "Drop your CV here, or click to upload"),
    h("span", { class: "muted small" }, "PDF, Word (.docx) or text, up to 10 MB"),
  );
  const upload = async (file) => {
    zone.classList.add("busy");
    try {
      const form = new FormData();
      form.append("file", file);
      state.resumes = await api("POST", "/api/resumes", form);
      state.status = await api("GET", "/api/status");
      renderSetupStep();
      toast("CV added");
    } catch (e) {
      zone.classList.remove("busy");
      toast(e.message, true);
    }
  };
  input.addEventListener("change", () => { const f = input.files[0]; input.value = ""; if (f) upload(f); });
  for (const type of ["dragenter", "dragover"]) zone.addEventListener(type, (e) => { e.preventDefault(); zone.classList.add("over"); });
  for (const type of ["dragleave", "drop"]) zone.addEventListener(type, () => zone.classList.remove("over"));
  zone.addEventListener("drop", (e) => { e.preventDefault(); const f = e.dataTransfer.files[0]; if (f) upload(f); });
  const added = state.resumes.map((r) => h("div", { class: "setup-cv" }, h("span", { class: `file-badge ${fileKind(r)}` }, fileKind(r) === "text" ? "TXT" : fileKind(r).toUpperCase()),
    h("div", {}, h("b", {}, r.name), h("span", { class: "muted small" }, r.is_main ? "Main CV · ready to use" : "Added")), icon("check")));
  return h("div", { class: "setup-cv-step" }, ...added, zone);
}

$("setup-next").addEventListener("click", async () => {
  if (SETUP_STEPS[setupStep].key === "details" && !draft.name) {
    toast("Add your full name so it can go on your letters.", true);
    $("p-name").focus();
    return;
  }
  if (setupStep < SETUP_STEPS.length - 1) {
    setupStep += 1;
    renderSetupStep();
    return;
  }
  await busy($("setup-next"), "Saving…", async () => {
    try {
      state.profile = await api("PUT", "/api/profile", { ...draft, onboarded: true });
      $("setup-dialog").close();
      await afterProfileChange("You're all set. Add your first job to get started.");
      await refresh();
    } catch (e) {
      toast(e.message, true);
    }
  });
});
$("setup-back").addEventListener("click", () => { setupStep = Math.max(0, setupStep - 1); renderSetupStep(); });
$("setup-later").addEventListener("click", async () => {
  try { sessionStorage.setItem("offerline-setup-later", "1"); } catch { /* it shows again next time */ }
  // Keep what they've typed so far.
  try { state.profile = await api("PUT", "/api/profile", draft); } catch { /* nothing typed is lost on screen */ }
  $("setup-dialog").close();
  toast("You can finish setting up on your Profile page any time.");
});
// The setup only closes through its own buttons, so Esc doesn't skip it by accident.
$("setup-dialog").addEventListener("cancel", (e) => e.preventDefault());
$("setup-dialog").addEventListener("close", () => { putPanelsBack(); if (state.view === "profile") renderProfile(); });

refresh()
  .then(() => api("GET", "/api/letters").then((letters) => { state.letters = letters; $("nav-letters").textContent = letters.length || ""; }))
  .then(maybeStartSetup)
  .catch((e) => toast(e.message, true));
