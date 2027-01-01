"""Offline card dashboard. Native HTML controls, no active content."""
from html import escape
from .studio_fonts import FONT_CSS
from datetime import date
from collections import Counter


def safe(value):
    return escape(str(value if value is not None else ""), quote=True)


def label(value):
    return str(value).replace("_", " ").capitalize()


def table(title, rows, keys):
    if not rows:
        return ""
    head = "".join(f'<th scope="col">{safe(label(k))}</th>' for k in keys)
    body = "".join("<tr>" + "".join(f"<td>{safe(r.get(k))}</td>" for k in keys)
                   + "</tr>" for r in rows)
    return (f'<details class="card"><summary>{safe(title)}</summary>'
            f'<div class="table-wrap"><table><caption>{safe(title)}</caption>'
            f'<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div></details>')


def metric(title, value, description, target):
    return (f'<a class="metric" href="#{target}"><span>{safe(title)}</span>'
            f'<strong>{safe(value)}</strong><small>{safe(description)}</small></a>')


def count_cards(counts):
    maximum = max([1] + list(counts.values()))
    return "".join(f'<div class="count"><span>{safe(label(k))}</span><strong>{safe(v)}</strong>'
                   f'<meter min="0" max="{maximum}" value="{safe(v)}" aria-label="{safe(label(k))}"></meter></div>'
                   for k, v in counts.items()) or '<p class="muted">No records in this snapshot.</p>'


def next_task(agenda):
    # Uncertain outcomes always take precedence over new work.
    order = {"Verify receipt before retry": 0, "Candidate review": 1,
             "Interview": 2, "Review recruiter reply": 3, "Follow up": 4}
    return min(agenda, key=lambda row: (order.get(row["action"], 5), row["date"])) if agenda else None


def job_card(job):
    missing = job["missing"]
    gaps = bool(missing["required"])
    matched = ", ".join(job["matched"]) or "None in supplied skills"

    score = max(0, min(100, int(job["score"])))
    return (f'<article class="card job {"gap" if gaps else "covered"}">'
            f'<div class="job-top"><div><p class="company">{safe(job["company"])}</p>'
            f'<h3>{safe(job["title"])}</h3><small>Job row {safe(job["job"])}</small></div>'
            f'<div class="score" style="--priority:{score}%"><strong>{safe(job["score"])}<small>/100</small></strong><span>Coverage</span></div></div>'
            f'<meter min="0" max="100" value="{safe(job["score"])}" aria-label="Coverage score"></meter>'
            f'<p class="pill {"warn" if gaps else ""}">{"Required terms to verify" if gaps else "No required-term gaps flagged"}</p>'
            f'<p><b>Matched evidence terms</b> {safe(matched)}</p>'
            '<details><summary>Evidence & score breakdown</summary>'
            f'<dl><dt>Required gaps</dt><dd>{safe(", ".join(missing["required"]) or "None flagged")}</dd>'
            f'<dt>Status</dt><dd>{safe(job["status"])}</dd>'
            f'<dt>Checks</dt><dd>{safe(" ".join(job["reasons"]) or "Review evidence")}</dd>'
            f'<dt>Supporting lines</dt><dd>{safe(" ".join(job["bullets"]) or "None")}</dd></dl>'
            '<p>Verify actual experience before tailoring. Do not add unsupported claims.</p></details></article>')


STYLE = """
:root{color-scheme:light;--bg:#f7f6f2;--paper:#fffefa;--ink:#22251f;--sub:#62665e;--line:#e1e2d8;--green:#3e6139;--lime:#d8f397;--deep:#232c26;--orange:#a75b24;--radius:18px}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}a{color:inherit}a:focus-visible,summary:focus-visible,input:focus-visible+label{outline:3px solid #827bda;outline-offset:3px}h1,h2,h3,p{margin:0}h1,h2,h3{line-height:1.2;letter-spacing:-.035em}h1{font-size:clamp(32px,4vw,51px);font-weight:650}h2{font-size:22px;font-weight:680}h3{font-size:18px;font-weight:670}small,.muted{color:var(--sub)}small{font-size:12px}
.masthead{background:var(--paper);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:3}.masthead-inner{max-width:1470px;margin:auto;padding:15px clamp(18px,4vw,60px);display:flex;align-items:center;gap:36px}.wordmark{display:flex;gap:9px;align-items:center;text-decoration:none;white-space:nowrap}.mark{width:37px;height:37px;border-radius:11px;background:var(--deep);color:var(--lime);display:grid;place-items:center;font-size:24px;font-weight:750;letter-spacing:-.1em;padding-right:2px}.wordmark b{font-size:27px;font-weight:720;letter-spacing:-2px;line-height:1}.nav{display:flex;gap:6px;flex:1;flex-wrap:wrap}.nav a{text-decoration:none;padding:8px 13px;border-radius:8px;font-weight:600;color:var(--sub);white-space:nowrap;font-size:13px}.nav a:hover,.nav a:focus-visible{background:#eeefe7;color:var(--ink)}body:not(:has(:target)) .nav a[href="#overview"],body:has(#overview:target) .nav a[href="#overview"],body:has(#matches:target) .nav a[href="#matches"],body:has(#queue:target) .nav a[href="#queue"],body:has(#actions:target) .nav a[href="#actions"],body:has(#outcomes:target) .nav a[href="#outcomes"],body:has(#agents:target) .nav a[href="#agents"],body:has(#privacy:target) .nav a[href="#privacy"]{background:#244b59;color:#f6bc75}
.offline{margin-left:auto;display:flex;gap:7px;align-items:center;white-space:nowrap;font-size:12px;font-weight:650;color:var(--green)}.offline i{width:8px;height:8px;background:#71922d;border-radius:100%}
.shell{max-width:1470px;margin:auto;padding:32px clamp(18px,4vw,60px) 45px}.pageheading{display:flex;justify-content:space-between;align-items:flex-end;gap:15px;margin:5px 0 25px}.pageheading p{margin-top:5px;color:var(--sub)}.stamp{color:var(--sub);font-size:12px;text-align:right;white-space:nowrap}.stamp strong{display:block;color:var(--ink);font-size:15px;font-weight:650}.top-grid{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:17px}
.focus{background:var(--deep);color:#fff;position:relative;overflow:hidden;border-radius:var(--radius);padding:26px 28px;display:grid;grid-template-columns:minmax(0,1fr) 130px;gap:18px;min-height:218px;align-items:center}.focus::after{content:"";position:absolute;width:240px;height:240px;border:1px solid #ffffff16;border-radius:50%;right:-100px;top:-89px;box-shadow:0 0 0 28px #ffffff08,0 0 0 56px #ffffff06;pointer-events:none}.focus-content{position:relative;z-index:1}.focus-kicker{font-size:12px;font-weight:700;color:var(--lime);margin-bottom:14px;display:block}.focus h2{font-size:clamp(27px,3vw,39px);font-weight:620;letter-spacing:-1.2px}.focus p{color:#cbd2c7;margin:8px 0 19px;font-size:13px}.button{display:inline-flex;gap:12px;align-items:center;border-radius:9px;background:var(--lime);color:#293621;text-decoration:none;font-weight:700;padding:10px 15px}.button:hover{background:#ebffc2}.focus-date{display:grid;place-content:center;text-align:center;padding:14px 9px;border:1px solid #637561;background:#314036;border-radius:14px;position:relative;z-index:1;min-height:132px}.focus-date span{color:#c6d2bf;font-size:12px}.focus-date b{font-size:56px;line-height:1.1;letter-spacing:-3px;font-weight:580;color:#ebf7d9}.focus-date small{color:#c4d1bc}
.stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0;border-radius:var(--radius);background:var(--paper);border:1px solid var(--line);overflow:hidden;min-width:0}.metric{display:flex;flex-direction:column;gap:3px;padding:16px 14px;text-decoration:none;min-width:0;border-right:1px solid var(--line);border-bottom:1px solid var(--line)}.metric:nth-child(3n){border-right:0}.metric:nth-child(n+4){border-bottom:0}.metric:hover{background:#f0f2e8}.metric span{font-weight:630;color:var(--sub);font-size:12px}.metric strong{font-size:32px;line-height:1.1;font-weight:650;letter-spacing:-1.5px;font-variant-numeric:tabular-nums}.metric small{font-size:11px;line-height:1.35}.metric:first-child strong,.metric:nth-child(3) strong{color:var(--green)}
.workspace{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:17px;align-items:start;margin:23px 0 0}.section{min-width:0;margin-top:30px;scroll-margin-top:94px}.workspace>.section,.workspace #actions{margin:0}.heading{display:flex;align-items:baseline;justify-content:space-between;gap:6px 12px;flex-wrap:wrap;margin:0 0 12px}.heading small{font-size:12px}.stats .metric{background:transparent;border-radius:0;box-shadow:none}.card{background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);padding:18px;overflow-wrap:anywhere;min-width:0}.grid{display:grid;gap:13px}.two{grid-template-columns:repeat(2,minmax(0,1fr))}.jobs{grid-template-columns:1fr;margin-top:9px}.job{padding:20px}.job-top{display:flex;gap:15px;justify-content:space-between;align-items:center}.company{font-size:12px;color:var(--sub);margin-bottom:4px!important}.job h3{font-size:25px;letter-spacing:-.8px}.score{width:91px;height:91px;flex-shrink:0;display:flex;flex-direction:column;justify-content:center;align-items:center;border:0;border-radius:50%;background:conic-gradient(#769a48 0% var(--priority),#e6eadb var(--priority) 100%);color:#3d5b2d;position:relative;isolation:isolate}.score::before{content:"";position:absolute;inset:6px;border-radius:50%;background:#f4f7eb;z-index:-1}.score strong{font-size:26px;line-height:1.1;letter-spacing:-1px}.score strong small{font-size:11px;letter-spacing:0}.score span{font-size:10px;color:#536849}.job p{margin:10px 0}.job b{display:block;font-size:12px;color:var(--sub);margin-bottom:3px}.job meter{margin-top:13px}.pill{display:inline-flex;align-items:center;max-width:100%;border-radius:5px;background:#e8f0da;color:#3e6139;font-size:11px;font-weight:650;padding:4px 8px}.job details{border-top:1px solid var(--line);padding-top:10px;margin-top:13px}.job details p{margin:9px 0 0}.job .muted{font-size:12px;line-height:1.45}.count{display:grid;grid-template-columns:1fr auto;gap:4px 12px;margin:12px 0;font-size:13px}.count meter{grid-column:1/-1;height:8px}.count strong{font-variant-numeric:tabular-nums}.count span{color:var(--sub)}meter{width:100%;height:9px;display:block;accent-color:#769a48}meter::-webkit-meter-bar{background:#e8eadf;border:0;border-radius:20px}meter::-webkit-meter-optimum-value{background:#769a48;border-radius:20px}
fieldset{border:0;padding:0;min-width:0;margin:0}legend{font-size:12px;color:var(--sub);font-weight:650;margin-bottom:6px}.filter input{position:absolute;opacity:0;width:1px;height:1px}.filter label{display:inline-block;border:1px solid var(--line);border-radius:7px;padding:5px 10px;font-size:12px;margin:0 4px 5px 0;cursor:pointer;background:var(--paper);color:var(--sub)}.filter input:checked+label{background:#e2ecd0;border-color:#c5d5ab;color:#385427;font-weight:700}.filter .empty{display:none;grid-column:1/-1}#required-gaps:checked~.jobs .covered,#no-required-gaps:checked~.jobs .gap{display:none}.jobs:not(:has(.job)) .empty,#required-gaps:checked~.jobs:not(:has(.gap)) .empty,#no-required-gaps:checked~.jobs:not(:has(.covered)) .empty{display:block}
#actions .card{padding:4px 17px}.task{display:flex;align-items:center;gap:12px;padding:15px 0;border-bottom:1px solid var(--line)}.task:last-child{border:0}.date-tile{display:grid;place-items:center;align-content:center;flex-shrink:0;background:#ebefdf;border-radius:11px;width:52px;height:58px;color:#48623a}.date-tile b{font-size:22px;line-height:1.1;letter-spacing:-1px}.date-tile span{font-size:10px;font-weight:700}.task.overdue .date-tile{background:#faeee3;color:var(--orange)}.task-info{min-width:0}.task-info strong{display:block;font-size:15px;font-weight:650}.task-info span{color:var(--sub);font-size:12px}
.aside-note{margin-top:12px;display:flex;flex-direction:column;gap:3px;padding:15px 16px;border-radius:13px;background:#efeee8;border:1px solid var(--line)}.aside-note b{font-size:13px}.aside-note p{font-size:12px;color:var(--sub)}
summary{cursor:pointer;font-weight:650;color:var(--green);padding:3px 0}details[open]>summary{margin-bottom:9px}dl{display:grid;grid-template-columns:minmax(90px,1fr) 1.4fr;gap:5px 12px;font-size:13px}dt{color:var(--sub)}dd{margin:0}.spaced{margin-top:12px}.card p+p{margin-top:8px}.table-wrap{overflow:auto}table{width:100%;border-collapse:collapse;text-align:left;font-size:13px}caption{text-align:left;color:var(--sub);padding:8px 0}th,td{padding:9px;border-bottom:1px solid var(--line);vertical-align:top}th{color:var(--sub);font-size:12px}code{color:var(--green);white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.tool-list{display:flex;gap:6px;flex-wrap:wrap;margin-top:12px}.tool-list span{background:#eeefe9;border-radius:6px;padding:4px 8px;font-size:12px}footer{border-top:1px solid var(--line);margin-top:35px;padding-top:15px;color:var(--sub);font-size:12px}
@media(max-width:1050px){.masthead-inner{gap:18px}.nav a{padding:7px 8px}.top-grid{grid-template-columns:1fr}.focus{min-height:200px}.stats{grid-template-columns:repeat(6,minmax(0,1fr))}.metric,.metric:nth-child(3n){border-right:1px solid var(--line);border-bottom:0}.metric:last-child{border-right:0}}@media(max-width:750px){.masthead{position:static}.masthead-inner{display:grid;grid-template-columns:1fr auto;gap:10px;padding:13px 18px}.nav{grid-row:2;grid-column:1/-1;gap:3px}.nav a{padding:6px 8px;font-size:12px}.offline{grid-row:1;grid-column:2}.shell{padding-top:23px}.workspace,.two{grid-template-columns:1fr}.stats{grid-template-columns:repeat(3,minmax(0,1fr))}.metric,.metric:nth-child(3n){border-bottom:1px solid var(--line);border-right:1px solid var(--line)}.metric:nth-child(3n){border-right:0}.metric:nth-child(n+4){border-bottom:0}.section{scroll-margin-top:14px}.pageheading{align-items:flex-start;flex-direction:column;gap:7px}.stamp{text-align:left}.stamp strong{display:inline;margin-right:8px}.focus{padding:22px;grid-template-columns:minmax(0,1fr) 85px;gap:12px}.focus-date{min-height:110px}.focus-date b{font-size:40px}.focus p{font-size:12px}.focus h2{font-size:29px}}@media(max-width:380px){.shell{padding-left:12px;padding-right:12px}.focus{grid-template-columns:1fr}.focus-date{display:none}.metric{padding:12px 8px}.metric strong{font-size:26px}.job{padding:14px}.score{width:75px;height:75px}.job h3{font-size:22px}}@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}@media print{.masthead{position:static}.nav,.button{display:none}.shell{padding:0}.focus{background:white;color:var(--ink);border:1px solid var(--line)}.focus p,.focus-kicker{color:var(--sub)}.focus-date{background:white;border-color:var(--line)}.focus-date b,.focus-date span,.focus-date small{color:var(--ink)}.card,.focus{break-inside:avoid}}

.pill.warn{background:#faeee3;color:#965019}.health-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(90px,1fr));gap:8px;margin-top:12px}.health-grid>div{border:1px solid var(--line);padding:10px;border-radius:8px}.health-grid b{display:block;font-size:20px}.stats .metric{padding:16px 14px}.focus h2{overflow-wrap:anywhere}.focus-date{min-width:0}.task-info span{display:block}.task-info p{font-size:12px;overflow-wrap:anywhere}.metric{border-radius:0}.aside-note{margin-top:12px}#queue{scroll-margin-top:94px}#actions .card>.muted{padding:15px 0}
:root{--bg:#f5f2e9;--paper:#fffdf8;--ink:#102c39;--deep:#153947;--line:#dddfd8;--sub:#53666b;--green:#176c78;--lime:#f6bc75;--radius:15px}
body{font-family:DM,Arial,sans-serif;overflow-wrap:anywhere}
.masthead{background:#0b202b;color:#fffdf8}.brand{font-size:40px;font-weight:700;letter-spacing:-3px;line-height:1}.brand b{font-size:inherit;color:var(--lime)}
.nav a{color:#bed1d4;font-size:14px;font-weight:400}.nav a:hover,.nav a:focus-visible,body:not(:has(:target)) .nav a[href="#overview"],body:has(:target) .nav a:is([href="#overview"],[href="#matches"],[href="#queue"],[href="#actions"],[href="#outcomes"],[href="#agents"],[href="#privacy"]):hover{color:var(--lime);background:#244b59}
.offline{color:#8ad5cf}.offline i{background:currentColor}.shell{min-width:0;padding:34px clamp(20px,3vw,48px);width:100%;margin:0 auto}.pageheading{align-items:center}.stamp{background:#e2ede9;color:var(--green);padding:8px 13px;border-radius:9px}.stamp strong{font-size:13px;color:inherit}
.top-grid,.workspace{grid-template-columns:minmax(0,1.75fr) minmax(0,1fr);gap:18px}.top-grid{align-items:start}.focus{min-height:250px;grid-template-columns:minmax(0,1fr) 104px}.focus-date{background:#204957;border-color:#49707c;min-height:118px}.focus-date :is(b,span,small){color:#b8e7e3}.focus-date b{font-size:47px}.focus h2{font-size:clamp(28px,2.5vw,38px)}.focus-kicker{letter-spacing:1.4px}.focus p{color:#c1d7d9;font-size:15px}.button{color:#0b202b}.button:hover{background:#ffd392}.pipeline-link{display:inline-block;padding:9px 0;margin-right:16px;color:white;text-underline-offset:4px}.focus .button{margin-right:17px}
#actions{margin:0;background:var(--paper);padding:20px;border:1px solid var(--line);border-radius:var(--radius);min-height:250px}#actions .card{padding:0;border:0;max-height:310px;overflow:auto}.task{padding:13px 0}.date-tile,.pill,.filter input:checked+label{background:#e2eeec;color:#12616b;border-color:#83b5b4}
.stats{margin:18px 0;grid-template-columns:repeat(6,minmax(0,1fr));border:0;gap:10px;background:none;border-radius:0}.stats .metric:nth-child(n){padding:14px;background:var(--paper);border:1px solid var(--line);border-radius:11px}.stats .metric:hover{border-color:var(--green);background:#edf6f4}.score{background:conic-gradient(#227d83 0% var(--priority),#e3ecec var(--priority) 100%);color:var(--green)}.score:before{background:var(--paper)}.score span{color:var(--sub)}meter::-webkit-meter-optimum-value{background:var(--green)}.stack{display:grid;gap:16px;min-width:0}#review,#queue,.section{scroll-margin-top:22px}#review:target,#queue:target{outline:2px solid var(--green)}ol{padding-left:22px}li{padding:4px 0}li::marker{color:var(--green);font-weight:bold}.card a{color:var(--green);font-weight:bold;text-underline-offset:3px}.count:has(meter[value="0"]){display:none}#queue .count:has(meter[value="0"]){display:grid}#queue .count{margin:8px 0;grid-template-columns:1fr 1fr 24px;align-items:center}#queue .count meter{grid-area:1/2}#queue .count strong{text-align:right}.section h2{letter-spacing:-.65px}
@media screen and (min-width:961px){body{display:grid;grid-template-columns:210px minmax(0,1fr)}.masthead{height:100vh;overflow:auto;border:none}.masthead-inner{height:100%;flex-direction:column;align-items:stretch;gap:34px;padding:36px 19px}.wordmark{padding-left:12px}.nav{flex-direction:column;flex-wrap:nowrap;gap:5px}.nav a{padding:12px 14px}.offline{margin:0 10px;padding:16px 0;border-top:1px solid #33505d}}
@media(max-width:1180px){.stats{grid-template-columns:repeat(3,minmax(0,1fr))}.top-grid,.workspace{grid-template-columns:minmax(0,1.4fr) minmax(0,1fr)}.focus{grid-template-columns:1fr}.focus-date{display:none}}
@media(max-width:960px){.masthead{position:static}.masthead-inner{display:grid;grid-template-columns:1fr auto;gap:12px;padding:16px 20px}.offline{grid-area:1/2}.nav{grid-column:1/-1;flex-wrap:nowrap;overflow:auto}.nav a{font-size:13px;padding:9px}.brand{font-size:33px}}
@media(max-width:760px){.shell{padding:20px 15px}.top-grid,.workspace,.two{grid-template-columns:1fr}.stats{grid-template-columns:repeat(2,minmax(0,1fr))}.pageheading{align-items:flex-start}.focus{min-height:0;padding:22px}.focus h2{font-size:29px}.focus p{font-size:14px}#actions{min-height:0}.stamp strong{display:inline;margin-right:7px}.heading{align-items:center}.filter label{padding:9px}.task{padding:10px 0}.card{padding:16px}}

"""


def render(report):
    agenda = report["agenda"]
    task = next_task(agenda)
    stages = report["current_stages"]
    health = report.get("desktop_health")
    mode = "Synthetic example" if report["synthetic_example"] else "Private profile snapshot"
    cards = [
        ("Discovered", report["discovered"], "Local job rows", "screening"),
        ("Ready", stages["ready"], "Awaiting review", "matches"),
        ("Held", stages["held"], "Check screening reasons", "queue"),
        ("Applied", stages["applied"], "Self-reported", "outcomes"),
        ("Approved", stages["approved"], "Local packets", "queue"),
        ("Duplicates", stages["duplicate"], "Check original listing", "queue"),
    ]
    parts = ['<!doctype html><html lang="en"><head><meta charset="utf-8">'
             '<meta name="viewport" content="width=device-width,initial-scale=1">'
             '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; connect-src \'none\'; style-src \'unsafe-inline\'; font-src data:; base-uri \'none\'; form-action \'none\'">'
             '<title>Roz Studio | Career workspace</title><style>', FONT_CSS, STYLE,
             '</style></head><body><header class="masthead"><div class="masthead-inner">'
             '<a class="wordmark" href="#overview"><span class="brand">roz<b>.</b></span></a>'
             '<nav class="nav" aria-label="Workspace"><a href="#overview">Today</a><a href="#matches">Résumé matches</a>'
             '<a href="#queue">Applications</a><a href="#actions">Agenda</a><a href="#outcomes">Outcomes</a>'
             '<a href="#agents">Agents</a><a href="#privacy">Privacy</a></nav>'
             '<span class="offline"><i aria-hidden="true"></i>Offline review</span></div></header>'
             '<main class="shell" id="overview"><header class="pageheading"><div><h1>Your career, in focus.</h1>'
             '<p>Review your next step and the evidence behind each match.</p></div><div class="stamp"><strong>',
             safe(report["as_of"]), '</strong>', safe(mode), '</div></header><div class="top-grid">']
    if task:
        when = date.fromisoformat(task["date"])
        parts += ['<section class="focus" aria-labelledby="focus-title"><div class="focus-content">'
                  '<span class="focus-kicker">ROZ RECOMMENDS</span><h2 id="focus-title">',
                  safe({"Interview":"Prepare for your interview.", "Follow up":"Review your follow-up.", "Candidate review":"Review your application."}.get(task["action"], task["action"])), '</h2><p>Listing ', safe(task["application"]), ' · ',
                  safe(task["date"]), '</p><a class="button" href="#review">Review next step <span aria-hidden="true">&#8594;</span></a><a class="pipeline-link" href="#queue">View pipeline</a></div>',
                  '<div class="focus-date" aria-hidden="true"><span>', when.strftime("%B").upper(), '</span><b>',
                  str(when.day).zfill(2), '</b><small>', str(when.year), '</small></div></section>']
    else:
        parts += ['<section class="focus"><div class="focus-content"><span class="focus-kicker">Next action</span>'
                  '<h2>Review your matches</h2><p>No dated review tasks in this snapshot.</p>'
                  '<a class="button" href="#matches">View matches</a></div></section>']
    parts += ['<section class="section" id="actions"><div class="heading"><h2>Your agenda</h2><small>Review tasks</small></div><div class="card">']
    for item in agenda[:3]:
        when = date.fromisoformat(item["date"])
        overdue = when < date.fromisoformat(report["as_of"])
        parts += [f'<article class="task {"overdue" if overdue else "upcoming"}"><div class="date-tile" aria-hidden="true"><b>',
                  str(when.day).zfill(2), '</b><span>', when.strftime("%b").upper(), '</span></div><div class="task-info"><strong>',
                  safe(item["action"]), '</strong><span>', safe(item["date"]), ' · Listing ', safe(item["application"]), '</span>',
                  *(["<p>", safe(item["recruiter"]), "</p>"] if item.get("recruiter") else []),
                  *(["<p>", safe(item["note"]), "</p>"] if item.get("note") else []), "</div></article>"]
    if len(agenda) > 3:
        parts.append(f'<p class="muted">{len(agenda)-3} more ready listings below.</p>')
    if not agenda:
        parts.append('<p class="muted">No review tasks from these records.</p>')
    parts += ['</div></section>'
              '</div>']
    parts += ['<div class="stats" aria-label="Application metrics">',
              *(metric(*cards[i]) for i in (1, 3, 4, 5, 2, 0)), '</div>']
    parts += ['<div class="workspace"><section class="section" id="matches"><div class="heading"><h2>Ranked opportunities</h2>'
              '<small>Ranked by status and requirement coverage</small></div><p class="muted">Lexical coverage is not a validated ATS score or hiring probability. '
              'Review missing terms against verified experience.</p><fieldset class="filter spaced"><legend>Filter ranked matches</legend>'
              '<input type="radio" id="all-jobs" name="jobs" checked><label for="all-jobs">All</label>'
              '<input type="radio" id="required-gaps" name="jobs"><label for="required-gaps">Required gaps</label>'
              '<input type="radio" id="no-required-gaps" name="jobs"><label for="no-required-gaps">No required gaps flagged</label>'
              '<div class="grid jobs">', *(job_card(job) for job in report["ranking"]),
              '<p class="card empty">No matching rows for this filter.</p></div></fieldset></section>']
    parts.append('<div class="stack">')
    if task:
        checklist = {
            "Interview": ["Confirm the role, time and meeting details.", "Choose two examples from your verified experience.", "Prepare questions about the team and its priorities."],
            "Follow up": ["Check the last contact and application status.", "Confirm the recipient and review the draft before sending."],
            "Verify receipt before retry": ["Check the original application receipt.", "Resolve the uncertain status before any retry."],
            "Review recruiter reply": ["Read the original reply.", "Confirm dates and review your response."],
        }.get(task["action"], ["Compare the résumé with the role requirements.", "Confirm each claim before approval."])
        parts += ['<section class="card" id="review"><div class="heading"><h2>',safe(task["action"]),'</h2><small>Listing ',safe(task["application"]),'</small></div><ol>',
                  *(f'<li>{safe(line)}</li>' for line in checklist),'</ol><a href="#matches">Review résumé evidence &#8594;</a></section>']
    parts += ['<section class="card" id="queue"><h2>Application pipeline</h2>',count_cards(stages),
              '<p class="muted">Verify uncertain submissions before retrying.</p></section></div></div>']
    parts += ['<section class="section" id="screening"><div class="heading"><h2>Screening & pipeline</h2>'
              '<small>One listing can have multiple reasons</small></div><div class="grid two"><article class="card"><h3>Screening reasons</h3>',
              count_cards(report["screening"]), '</article><article class="card"><h3>Résumé review</h3><p class="spaced">Compare the required terms with experience you can verify. Include only supported claims.</p><a href="#matches">Explore matches &#8594;</a></article></div></section>']
    parts += ['<section class="section" id="agents"><div class="heading"><h2>Agent operations</h2>'
              '<small>Local synthetic supervisor only</small></div><div class="grid two"><article class="card"><h3>Supervisor snapshot</h3>']
    if health is not None:
        parts += ['<p class="spaced">Reported status: <b>', safe(label(health["status"])),
                  '</b></p><p class="muted">Last reported heartbeat: ', safe(health["last_heartbeat"] or "Not recorded"),
                  ' · Not a live check</p><div class="health-grid">',
                  *(f'<div>{safe(label(k))}<b>{safe(v)}</b></div>' for k, v in health["counts"].items()),
                  '</div><p class="spaced">', ("Review failed or blocked tasks." if health["needs_attention"] else "No attention flag in supplied snapshot."),
                  '</p>']
    else:
        parts.append('<p class="muted spaced">No supervisor health snapshot supplied. Status unknown; no agents have been started by this dashboard.</p>')
    parts += ['</article><article class="card"><h3>Safe local workflow</h3><p class="spaced">Screen fictional jobs and review evidence.</p>'
              '<p class="muted">Specialist runs use fictional inputs only. All external actions are blocked.</p>'
              '<details class="spaced"><summary>Local operator commands</summary><p>Use only the bundled fictional example.</p>'
              '<p><code>python -ES run_roz.py autonomy specialists</code></p>'
              '<p><code>python -ES run_roz.py autonomy run</code></p></details></article></div></section>']
    parts += ['<section class="section" id="outcomes"><div class="heading"><h2>Outcome intelligence</h2>'
              '<small>Current listings by decision</small></div>',
              '<div class="grid two spaced">']
    for field, groups in report["outcomes"].items():
        parts.append(table("Results by " + field.replace("_", " "), [dict(group=k, **v) for k, v in groups.items()],
                           ["group", "ready", "held", "duplicate", "approved", "applied", "skipped"]))
    if not any(report["outcomes"].values()):
        parts.append('<p class="card muted">No grouped outcomes available.</p>')
    parts.append('</div></section>')
    if "advice" in report:
        parts += ['<section class="section card"><h2>Local coaching draft</h2><p>', safe(report["advice"]), '</p></section>']
    parts += ['<section class="section" id="privacy"><div class="heading"><h2>Privacy & safeguards</h2></div><div class="grid two">'
              '<article class="card"><h3>Local data boundary</h3><p class="spaced">One supplied profile per report. No browser storage, scripts, network requests or submission control.</p>'
              '<p class="muted">Keep private reports outside shared folders. This file can contain personal data when generated from authorized records.</p></article>'
              '<article class="card"><h3>Local tools</h3><p>Use the searchable dashboard to review details. Approval saves a local packet only.</p></article></div></section><footer>Roz Studio · Local review · Regenerate the report to refresh the snapshot.</footer></main></body></html>']
    return "".join(parts)


def snapshot_html(rows, *, demo=False, health=None, today=None):
    today = today or date.today().isoformat()
    stages = Counter(row["status"] for row in rows)
    agenda, ranking, locations = [], [], {}
    for n, row in enumerate(rows, 1):
        locations.setdefault(row["location"], Counter())[row["status"]] += 1
        ranking.append(dict(row, job=n, missing={"required": row["gaps"]}))
        if row["status"] == "ready":
            agenda.append(dict(action="Review " + row["company"], date=today,
                               application=n, note=row["title"] + " · " + row["id"]))
    return render(dict(agenda=agenda, ranking=ranking, as_of=today, discovered=len(rows),
                       synthetic_example=demo, current_stages=stages, desktop_health=health,
                       screening=Counter(reason for row in rows for reason in row["reasons"]),
                       outcomes={"location": locations}))
