import base64
import hashlib
from html import escape
import re
import unittest

from roz_runner.community_report import render


def example(**changes):
    row = dict(id="demo-1", company="Example Lab", title="Coordinator", location="Remote",
               salary=71000, description="Plan local events.", requirements=["events", "writing"],
               status="ready", score=50, reasons=[], matched=["events"], gaps=["writing"],
               bullets=["Organized four events."])
    return {**row, **changes}


class ReportTests(unittest.TestCase):
    def test_policy_covers_static_content_only(self):
        html = render([example()])
        for directive in ("default-src", "connect-src", "form-action", "base-uri"):
            self.assertIn(f"{directive} 'none'", html)
        self.assertNotRegex(html, r"(?i)<(?:a|form|iframe|img)\b|\b(?:href|src|onclick)=")
        self.assertNotRegex(html, r"innerHTML|fetch\(|localStorage|XMLHttpRequest|WebSocket|sendBeacon")
        for tag in ("style", "script"):
            blocks = re.findall(fr"<{tag}>(.*?)</{tag}>", html, re.S)
            self.assertEqual(len(blocks), 1)
            self.assertIn(f"<{tag}>{blocks[0]}</{tag}>", render([]))
            digest = base64.b64encode(hashlib.sha256(blocks[0].encode()).digest()).decode()
            self.assertIn(f"{tag}-src 'sha256-{digest}'", html)

    def test_job_text_is_inert_and_unknown_fields_excluded(self):
        text = 'A & B "quote" </script><i>literal</i>'
        html = render([example(company=text, title=text, location=text, notes="omit this",
                               description=text, requirements=[text], reasons=[text],
                               matched=[text], gaps=[text], bullets=[text])])
        self.assertNotIn("<i>", html)
        self.assertIn(escape(text.lower()), html)
        self.assertGreaterEqual(html.count(escape(text)), 9)
        self.assertNotIn("omit this", html)

    def test_rank_uses_unique_panel_ids_for_duplicate_jobs(self):
        states = ("ready", "duplicate", "held", "approved", "applied", "skipped")
        html = render(example(status=status) for status in states)
        for rank, status in enumerate(states, 1):
            self.assertIn(f'data-status="{status}"', html)
            self.assertIn(f'<option value="{status}">', html)
            self.assertIn(f'aria-controls="job-{rank}"', html)
            self.assertEqual(html.count(f'id="job-{rank}"'), 1)
        self.assertEqual(html.count("python -ES run_roz.py agent review demo-1"), 1)
        self.assertIn("$71,000", html)
        self.assertIn("Organized four events.", html)
        self.assertIn("self-reported", html)

    def test_custom_workspace_requires_explicit_path(self):
        command = "<code>python -ES run_roz.py agent review demo-1"
        self.assertIn(command + "</code>", render([example()]))
        html = render([example()], custom_workspace=True)
        self.assertIn(command + " --workspace</code>", html)
        self.assertNotIn(command + "</code>", html)
        self.assertIn("original workspace folder path", html)

    def test_review_command_never_accepts_free_text(self):
        for invalid in ("-option", "demo & echo", "demo\nother", "demo/name", "a" * 41):
            with self.assertRaises(ValueError):
                render([example(id=invalid)])

    def test_empty_and_incomplete_results(self):
        self.assertIn("No jobs yet", render([]))
        html = render([example(status="held", reasons=["Check pay"], salary=None, bullets=[])])
        self.assertIn("Salary unknown", html)
        self.assertIn("Check pay", html)
        self.assertIn("No supporting evidence", html)
        self.assertNotIn("agent review", html)
