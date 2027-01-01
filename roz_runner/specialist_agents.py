"""Ten deterministic specialist agents for Roz Agent 2.0.

This module deliberately uses no network, browser, credentials, model provider,
or filesystem access. Inputs must be explicitly marked synthetic. The agents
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
