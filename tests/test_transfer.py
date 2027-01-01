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

    def test_suggest_latest_standard_export(self):
        from roz_runner.transfer import suggest_source
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp).resolve()
            self.assertIsNone(suggest_source(base, None))
            initial = base / "Roz Studio" / "Roz-Personal.html"
            initial.parent.mkdir()
            initial.touch()
            self.assertEqual(suggest_source(base, base), initial)
            old = base / "Roz-encrypted-backup.json"
            old.touch()
            os.utime(old, (1000000000, 1000000000))
            latest = base / "Roz-encrypted-backup (1).json"
            latest.touch()
            (base / "Roz-encrypted-backup-ignore.json").touch()
            self.assertEqual(suggest_source(base, base), latest)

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
                if ext == ".json":
                    self.verify_desktop(path)

    def verify_desktop(self, path):
        import tkinter as tk
        from unittest.mock import patch
        from roz_runner.desktop import Desktop
        folder = path.parent / "fiction"
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        app = Desktop(root, folder)

        def click(label):
            button, = [item for item in app.bar.winfo_children() if item.cget("text") == label]
            button.invoke()

        def texts(widget):
            if isinstance(widget, tk.Text):
                yield widget
            for child in widget.winfo_children():
                yield from texts(child)

        with patch("roz_runner.transfer.suggest_source", return_value=path), \
                patch("tkinter.messagebox.askyesnocancel", return_value=True), \
                patch("tkinter.simpledialog.askstring", return_value="fictional exercise"), \
                patch("tkinter.messagebox.showerror") as errors:
            for decision in ("Discard draft", "Approve profile"):
                click("Import Onboarding 2.0")
                next(texts(app.body)).insert("1.0", "Remote")
                click("Review import")
                click("Preview changes")
                self.assertFalse(folder.exists())
                click(decision)
                errors.assert_not_called()
                if decision == "Discard draft":
                    self.assertFalse(folder.exists())
            result = json.loads((folder / "profile.json").read_text())
            self.assertEqual(result["skills"], ["SQL"])
            self.assertEqual(result["locations"], ["Remote"])
            self.assertEqual(result["minimum_salary"], 80000)
            self.assertEqual(json.loads((folder / "jobs.json").read_text()), [])
            self.assertFalse(list(folder.glob("packet-*")))
