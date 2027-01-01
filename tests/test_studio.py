import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from roz_runner.autonomy_supervisor import AutonomySupervisor
from roz_runner.community_engine import evaluate
from roz_runner.community_example import PROFILE, JOBS
from roz_runner.specialist_agents import RozAgentOrchestrator, RozAgentInputError
from roz_runner.studio import snapshot_html


def cli(*args):
    return subprocess.check_output([sys.executable, "-ESB", "run_roz.py", *args], timeout=15)


class StudioTests(unittest.TestCase):
    def test_preview_matches_fictional_data(self):
        html = snapshot_html(evaluate(PROFILE, JOBS), demo=True, today="2027-01-01")
        self.assertEqual(html, Path("Roz-Command-Center.html").read_text(encoding="utf8"))
        self.assertEqual(html.count('class="card job '), 6)
        visible = re.sub(r"/\*.*?\*/", "", html, flags=re.S)
        visible, fonts = re.subn(r"url\(data:font/ttf;base64,[A-Za-z0-9+/=]+\)", "", visible)
        self.assertEqual(fonts, 2)
        self.assertNotRegex(visible, r'(?i)<(script|iframe|form|img)\b|https?://|url\(')
        self.assertIn("Review next step", html)
        self.assertEqual(html.count("<summary>Specialist review</summary>"), 6)
        for target in re.findall(r'href="([^"]+)"', html):
            self.assertTrue(target.startswith("#"))
            self.assertEqual(html.count('id="' + target[1:] + '"'), 1)
        self.assertIn("No matching rows", snapshot_html([]))

    def test_escaped_rows(self):
        row = evaluate(PROFILE, JOBS)[0]
        attack = "<script>bad</script>"
        html = snapshot_html([dict(row, company=attack, bullets=[attack], location=attack)])
        self.assertNotIn(attack, html)
        self.assertIn("&lt;script&gt;", html)

    def test_separate_snapshot(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root).resolve()
            folder = Path(root) / "example"
            cli("agent", "init", "--workspace", folder)
            original = (folder / "dashboard.html").read_bytes()
            cli("agent", "studio", "--workspace", folder)
            self.assertEqual(original, (folder / "dashboard.html").read_bytes())
            self.assertIn("Grove Transit", (folder / "Roz-Studio.html").read_text(encoding="utf8"))
            self.assertFalse(list(folder.glob("packet-*")))

    def test_distinct_job_evidence(self):
        roles = [dict(company="Example", title=x, requirements=[x]) for x in ["SQL", "Java"]]
        result = RozAgentOrchestrator().run(dict(mode="synthetic", jobs=roles,
            profile=dict(skills=["SQL"], verified_claims=["Used JavaScript"])))
        first, second = result["outputs"]["qualification"]
        self.assertEqual(first["matched"], ["SQL"])
        self.assertEqual(first["missing"], [])
        self.assertEqual(second["matched"], [])
        self.assertEqual(second["missing"], ["Java"])
        with self.assertRaises(RozAgentInputError):
            RozAgentOrchestrator().run(dict(mode="synthetic", applications=[dict(secret="x")]))

    def test_recovery(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root).resolve()
            supervisor = AutonomySupervisor(root)
            self.assertFalse(supervisor.plan()["safe_to_enable"])
            self.assertEqual(supervisor.run_synthetic(max_steps=1)["next_stage"], "specialists")
            result = AutonomySupervisor(root).run_synthetic()
            self.assertEqual(result["status"], "completed")
            self.assertEqual(result, supervisor.run_synthetic())
            self.assertEqual(supervisor.run_synthetic(run_id="other", max_steps=1)["status"], "interrupted")
            with self.assertRaises(ValueError):
                supervisor.run_synthetic(run_id="../unsafe")

    def test_demo_commands(self):
        self.assertFalse(json.loads(cli("autonomy", "plan"))["safe_to_enable"])
        self.assertEqual(len(json.loads(cli("autonomy", "specialists"))["specialists"]), 10)
        result = json.loads(cli("autonomy", "run"))
        self.assertFalse(result["external_actions_performed"])
        self.assertTrue(result["approval_required"])
        self.assertEqual(len(result["screening"]), 6)
        self.assertEqual(result["outputs"]["decision_packet"]["status"], "awaiting_human_review")

    def test_priority_is_advisory(self):
        from roz_runner.fit import priority
        job = dict(description="Required: analysis. Preferred: drawing.", salary=90000)
        self.assertIsNone(priority(job, ["analysis"], None)["score"])
        result = priority(job, ["analysis"], 4)
        self.assertIn("drawing", result["missing"]["preferred"])
        self.assertEqual(result["points"]["freshness"], 13)
        self.assertEqual(result["points"]["pay"], 6)
        self.assertEqual(sum(result["points"].values()), result["score"])
