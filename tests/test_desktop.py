"""Only disposable fictional profiles and jobs."""
import tempfile
import unittest
from pathlib import Path

from roz_runner.desktop import (Blocked, confirm_decision, dollars, prepare_decision,
                                profile_at, profile_from, refresh, save_job, save_profile)
from roz_runner.community_example import JOBS
from roz_runner.community_store import saved_jobs


class DesktopTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve() / "fictional"
        self.answers = dict(roles="Data Analyst", locations="Remote", minimum_salary="$70,000",
                            skills="SQL\nPython", evidence="Made SQL reports.\nTested Python tools.")
        self.profile = profile_from(self.answers)

    def start(self):
        save_profile(self.folder, self.profile, None)
        save_job(self.folder, JOBS[0])

    def test_empty_start(self):
        self.assertFalse(self.folder.exists())
        save_profile(self.folder, self.profile, None)
        self.assertEqual(profile_at(self.folder)["minimum_salary"], 70000)
        self.assertEqual(refresh(self.folder), [])
        with self.assertRaises(Blocked):
            save_profile(self.folder, self.profile, None)

    def test_invalid_draft(self):
        for value in ["1,2", "5k", "-1", "0.5", ""]:
            with self.assertRaises(Blocked):
                dollars(value)
        with self.assertRaises(ValueError):
            profile_from(dict(self.answers, evidence=""))
        self.assertFalse(self.folder.exists())

    def test_review_and_reopen(self):
        self.start()
        self.assertEqual(refresh(self.folder)[0]["status"], "ready")
        report = (self.folder / "Roz-Studio.html").read_text(encoding="utf8")
        self.assertIn("Specialist review", report)
        self.assertIn("Made SQL reports.", report)
        self.assertNotIn("Grove Transit", report)
        pending = prepare_decision(self.folder, "review", "harbor")
        for wrong in ("", "APPROVE other"):
            with self.assertRaises(Blocked):
                confirm_decision(self.folder, "review", "harbor", pending, wrong)
        self.assertFalse(list(self.folder.glob("packet-*")))
        name = confirm_decision(self.folder, "review", "harbor", pending, "APPROVE harbor")
        self.assertTrue((self.folder / name).is_file())
        self.assertEqual(refresh(self.folder)[0]["status"], "approved")
        save_profile(self.folder, dict(self.profile, minimum_salary=120000), self.profile)
        self.assertEqual(refresh(self.folder)[0]["status"], "held")
        with self.assertRaises(Blocked):
            prepare_decision(self.folder, "review", "harbor")

    def test_stale_edit_and_stale_approval(self):
        self.start()
        pending = prepare_decision(self.folder, "review", "harbor")
        changed = dict(JOBS[0], salary=94000)
        save_job(self.folder, changed, JOBS[0])
        with self.assertRaises(Blocked):
            save_job(self.folder, JOBS[0], JOBS[0])
        with self.assertRaises(Blocked):
            confirm_decision(self.folder, "review", "harbor", pending, "APPROVE harbor")
        self.assertEqual(saved_jobs(self.folder), [changed])
        self.assertFalse(list(self.folder.glob("packet-*")))
        save_profile(self.folder, dict(self.profile, minimum_salary=80000), self.profile)
        with self.assertRaises(Blocked):
            save_profile(self.folder, self.profile, self.profile)

    def test_csv_preserved(self):
        self.start()
        (self.folder / "jobs.json").rename(self.folder / "old.json")
        csv = self.folder / "jobs.csv"
        csv.write_text("id,company,title,location,salary,description,requirements\n")
        with self.assertRaises(Blocked):
            save_job(self.folder, JOBS[0])
        self.assertFalse((self.folder / "jobs.json").exists())
