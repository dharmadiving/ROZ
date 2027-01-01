"""Explainable offline evidence mapping. Lexical matches require human review."""
import re


STOP = set("the and for from have with work this that our your you are required requirements must experience preferred minimum qualifications years year strong skills such ability knowledge plus nice hands working will should".split())


def terms(text):
    text = re.sub(r"\b(incident response|threat hunting|security operations|risk management|machine learning)\b",
                  lambda m: m.group().replace(" ", "_"), text, flags=re.I)
    return {w.replace("_", " ") for w in re.findall(r"[a-z0-9_]{3,}", text.casefold())} - STOP


def requirements(text):
    groups = {"required": set(), "preferred": set(), "other": set()}
    section = "other"
    for line in re.split(r"[\n.!?;]+", text.casefold()):
        kind = section
        if re.search(r"\b(preferred|nice to have|bonus|a plus|optional|not required)\b", line):
            kind = "preferred"
        elif re.search(r"\b(required|must|minimum|mandatory|requirements)\b", line):
            kind = "required"
        elif "responsibilities" in line:
            kind = "other"
        if ":" in line or len(line.split()) <= 2:
            section = kind
        groups[kind].update(terms(line))
    groups["preferred"] -= groups["required"]
    groups["other"] -= groups["required"] | groups["preferred"]
    return groups


def evidence(groups, paragraphs):
    words = [terms(p) for p in paragraphs]
    return {kind: {term: [i for i, row in enumerate(words, 1) if term in row]
                   for term in sorted(group)} for kind, group in groups.items()}


def priority(job, skills, age):
    groups = requirements(job.get("description", ""))
    groups["other"].update(terms(job.get("title", "")) - groups["required"] - groups["preferred"])
    known = terms(" ".join(skills))
    weights = {"required": 4, "preferred": 2, "other": 1}
    total = sum(weights[k] * len(v) for k, v in groups.items())
    matched = sum(weights[k] * len(v & known) for k, v in groups.items())
    pay = job.get("salary")
    if pay is None or age is None:
        return {"score": None, "matched": sorted(set.union(*groups.values()) & known),
                "missing": {k: sorted(v - known) for k, v in groups.items()}}
    if type(pay) is not int or type(age) is not int or min(pay, age) < 0:
        raise ValueError("Expected nonnegative salary and posting age")
    points = {"coverage": round(70 * matched / total) if total else 0,
              "freshness": max(0, 15 - age // 2), "pay": min(15, int(pay / 15000))}
    return {"score": sum(points.values()), "points": points,
            "missing": {k: sorted(v - known) for k, v in groups.items()},
            "matched": sorted(set.union(*groups.values()) & known)}
