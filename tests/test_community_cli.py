"""Exercise only temporary, fictional workspaces and the manual approval boundary."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from roz_runner import community_cli as cli
from roz_runner.community_engine import evaluate
from roz_runner.community_example import PROFILE, JOBS
from roz_runner.community_report import render
from roz_runner.community_store import initialize, workspace, Blocked

ROOT = Path(__file__).resolve().parents[1]


class CommunityWorkflowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve() / "demo folder"
        self.jobs = self.folder / "jobs.json"
        self.dashboard = self.folder / "dashboard.html"
        self.invoke("init")

    def invoke(self, *args, confirm=None, expected=0):
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output), \
                patch("sys.stdin.isatty", return_value=confirm is not None), \
                patch.object(output, "isatty", return_value=True), \
                patch("builtins.input", side_effect=confirm if callable(confirm) else None,
                      return_value=confirm) as prompt:
            result = cli.main([*args, "--workspace", str(self.folder)])
            if confirm is None:
                prompt.assert_not_called()
        self.assertEqual(result, expected, output.getvalue())
        return output.getvalue()

    def change(self):
        self.jobs.write_text(json.dumps([dict(JOBS[0], salary=107000)]), encoding="utf-8")

    def statuses(self):
        return {row["id"]: row["status"] for row in cli.scan(self.folder)}

    def test_example_and_workspace_separation(self):
        preview = (ROOT / "Roz-Community.html").read_text(encoding="utf-8")
        self.assertEqual(render(evaluate(PROFILE, JOBS)), preview)
        custom = self.dashboard.read_text(encoding="utf-8")
        self.assertIn("review harbor --workspace", custom)
        self.assertNotIn(str(self.folder), custom)
        self.assertIn("3 ready", self.invoke("scan"))
        self.invoke("init", expected=2)
        self.assertEqual(self.dashboard.read_text(encoding="utf-8"), custom)
        with self.assertRaises(Blocked):
            workspace(ROOT / "inside-source")
        other = self.folder.parent / "separate"
        initialize(other)
        self.invoke("review", "harbor", confirm="APPROVE harbor")
        self.assertEqual(cli.scan(other)[0]["status"], "ready")

    def test_no_unattended_decisions_or_live_mode(self):
        self.invoke("review", "harbor", expected=2)
        for job in ["orchard", "harbor-copy", "unknown"]:
            self.invoke("review", job, confirm="APPROVE " + job, expected=2)
        self.invoke("review", "harbor", confirm="APPROVE studio")
        self.invoke("review", "harbor", confirm="")
        self.invoke("applied", "harbor", confirm="APPLIED harbor", expected=2)
        self.invoke("packet", "harbor", expected=2)
        self.assertEqual(self.invoke("history"), "")
        self.assertFalse(list(self.folder.glob("packet-*")))
        for args in (["submit", "harbor"], ["review", "harbor", "--yes"],
                     ["review", "harbor", "--workspace"]):
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                cli.main(args)

    def test_manual_decision_and_persistent_duplicate_block(self):
        output = self.invoke("review", "harbor", confirm="APPROVE harbor")
        packet, = self.folder.glob("packet-*.txt")
        text = packet.read_text(encoding="utf-8")
        self.assertIn(text, output)
        self.assertIn(PROFILE["evidence"][0], text)
        self.assertNotIn(PROFILE["evidence"][-1], text)
        self.assertEqual(self.statuses()["harbor"], "approved")
        self.invoke("packet", "harbor")
        self.invoke("applied", "harbor", confirm="APPLIED harbor")
        self.assertIn("harbor applied", self.invoke("history"))
        self.assertEqual(self.statuses()["harbor"], "applied")
        self.invoke("reopen", "harbor", confirm="REOPEN harbor", expected=2)
        self.jobs.write_text(json.dumps([dict(JOBS[0], id="relisted")]), encoding="utf-8")
        self.assertEqual(self.statuses()["relisted"], "duplicate")
        self.invoke("review", "relisted", confirm="APPROVE relisted", expected=2)

    def test_skip_reopen_and_revoke(self):
        for command, phrase, status in (
                ("skip", "SKIP", "skipped"), ("reopen", "REOPEN", "ready"),
                ("review", "APPROVE", "approved"), ("reopen", "REOPEN", "ready")):
            self.invoke(command, "grove", confirm=phrase + " grove")
            self.assertEqual(self.statuses()["grove"], status)
        self.invoke("packet", "grove", expected=2)
        self.assertIn("grove reopened", self.invoke("history"))

    def test_edit_while_reviewing_fails_closed(self):
        def change_job(_):
            self.change()
            return "APPROVE harbor"
        self.invoke("review", "harbor", confirm=change_job, expected=2)
        self.assertEqual(self.invoke("history"), "")
        self.assertFalse(list(self.folder.glob("packet-*")))

    def test_denied_export_still_expires_changed_input(self):
        self.invoke("review", "harbor", confirm="APPROVE harbor")
        self.change()
        self.invoke("packet", "harbor", expected=2)
        self.jobs.write_text(json.dumps(JOBS), encoding="utf-8")
        self.assertEqual(self.statuses()["harbor"], "ready")
        self.assertIn("harbor expired", self.invoke("history"))

    def test_profile_edits_and_removal_require_new_approval(self):
        self.invoke("review", "harbor", confirm="APPROVE harbor")
        (self.folder / "profile.json").write_text(
            json.dumps(dict(PROFILE, minimum_salary=72000)), encoding="utf-8")
        self.assertEqual(self.statuses()["harbor"], "ready")
        self.invoke("review", "harbor", confirm="APPROVE harbor")
        self.jobs.write_text("[]", encoding="utf-8")
        self.assertEqual(self.statuses(), {})
        self.jobs.write_text(json.dumps(JOBS), encoding="utf-8")
        self.assertEqual(self.statuses()["harbor"], "ready")

    def test_bad_inputs_preserve_last_usable_snapshot(self):
        before = self.dashboard.read_bytes()
        for broken in [b'[{"id":"first","id":"second"}]', b'[', b'['*1500, b'\xff',
                       b' ' * (2 * 1024 * 1024 + 1)]:
            self.jobs.write_bytes(broken)
            self.invoke("scan", expected=2)
            self.assertEqual(self.dashboard.read_bytes(), before)
        self.change()
        self.invoke("scan")
        self.assertNotEqual(self.dashboard.read_bytes(), before)

    def test_watch_recovers_and_stops_without_approval(self):
        self.jobs.write_text("[", encoding="utf-8")
        pauses = []
        def pause(seconds):
            pauses.append(seconds)
            if len(pauses) == 1:
                self.change()
            else:
                raise KeyboardInterrupt
        with patch.object(cli.time, "sleep", side_effect=pause):
            output = self.invoke("watch", "--interval", "2", expected=130)
        self.assertIn("Invalid JSON", output)
        self.assertIn("1 ready", output)
        self.assertEqual(pauses, [2, 2])
        self.assertEqual(self.invoke("history"), "")
        self.assertFalse(list(self.folder.glob("packet-*")))
        self.invoke("watch", "--interval", "0", expected=2)

    def test_tracker_cannot_be_silently_reinitialized(self):
        (self.folder / "tracker.sqlite3").rename(self.folder / "moved.sqlite3")
        self.invoke("scan", expected=2)
        self.assertFalse((self.folder / "tracker.sqlite3").exists())

    def test_local_analysis_is_specific_and_never_approves(self):
        from roz_runner.specialist_agents import SPECIALISTS
        result = self.invoke("analyze", "grove")
        for role in SPECIALISTS:
            self.assertIn(role.key.replace("_", " ").title(), result)
        self.assertIn("Tableau", result)
        self.assertIn("SQL → evidence", result)
        self.assertNotIn("Harbor & Pine", result)
        self.assertIn("Packet creation is blocked", self.invoke("analyze", "harbor-copy"))
        self.assertIn("Resolve the screening issues", self.invoke("analyze", "ferry"))
        self.invoke("analyze", "unknown", expected=2)
        self.assertEqual(self.invoke("history"), "")
        self.assertFalse(list(self.folder.glob("packet-*")))

    def test_csv_and_history(self):
        self.jobs.rename(self.folder / "unused.json")
        csv = self.folder / "jobs.csv"
        header = "id,company,title,location,salary,description,requirements\n"
        line = 'demo,"Sky, Inc",Data Analyst,Remote,90000,"Weekly, <script>bad</script>",SQL|Rust\n'
        csv.write_text(header + line, encoding="utf-8-sig")
        result = self.invoke("analyze", "demo")
        self.assertIn("Sky, Inc", result)
        self.assertIn("Missing support for Rust", result)
        self.invoke("scan")
        self.invoke("studio")
        for path in [self.dashboard, self.folder / "Roz-Studio.html"]:
            page = path.read_text(encoding="utf-8")
            self.assertIn("Specialist review", page)
            self.assertIn("&lt;script&gt;bad", page)
            self.assertNotIn("<script>bad", page)

        def edit(_):
            csv.write_text(header + line.replace("90000", "91000"), encoding="utf-8")
            return "APPROVE demo"

        self.invoke("review", "demo", confirm=edit, expected=2)
        self.assertFalse(list(self.folder.glob("packet-*")))
        self.invoke("review", "demo", confirm="APPROVE demo")
        self.invoke("applied", "demo", confirm="APPLIED demo")
        self.assertIn(" UTC.", self.invoke("analyze", "demo"))
        csv.write_text(header + line.replace("demo,", "other,"), encoding="utf-8")
        self.assertIn("duplicate", self.invoke("analyze", "other"))
        self.invoke("review", "other", confirm="APPROVE other", expected=2)

    def test_csv_conflicts_and_errors_preserve_dashboard(self):
        original = self.dashboard.read_bytes()
        csv = self.folder / "jobs.csv"
        header = "id,company,title,location,salary,description,requirements\n"
        csv.write_text(header, encoding="utf8")
        self.assertIn("only one", self.invoke("scan", expected=2))
        self.jobs.rename(self.folder / "unused.json")
        for invalid in ["bad", header + "bad", header + '"unclosed',
                        header + "one,Test,Analyst,Remote,1.2,Notes,SQL",
                        header + "one,Test,Analyst,Remote,90000,Notes,SQL|"]:
            csv.write_text(invalid, encoding="utf8")
            self.invoke("scan", expected=2)
            self.assertEqual(original, self.dashboard.read_bytes())
        csv.write_text(header + "one,Test,Data Analyst,Remote,,Notes,SQL", encoding="utf8")
        self.assertIn("held", self.invoke("analyze"))
        self.invoke("review", "one", confirm="APPROVE one", expected=2)

    def test_local_analysis_expires_changed_approval(self):
        self.invoke("review", "harbor", confirm="APPROVE harbor")
        self.change()
        self.invoke("analyze")
        self.assertIn("harbor expired", self.invoke("history"))
        self.invoke("packet", "harbor", expected=2)
