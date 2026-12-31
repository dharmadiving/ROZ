"""Pure, deterministic screening for a single community inbox snapshot.

A match is textual support for a skill label. It is never a qualification
decision, permission to export a draft, or an instruction to apply.
"""
from fractions import Fraction
import re
import unicodedata

_PROFILE = {"roles", "locations", "minimum_salary", "skills", "evidence"}
_JOB = {"id", "company", "title", "location", "salary", "description", "requirements"}
_PRIORITY = {"ready": 0, "held": 1, "duplicate": 2}


def _key(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def identity(job):
    """Comparable posting identity for validated rows, independent of source ID."""
    return tuple(_key(job[field]) for field in ("company", "title", "location"))


def _text(value, limit):
    if not isinstance(value, str) or len(value) > limit or not value.strip():
        raise ValueError("Expected a nonempty string within the field length limit.")
    if any(unicodedata.category(c) in {"Cc", "Cf", "Cs", "Zl", "Zp"} for c in value):
        raise ValueError("Use single lines without control or formatting characters.")


def _phrases(values, count, limit=100):
    if not isinstance(values, list) or not 1 <= len(values) <= count:
        raise ValueError("Expected a nonempty list within the item limit.")
    for value in values:
        _text(value, limit)
    keys = [_key(value) for value in values]
    if len(set(keys)) != len(values):
        raise ValueError("Remove repeated phrases within a list.")
    return keys


def _salary(value, minimum):
    if type(value) is not int or not minimum <= value <= 10_000_000:
        raise ValueError("Expected a whole annual salary within the allowed range.")


def _validate_job(job):
    if not isinstance(job, dict) or job.keys() != _JOB:
        raise ValueError("Check the required job fields and remove any extra fields.")
    if not isinstance(job["id"], str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", job["id"]):
        raise ValueError("Use a lowercase job ID starting with a letter, up to 40 letters, digits or hyphens.")
    for field in ("company", "title", "location"):
        _text(job[field], 160)
    _text(job["description"], 4000)
    if job["salary"] is not None:
        _salary(job["salary"], 1)
    return _phrases(job["requirements"], 40)


def _phrase(label):
    # Literal labels with word boundaries. Keep C distinct from C++ and C#.
    return re.compile(r"(?<!\w)" + re.escape(label) + r"(?![\w+#])")


def _review(job, labels, roles, locations, floor, evidence, support, duplicate):
    reasons = []
    if duplicate:
        reasons.append("Possible duplicate of " + duplicate + ". Check the original posting.")
    if not any(pattern.search(_key(job["title"])) for pattern in roles):
        reasons.append("Title is outside your target roles.")
    if not any(pattern.search(_key(job["location"])) for pattern in locations):
        reasons.append("Location is outside your preferences.")
    if job["salary"] is None:
        reasons.append("Verify the missing annual salary.")
    elif job["salary"] < floor:
        reasons.append("Salary is below your minimum.")

    matched, gaps = [], []
    hits = {}
    for label, original in zip(labels, job["requirements"]):
        indices = support.get(label, ())
        (matched if indices else gaps).append(original)
        for index in indices:
            hits[index] = hits.get(index, 0) + 1
    if not matched:
        reasons.append("No requirement matches both a listed skill and an evidence line.")
    # Preserve supplied text exactly, with the broadest supporting lines first.
    bullets = [evidence[i] for i in sorted(hits, key=lambda i: (-hits[i], i))]
    return {
        **job,
        "requirements": list(job["requirements"]),
        "status": "duplicate" if duplicate else "held" if reasons else "ready",
        "reasons": reasons,
        "matched": matched,
        "gaps": gaps,
        "score": round(100 * len(matched) / len(labels)),
        "bullets": bullets,
    }


def _rank(row):
    # Compare exact fractions before rounding the displayed percentage.
    coverage = Fraction(len(row["matched"]), len(row["requirements"]))
    return _PRIORITY[row["status"]], -coverage, -(row["salary"] or 0), row["id"]


def evaluate(profile, jobs):
    """Return ranked rows without mutating the inputs or consulting external state."""
    if not isinstance(profile, dict) or profile.keys() != _PROFILE:
        raise ValueError("Check the required profile fields and remove any extra fields.")
    if not isinstance(jobs, list) or len(jobs) > 500:
        raise ValueError("Provide a list of up to 500 jobs.")
    _salary(profile["minimum_salary"], 0)
    roles = [_phrase(value) for value in _phrases(profile["roles"], 20)]
    locations = [_phrase(value) for value in _phrases(profile["locations"], 20)]
    skills = _phrases(profile["skills"], 100)
    evidence = _phrases(profile["evidence"], 40, 400)
    support = {}
    for skill in skills:
        pattern = _phrase(skill)
        support[skill] = [i for i, line in enumerate(evidence) if pattern.search(line)]

    rows, seen_ids, first = [], {}, {}
    for job in jobs:
        labels = _validate_job(job)
        if seen_ids.setdefault(job["id"], job) != job:
            raise ValueError("A job ID refers to conflicting postings. Assign distinct IDs.")
        key = identity(job)
        rows.append(_review(job, labels, roles, locations, profile["minimum_salary"],
                            profile["evidence"], support, first.get(key)))
        first.setdefault(key, job["id"])
    return sorted(rows, key=_rank)
