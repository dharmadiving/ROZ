"""Ten deterministic specialist agents for Roz Agent 2.0.

This module deliberately uses no network, browser, credentials, model provider,
or filesystem access. The fixture API requires synthetic mode. Local review uses screened workspace rows. The agents
produce review artifacts; they never fill, upload, email, or submit anything.
"""
from __future__ import annotations

import re
from .fit import priority
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Specialist:
    key: str
    purpose: str
    output: str


SPECIALISTS = (
    Specialist("discovery", "Normalize supplied job leads and flag missing fields", "normalized_leads"),
    Specialist("qualification", "Identify evidence matches and gaps to supplied leads", "qualification"),
    Specialist("resume_tailoring", "Map verified profile evidence to job requirements without inventing claims", "tailoring_map"),
    Specialist("ats_quality", "Measure literal requirement coverage and flag unsupported terms", "document_qa"),
    Specialist("application_history", "Detect likely duplicates against supplied application history", "duplicate_review"),
    Specialist("employer_research", "Summarize only supplied employer facts and mark unknowns", "research_brief"),
    Specialist("interview_prep", "Generate evidence-based interview topics from supplied requirements", "interview_brief"),
    Specialist("follow_up", "Identify follow-up candidates from supplied application records", "follow_up_queue"),
    Specialist("audit_critic", "Check provenance, unsupported claims, and prohibited actions", "audit"),
    Specialist("orchestrator", "Aggregate specialist outputs and preserve human approval gates", "decision_packet"),
)


class RozAgentInputError(ValueError):
    """Raised when input is not a safe, bounded synthetic fixture."""


def _strings(value: Any, field: str) -> list[str]:
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise RozAgentInputError(f"{field} must be a list of strings")
    return [item.strip() for item in value if item.strip()]


class RozAgentOrchestrator:
    """Run all ten specialist roles deterministically over synthetic fixture data."""

    def plan(self) -> dict[str, Any]:
        return {
            "version": "2.0",
            "mode": "synthetic_only",
            "specialists": [
                {"id": item.key, "purpose": item.purpose, "output": item.output, "status": "enabled"}
                for item in SPECIALISTS
            ],
            "external_actions": {"browser": "blocked", "email": "blocked", "upload": "blocked", "submission": "blocked"},
            "approval_required": True,
        }

    def run(self, fixture: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(fixture, dict) or fixture.get("mode") != "synthetic":
            raise RozAgentInputError("fixture must explicitly set mode='synthetic'")
        allowed = {"mode", "jobs", "profile", "applications", "employer_facts", "today"}
        if set(fixture) - allowed:
            raise RozAgentInputError("unexpected fixture fields")
        jobs = fixture.get("jobs", [])
        if not isinstance(jobs, list) or any(not isinstance(job, dict) for job in jobs):
            raise RozAgentInputError("jobs must be a list of objects")
        profile = fixture.get("profile", {})
        if not isinstance(profile, dict) or set(profile) - {"skills", "verified_claims", "target_roles", "constraints"}:
            raise RozAgentInputError("profile contains unsupported fields")
        skills = {s.casefold() for s in _strings(profile.get("skills", []), "skills")}
        claims = _strings(profile.get("verified_claims", []), "verified_claims")
        requirements = []
        per_job = []
        priorities = []
        normalized = []
        for index, job in enumerate(jobs):
            if set(job) - {"company", "title", "location", "description", "requirements", "url", "posted_at", "salary", "age_days"}:
                raise RozAgentInputError("job contains unsupported fields")
            title, company = job.get("title"), job.get("company")
            if not isinstance(title, str) or not isinstance(company, str):
                raise RozAgentInputError("each job requires string title and company")
            reqs = _strings(job.get("requirements", []), "requirements")
            if not isinstance(job.get("description", ""), str):
                raise RozAgentInputError("description must be a string")
            listing = dict(job, description="Required: " + ", ".join(reqs) + "\nResponsibilities: " + job.get("description", ""))
            priorities.append(priority(listing, skills, job.get("age_days")))
            requirements.extend(reqs)
            per_job.append(set(reqs))
            normalized.append({"index": index, "company": company, "title": title,
                               "missing_fields": [k for k in ("location", "posted_at") if not job.get(k)]})
        matched = sorted({r for r in requirements if r.casefold() in skills or any(
            re.search(r"(?<!\w)" + re.escape(r.casefold()) + r"(?![\w+#])", c.casefold()) for c in claims)})
        missing = sorted(set(requirements) - set(matched))
        apps = fixture.get("applications", [])
        if not isinstance(apps, list) or any(not isinstance(a, dict) for a in apps):
            raise RozAgentInputError("applications must be a list of objects")
        for app in apps:
            if set(app) - {"company", "title", "status", "last_contact"} or any(
                value is not None and not isinstance(value, str) for value in app.values()
            ):
                raise RozAgentInputError("unsupported application data")
        duplicates = []
        for job in normalized:
            for app in apps:
                if isinstance(app.get("company"), str) and isinstance(app.get("title"), str) and (
                    app["company"].casefold() == job["company"].casefold()
                    and app["title"].casefold() == job["title"].casefold()
                ):
                    duplicates.append({"job_index": job["index"], "reason": "same_company_and_title"})
        facts = fixture.get("employer_facts", [])
        facts = _strings(facts, "employer_facts")
        today = fixture.get("today")
        followups = []
        if today is not None and not isinstance(today, str):
            raise RozAgentInputError("today must be an ISO date string")
        for app in apps:
            if app.get("status") == "submitted" and app.get("last_contact") is None:
                followups.append({"company": app.get("company", "unknown"), "action": "candidate_review"})
        outputs = {
            "normalized_leads": normalized,
            "priority_review": priorities,
            "qualification": [{"job_index": j["index"], "status": "review_required", "matched": sorted(reqs.intersection(matched)),
                               "missing": sorted(reqs.intersection(missing))}
                              for j, reqs in zip(normalized, per_job)],
            "tailoring_map": {"verified_claims": claims, "matched_requirements": matched, "unverified_requirements": missing, "invented_claims": []},
            "document_qa": {"coverage_count": len(matched), "missing_count": len(missing), "factual_claims_invented": False},
            "duplicate_review": duplicates,
            "research_brief": {"supplied_facts": facts, "unknowns": ["company culture", "team structure", "current hiring status"]},
            "interview_brief": {"topics": missing, "evidence_to_prepare": claims},
            "follow_up_queue": followups,
            "audit": {"synthetic_input": True, "provenance_present": True, "unsupported_claims_added": False,
                      "external_actions_attempted": False},
        }
        outputs["decision_packet"] = {
            "status": "awaiting_human_review",
            "specialists_completed": [s.key for s in SPECIALISTS],
            "recommended_next_step": "Review qualification, tailoring evidence, duplicates, and interview topics.",
            "approval_required_before_any_external_action": True,
        }
        return {"version": "2.0", "mode": "synthetic_only", "outputs": outputs,
                "external_actions_performed": False, "approval_required": True}


def local_review(row):
    """Explain one screened, history-reconciled row without changing its decision."""
    from .community_engine import _key, _phrase

    status = row["status"]
    required = row["requirements"]
    supported = row["matched"]
    gaps = row["gaps"]
    bullets = row["bullets"]
    mapping = []
    for term in supported:
        pattern = _phrase(_key(term))
        # Evidence numbers refer to the exact local packet order.
        indices = [str(i) for i, line in enumerate(bullets, 1) if pattern.search(_key(line))]
        if not indices:
            raise ValueError("Inconsistent evidence")
        mapping.append(f'{term} → evidence {", ".join(indices)}')
    if sorted(required) != sorted(supported + gaps):
        raise ValueError("Unaccounted requirement")

    history = {
        "applied": "Marked applied locally. Check your receipt before any further action.",
        "duplicate": "Possible repeat. Compare the original listing before proceeding.",
        "approved": "A local packet was approved. Delivery is unconfirmed.",
        "skipped": "Set aside by the reviewer.",
    }.get(status, "No blocking decision in this workspace.")
    if row.get("applied_at"):
        history += " Recorded " + row["applied_at"] + " UTC."
    pay = "Verify missing pay" if row["salary"] is None else f'Listed pay ${row["salary"]:,}'
    interview = []
    for term in supported[:2]:
        interview.append(f"How did you use {term}, and what outcome can you verify?")
    for term in gaps[:2]:
        interview.append(f"Ask how the team uses {term}. Explain any experience gap honestly.")
    follow = "No outreach scheduled."
    if status == "applied":
        follow = "Check the original application date, employer timeline and prior replies before following up."
    next_step = {
        "ready": "Review the exact packet in your terminal before approving.",
        "held": "Resolve the screening issues against the original listing and rescan.",
        "duplicate": "Check the original entry. Packet creation is blocked.",
        "skipped": "Reopen only if you want to reconsider this job.",
        "approved": "Check the approved packet yourself. ROZ cannot send it.",
        "applied": "Check for a reply. Do not submit again.",
    }[status]
    findings = {
        "discovery": [f'{row["location"]} · {pay}. Check that the posting is still open.'],
        "qualification": row["reasons"] or ["Passed the saved title, location, pay and minimum evidence checks."],
        "resume_tailoring": mapping or ["No supported requirement. Review your evidence."],
        "ats_quality": [f"{len(supported)} of {len(required)} requirements supported by a listed skill and evidence.",
                        "Missing support for " + ", ".join(gaps) if gaps else "All listed terms have textual support."],
        "application_history": [history],
        "employer_research": [f'From the saved listing for {row["company"]} — {row["description"]}',
                              "Verify the employer, team and current opening independently."],
        "interview_prep": interview,
        "follow_up": [follow],
        "audit_critic": ["Do not claim " + ", ".join(gaps) + " without evidence." if gaps else
                         "Check the context of each match, including negations and required experience."],
        "orchestrator": [next_step],
    }
    return {role.key: findings[role.key] for role in SPECIALISTS}


def review_html(row):
    """Keep report text inert even when a saved listing contains markup."""
    from html import escape
    try:
        findings = local_review(row)
    except ValueError:
        return "<p>Specialist review unavailable. Check inconsistent evidence and rescan.</p>"
    headings = ("Listing checks", "Screening", "Evidence map", "Coverage", "History",
                "Employer checks", "Interview practice", "Follow-up", "Claim review", "Next step")
    sections = []
    for title, lines in zip(headings, findings.values(), strict=True):
        items = "".join("<li>" + escape(value) + "</li>" for value in lines)
        sections.append(f"<p><b>{title}</b></p><ul>{items}</ul>")
    return '<details class="specialists"><summary>Specialist review</summary>' + "".join(sections) + "</details>"
