import unittest

from roz_runner.specialist_agents import RozAgentInputError, RozAgentOrchestrator


class RozAgent20Tests(unittest.TestCase):
    def setUp(self):
        self.fixture = {
            "mode": "synthetic",
            "today": "2027-01-01",
            "profile": {"skills": ["SIEM", "incident response"],
                        "verified_claims": ["Led incident response exercises"]},
            "jobs": [{"company": "Example Labs", "title": "SOC Lead",
                      "location": "Remote", "posted_at": "2027-01-01",
                      "requirements": ["SIEM", "cloud security", "incident response"]}],
            "applications": [{"company": "Example Labs", "title": "SOC Lead",
                              "status": "submitted"}],
            "employer_facts": ["Fictional employer; synthetic profile only"],
        }

    def test_plan_exposes_ten_specialists_and_blocks_external_actions(self):
        plan = RozAgentOrchestrator().plan()
        self.assertEqual(len(plan["specialists"]), 10)
        self.assertEqual(plan["mode"], "synthetic_only")
        self.assertTrue(plan["approval_required"])
        self.assertTrue(all(v == "blocked" for v in plan["external_actions"].values()))

    def test_all_ten_specialists_run_and_packet_waits_for_human(self):
        result = RozAgentOrchestrator().run(self.fixture)
        self.assertEqual(len(result["outputs"]["decision_packet"]["specialists_completed"]), 10)
        self.assertEqual(result["outputs"]["decision_packet"]["status"], "awaiting_human_review")
        self.assertEqual(result["outputs"]["duplicate_review"][0]["reason"], "same_company_and_title")
        self.assertEqual(result["outputs"]["tailoring_map"]["unverified_requirements"], ["cloud security"])
        self.assertFalse(result["external_actions_performed"])

    def test_rejects_fixture_without_explicit_synthetic_mode(self):
        with self.assertRaises(RozAgentInputError):
            RozAgentOrchestrator().run({"jobs": []})

    def test_rejects_unknown_fields_to_prevent_data_sprawl(self):
        with self.assertRaises(RozAgentInputError):
            RozAgentOrchestrator().run({"mode": "synthetic", "password": "nope"})

    def test_rejects_malformed_job(self):
        with self.assertRaises(RozAgentInputError):
            RozAgentOrchestrator().run({"mode": "synthetic", "jobs": ["not-an-object"]})


if __name__ == "__main__":
    unittest.main()
