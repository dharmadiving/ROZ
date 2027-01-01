import json
import os
from pathlib import Path
import tempfile
import unittest

from roz_runner.community_store import Blocked
from roz_runner.desktop import profile_from
from roz_runner.transfer import map_answers, read_envelope, unlock


class TransferTests(unittest.TestCase):
    def test_only_matching_fields(self):
        answers, rules = map_answers({"p": dict(roles="Analyst; analyst", city="Sample Town",
            salary=80000, skills="SQL,Python", experience="Tested SQL.", leadership="Led reviews.",
            rules="Confirm where to work", name="Excluded", phone="Excluded"),
            "jobs": ["Excluded"], "approved": True})
        self.assertNotIn("Excluded", str(answers))
        self.assertEqual(answers["locations"], "")
        self.assertIn("Confirm", rules)
        answers["locations"] = "Remote"
        self.assertEqual(profile_from(answers), dict(roles=["Analyst"], locations=["Remote"],
            minimum_salary=80000, skills=["SQL","Python"], evidence=["Tested SQL.", "Led reviews."]))

    def test_invalid_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp).resolve() / "example.json"
            for text in ["{}", "not JSON", '{"s":"x","i":"","d":""}']:
                path.write_text(text)
                with self.assertRaises(ValueError):
                    read_envelope(path)

    def test_edited_provider_is_blocked(self):
        from tools import release
        with self.assertRaises(ValueError):
            release.check("roz_runner/windows_gcm.py", "import ctypes")

    @unittest.skipUnless(os.name == "nt", "Windows system provider")
    def test_native_authenticated_import(self):
        # Fixed fictional Web Crypto compatibility vector.
        data = {'s': 'AAECAwQFBgcICQoLDA0ODw==', 'i': 'AAECAwQFBgcICQoL', 'd': 'EtDaeLhdNu+bq4Tj5IBF+ue6fGsDcUM8pEmndAyARKQWI0Ayp5+eYv9/MkKzBKC+fs5nhrxvCW3B8pJgCDlbPVLU3TH9inQAb4+yGmdIt+LAgA7BrnAZ4kn/KOKG9Kxb+JRyuQ=='}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp).resolve() / "example.json"
            for ext in (".json", ".html"):
                path = path.with_suffix(ext)
                source = json.dumps(data)
                if ext == ".html":
                    source = "<script>const seed=" + source + ";</script>"
                path.write_text(source)
                answers, _ = unlock(path, "fictional exercise")
                self.assertEqual(answers["skills"], "SQL")
                with self.assertRaises(Blocked):
                    unlock(path, "incorrect")
                self.assertEqual(path.read_text(), source)
                self.assertEqual(len(list(path.parent.glob("profile.json"))), 0)
