"""Render an offline, read-only snapshot. No job data enters JavaScript or CSS."""
import base64
from .specialist_agents import review_html
from collections import Counter
import hashlib
from html import escape
import re


_STATUSES = {
    "ready": "Ready", "held": "Held", "duplicate": "Duplicate",
    "approved": "Approved", "applied": "Applied", "skipped": "Skipped",
}

_STYLE = """
* {box-sizing:border-box}
[hidden] {display:none!important}
:root {color-scheme:light; --ink:#173d36; --muted:#526b64; --line:#d8e3dd; --green:#12654e}
body {margin:0; background:#f4f6f2; color:var(--ink); font:15px/1.5 system-ui,sans-serif}
header {background:#103e36; color:#fff}
header div, main {width:min(1230px,92%); margin:auto}
header div,.row,.headerline,.filters,.meta {display:flex; align-items:center; gap:12px}
header div {min-height:66px; flex-wrap:wrap; padding:8px 0; font-size:14px}
header strong {font:700 30px Georgia,serif; letter-spacing:-1px}
header span {border-left:1px solid #629388; padding-left:14px; color:#e5f5ed}
header small {margin-left:auto; color:#c0eed2; font-size:13px}
header small::before {content:""; display:inline-block; width:7px; height:7px;
    margin-right:8px; background:#a0efb9; border-radius:50%}
.headerline,.row {justify-content:space-between; flex-wrap:wrap}
.headerline {margin:28px 0 18px; gap:5px 16px}
h1,h2 {font:normal clamp(32px,3.7vw,46px)/1.12 Georgia,serif; margin:0}
h2 {font-size:clamp(28px,3vw,38px); margin:5px 0 10px}
h3 {font-size:16px; margin:0 0 8px}
p,ul {margin:6px 0}
.muted,.headerline p,#count {font-size:14px; color:var(--muted)}
.layout {display:grid; grid-template-columns:minmax(320px, .88fr) 1.6fr; gap:20px; align-items:start}
aside,#detail {min-width:0; border:1px solid var(--line); border-radius:16px; background:white;
    box-shadow:0 3px 10px #17423806; overflow-wrap:anywhere}
aside {overflow:hidden}
.filters {padding:16px 16px 8px; gap:8px}
button,input,select {font:inherit; color:inherit; border:0; background:white}
button,select,summary {cursor:pointer}
input,select {padding:10px; border:1px solid #9bb3ab; border-radius:8px; min-width:0; font-size:14px}
input {flex:1}
select {max-width:49%}
::placeholder {color:var(--muted)}
:focus-visible {outline:3px solid #b26418; outline-offset:2px}
#count {margin:0; padding:4px 17px 13px}
#list {overflow-y:auto; max-height:clamp(330px,65vh,780px); scrollbar-color:#b8cbc3 transparent}
.job {display:grid; width:100%; text-align:left; grid-template-columns:27px minmax(0,1fr);
    border-top:1px solid var(--line); padding:15px; gap:6px; align-items:baseline}
.job:focus-visible {outline-offset:-4px}
.job:hover {background:#f4f8f5}
.job[aria-pressed=true] {background:#eaf5ed; box-shadow:inset 4px 0 var(--green)}
.rank,.match {font-variant-numeric:tabular-nums; font-size:13px; color:var(--muted)}
.job strong,.job .muted {display:block}
.job .muted {margin:2px 0 10px}
.job .row {gap:5px}
.badge {border-radius:6px; background:#edf0f3; color:#465362; font-size:12px; font-weight:650;
    padding:3px 9px; display:inline-block}
.ready {background:#cef0dd; color:#124f3c}
.held,.duplicate {background:#fff0d4; color:#7e460d}
.approved,.applied {background:#e4ecff; color:#314e83}
article,#no-results {padding:clamp(18px,2.4vw,32px)}
.company {font-weight:650; color:var(--green)}
.meta {flex-wrap:wrap; gap:6px 20px; color:var(--muted); font-size:14px}
code {font:14px/1.55 ui-monospace,Consolas,monospace; overflow-wrap:anywhere}
section,details {margin-top:22px; padding-top:18px; border-top:1px solid var(--line)}
meter {width:100%; height:13px; accent-color:var(--green); display:block; margin:6px 0 12px}
meter::-webkit-meter-bar {border:none; background:#e8efeb}
meter::-webkit-meter-optimum-value {background:var(--green)}
ul {padding-left:21px}
li+li {margin-top:6px}
li::marker {color:var(--green)}
summary {font-weight:650; width:fit-content}
.description {white-space:pre-wrap; margin-top:12px}
.next {background:#f1f7f2; border:none; border-radius:10px; padding:16px}
.next code {display:block; user-select:all; background:#143e37; padding:11px 14px; color:#fff;
    border-radius:6px; margin:12px 0}
footer {margin:20px 0 34px; font-size:13px; color:var(--muted)}
@media(max-width:800px) {
    .layout {grid-template-columns:minmax(0,1fr); gap:14px}
    #list {max-height:245px}
    .headerline {margin:18px 0 14px}
    header div {gap:8px 10px}
    header small {font-size:12px}
    header span {padding-left:10px}
    .filters {padding:12px 12px 6px}
    .job {padding:12px}
}
"""

_SCRIPT = """
"use strict";
const byId = id => document.getElementById(id);
const jobs = Array.from(document.querySelectorAll(".job"));
const search = byId("search");
const statusFilter = byId("status");
let current = null;

function selectJob(job) {
    if (current) {
        current.setAttribute("aria-pressed", "false");
        byId(current.getAttribute("aria-controls")).hidden = true;
    }
    current = job;
    if (job) {
        job.setAttribute("aria-pressed", "true");
        byId(job.getAttribute("aria-controls")).hidden = false;
    }
    byId("no-results").hidden = Boolean(job);
}

function filterJobs() {
    const query = search.value.trim().toLowerCase();
    const status = statusFilter.value;
    const visible = jobs.filter(job => {
        job.hidden = (status !== "all" && job.dataset.status !== status)
            || !job.dataset.search.includes(query);
        return !job.hidden;
    });
    byId("count").textContent = visible.length + " of " + jobs.length
        + (jobs.length === 1 ? " job" : " jobs");
    if (!current || current.hidden) {
        selectJob(visible[0]);
        byId("list").scrollTop = 0;
    }
}

jobs.forEach(job => job.addEventListener("click", () => selectJob(job)));
byId("list").addEventListener("keydown", event => {
    if (event.altKey || event.ctrlKey || event.metaKey || !event.target.matches(".job")) return;
    const visible = jobs.filter(job => !job.hidden);
    const index = visible.indexOf(event.target);
    const moves = {ArrowDown: index + 1, ArrowUp: index - 1, Home: 0, End: visible.length - 1};
    if (!Object.hasOwn(moves, event.key)) return;
    event.preventDefault();
    const next = visible[moves[event.key]];
    if (next) {
        next.focus();
        selectJob(next);
    }
});
search.addEventListener("input", filterJobs);
statusFilter.addEventListener("change", filterJobs);
filterJobs();
"""


def _hash(text):
    return base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()


def _items(lines):
    return "<ul>" + "".join(f"<li>{escape(line)}</li>" for line in lines) + "</ul>"


def _next_step(row, custom_workspace):
    status = row["status"]
    if status == "ready":
        # Only the validated ID can reach the command, never a listing or profile field.
        if not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", row["id"]):
            raise ValueError("Invalid job ID")
        command = f"python -ES run_roz.py agent review {row['id']}"
        hint = ""
        if custom_workspace:
            command += " --workspace"
            hint = "Add the original workspace folder path in quotes after --workspace. "
        return f"""<h3>Review this job</h3>
<p>Check the listing, gaps and evidence. From the ROZ folder, run</p>
<code>{command}</code>
<p class="muted">{hint}Approval creates a local text packet. You decide whether to submit it yourself.</p>"""
    return "<h3>Next step</h3><p>" + {
        "held": "Verify the flagged details, correct the source if needed and scan again.",
        "duplicate": "Compare the listings before continuing. Review the original entry.",
        "approved": "Check the approved packet and the employer’s questions before submitting manually.",
        "applied": "You marked this application as sent. Check your own receipt before taking further action.",
        "skipped": "You set this job aside. No action is required.",
    }[status] + "</p>"


def _job(row, rank, custom_workspace):
    status = row["status"]
    badge = f'<span class="badge {status}">{_STATUSES[status]}</span>'
    company = escape(row["company"])
    title = escape(row["title"])
    location = escape(row["location"])
    salary = "Salary unknown" if row["salary"] is None else "$" + f'{row["salary"]:,} / year'
    score = escape(str(row["score"]))
    key = " ".join(row[field] for field in ("title", "company", "location", "id"))
    button = f"""
<button class="job" type="button" aria-controls="job-{rank}" aria-pressed="false"
        data-status="{status}" data-search="{escape(key.lower())}">
<span class="rank">{rank:02}</span><span><strong>{title}</strong>
<span class="muted">{company} · {location}</span>
<span class="row">{badge}<span class="match">{score}% match</span></span></span></button>"""
    reasons = ""
    if row["reasons"]:
        reasons = "<section><h3>Screening notes</h3>" + _items(row["reasons"]) + "</section>"
    evidence = _items(row["bullets"]) if row["bullets"] else "<p>No supporting evidence selected.</p>"
    if row["bullets"]:
        evidence = evidence.replace("<ul>", "<ol>").replace("</ul>", "</ol>")
    matched = escape(", ".join(row["matched"])) or "None"
    gaps = escape(", ".join(row["gaps"])) or "None"
    requirements = _items(row["requirements"]) if row["requirements"] else "<p>No requirements listed.</p>"
    article = f"""
<article id="job-{rank}" aria-labelledby="title-{rank}" hidden>
<div class="row"><span class="company">{company}</span>{badge}</div>
<h2 id="title-{rank}">{title}</h2>
<div class="meta"><span>{location}</span><span>{salary}</span><span>ID {escape(row["id"])}</span></div>
{reasons}
<section><div class="row"><h3>Requirement match</h3><strong>{score}%</strong></div>
<meter min="0" max="100" value="{score}" aria-label="Requirement match"></meter>
<p><b>Matched</b> · {matched}</p><p><b>Gaps</b> · {gaps}</p>
</section>
<section><h3>Selected résumé evidence</h3>{evidence}</section>
{review_html(row)}
<details><summary>Job description and requirements</summary>
<p class="description">{escape(row["description"])}</p>{requirements}</details>
<section class="next">{_next_step(row, custom_workspace)}</section></article>"""
    return button, article


def render(rows, *, custom_workspace=False):
    """Create one self-contained HTML snapshot from ranked community engine rows."""
    rows = list(rows)
    counts = Counter(row["status"] for row in rows)
    options = "".join(f'<option value="{key}">{label} ({counts[key]})</option>'
                      for key, label in _STATUSES.items())
    buttons, articles = [], []
    for rank, row in enumerate(rows, 1):
        button, article = _job(row, rank, custom_workspace)
        buttons.append(button)
        articles.append(article)
    empty = ("<h2>No matching jobs</h2><p>Clear the search or choose All statuses.</p>" if rows else
             "<h2>No jobs yet</h2><p>Add listings to jobs.json, scan again and refresh this page.</p>")
    policy = ("default-src 'none'; connect-src 'none'; form-action 'none'; base-uri 'none'; "
              "object-src 'none'; frame-src 'none'; img-src 'none'; "
              f"style-src 'sha256-{_hash(_STYLE)}'; script-src 'sha256-{_hash(_SCRIPT)}'")
    return f"""<!doctype html>
<html lang="en" translate="no"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{policy}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>Job review · ROZ Community Agent</title><style>{_STYLE}</style></head>
<body spellcheck="false">
<header><div><strong>ROZ</strong><span>Community Agent</span><small>Offline snapshot</small></div></header>
<main><div class="headerline"><h1>Job review</h1>
<p>{counts['ready']} ready for review · {counts['held']} held · {counts['approved']} approved</p></div>
<noscript>Enable JavaScript in a local browser to review the queue.</noscript>
<div class="layout">
<aside aria-label="Ranked jobs">
<div class="filters"><input id="search" type="search" autocomplete="off"
    placeholder="Search jobs" aria-label="Search by title, company, location or ID">
<select id="status" aria-label="Filter by status" autocomplete="off">
<option value="all">All statuses</option>{options}</select></div>
<p id="count" role="status"></p><div id="list">{"".join(buttons)}</div></aside>
<div id="detail" aria-live="polite"><div id="no-results" hidden>{empty}</div>{"".join(articles)}</div>
</div>
<footer>Refresh after each scan. This snapshot cannot send applications. Applied status is self-reported.</footer>
</main><script>{_SCRIPT}</script></body></html>
"""
