"""Fictional, offline tests for community screening."""
from copy import deepcopy
import unittest

from roz_runner.community_engine import evaluate, identity


PROFILE = {
    "roles": ["analyst", "Data Scientist"],
    "locations": ["Remote", "Example City"],
    "minimum_salary": 70000,
    "skills": ["SQL", "Python", "Go", "Statistics", "C", "C++", "Data visualization"],
    "evidence": [
        "Wrote SQL reports.",
        "Tested Python and SQL pipelines.",
        "Built a Google Sheets chart with Spreadsheets.",
        "Taught C++ classes.",
        "Delivered data visualization workshops.",
    ],
}
JOB = {
    "id": "reporting-1",
    "company": "Sample Studio",
    "title": "Reporting Analyst",
    "location": "Remote (US)",
    "salary": 78000,
    "description": "Build sample reports.",
    "requirements": ["Python", "SQL"],
}


class EngineTests(unittest.TestCase):
    def test_rank_by_exact_coverage_then_salary_then_id(self):
        rows = [
            dict(JOB, id="high", company="High", salary=100000),
            dict(JOB, id="also-high", company="High B", salary=100000),
            JOB,
            dict(JOB, id="partial", company="Partial", salary=200000,
                 requirements=["Python", "SQL", "Statistics"]),
            dict(JOB, id="hold", company="Missing", salary=None),
        ]
        ranked = evaluate(PROFILE, rows)
        self.assertEqual([row["id"] for row in ranked],
                         ["also-high", "high", "reporting-1", "partial", "hold"])
        self.assertEqual(ranked[3]["score"], 67)
        self.assertEqual(ranked[3]["status"], "ready")
        self.assertEqual(ranked[3]["gaps"], ["Statistics"])
        self.assertEqual(ranked, evaluate(PROFILE, list(reversed(rows))))

    def test_bullets_only_from_evidence_with_both_skill_and_label(self):
        job = dict(JOB, description="Claim five years of experience.",
                   requirements=["sql", "PYTHON", "Spreadsheets", "Statistics", "Data  visualization"])
        profile_copy, job_copy = deepcopy(PROFILE), deepcopy(job)
        row, = evaluate(PROFILE, [job])
        self.assertEqual(row["matched"], ["sql", "PYTHON", "Data  visualization"])
        self.assertEqual(row["gaps"], ["Spreadsheets", "Statistics"])
        self.assertEqual(row["bullets"], [PROFILE["evidence"][i] for i in (1, 0, 4)])
        self.assertEqual(row["score"], 60)
        self.assertFalse(row["reasons"])
        for key, value in job.items():
            self.assertEqual(row[key], value)
        self.assertEqual(PROFILE, profile_copy)
        self.assertEqual(job, job_copy)

    def test_literal_phrase_boundaries_and_empty_matches(self):
        row, = evaluate(PROFILE, [dict(JOB, requirements=["C", "Go", "SQL server"])])
        self.assertEqual(row["status"], "held")
        self.assertEqual(row["score"], 0)
        self.assertFalse(row["bullets"])
        self.assertEqual(row["gaps"], ["C", "Go", "SQL server"])
        cpp, = evaluate(PROFILE, [dict(JOB, requirements=["C++"])])
        self.assertEqual(cpp["matched"], ["C++"])
        self.assertEqual(cpp["bullets"], ["Taught C++ classes."])
        for field, text in (("roles", ".*"), ("locations", "(a+)+$")):
            row, = evaluate(dict(PROFILE, **{field: [text]}), [JOB])
            self.assertEqual(row["status"], "held")

    def test_screening_and_salary_boundary(self):
        accepted, = evaluate(PROFILE, [dict(JOB, title="Senior DATA   SCIENTIST",
                                           location="example city, US", salary=70000)])
        self.assertEqual(accepted["status"], "ready")
        for mismatch in ({"title": "Psychoanalyst"}, {"location": "Remotely"},
                         {"salary": None}, {"salary": 69999}):
            row, = evaluate(PROFILE, [dict(JOB, **mismatch)])
            self.assertEqual(row["status"], "held")
            self.assertEqual(len(row["reasons"]), 1)

    def test_first_copy_owns_identity_even_if_later_copy_has_higher_pay(self):
        other = dict(JOB, id="a", company=" SAMPLE   STUDIO ", location="remote (us)",
                     title="REPORTING ANALYST", salary=150000)
        self.assertEqual(identity(JOB), identity(other))
        for original in (JOB, dict(JOB, salary=None)):
            rows = evaluate(PROFILE, [original, dict(original), other])
            self.assertEqual(rows[0]["status"], "held" if original["salary"] is None else "ready")
            self.assertEqual(rows[0]["id"], original["id"])
            self.assertEqual([row["status"] for row in rows[1:]], ["duplicate", "duplicate"])
            for duplicate in rows[1:]:
                self.assertIn(original["id"], duplicate["reasons"][0])
        with self.assertRaises(ValueError):
            evaluate(PROFILE, [JOB, dict(JOB, salary=200000)])

    def test_strict_schema_and_limits(self):
        self.assertEqual(evaluate(PROFILE, []), [])
        for invalid in (None, {}, dict(PROFILE, minimum_salary=False), dict(PROFILE, minimum_salary=-1),
                        dict(PROFILE, roles=[]), dict(PROFILE, locations=["Remote", "REMOTE "]),
                        dict(PROFILE, evidence=["line"] * 41), dict(PROFILE, skills=["x" * 101]),
                        dict(PROFILE, evidence=["x" * 401]), dict(PROFILE, enabled=True)):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                evaluate(invalid, [JOB])
        for invalid in (None, {}, [None], [JOB] * 501, [dict(JOB, auto_submit=True)]):
            with self.assertRaises(ValueError):
                evaluate(PROFILE, invalid)

    def test_malformed_postings_fail_closed_without_echoing_inputs(self):
        for key, values in {
            "id": ["Upper", "2job", "a/b", "a" * 41, None, "bad\n"],
            "salary": [0, -1, True, "100000", float("nan"), 10_000_001],
            "company": [" ", "\x1b[31m", "\u2066", "x" * 161],
            "description": ["x" * 4001, "x\u2028y", "x\u202ey", "x\ud800y", "x\ny"],
            "requirements": [[" "], "SQL", [], ["A", "a"], [{}], list(map(str, range(41)))],
        }.items():
            for value in values:
                with self.subTest(key=key, value=value), self.assertRaises(ValueError) as error:
                    evaluate(PROFILE, [dict(JOB, title="Secret Title", **{key: value})])
                self.assertNotIn("Secret Title", str(error.exception))
