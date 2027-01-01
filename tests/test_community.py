import base64
import hashlib
import re
import unittest
from pathlib import Path
from tools import release

ROOT = Path(__file__).resolve().parents[1]


class CommunityTests(unittest.TestCase):
    def test_repository_name(self):
        self.assertEqual((ROOT / "README.md").read_text(encoding="utf8").splitlines()[0], "# ROZ")
        self.assertIn("ROZ-" + (ROOT / "VERSION").read_text().strip() + ".zip",
                      (ROOT / "tools/release.py").read_text())

    def test_static_pages(self):
        for name in ('Roz-Community.html', 'Roz-Offline.html', 'Roz-Local-Check.html'):
            html = (ROOT / name).read_text(encoding='utf8')
            for rule in ("default-src 'none'", "connect-src 'none'", "form-action 'none'"):
                self.assertIn(rule, html)
            scripts = re.findall(r'<script>(.*?)</script>', html, re.S)
            self.assertEqual(len(scripts), 1)
            digest = base64.b64encode(hashlib.sha256(scripts[0].encode()).digest()).decode()
            self.assertIn("script-src 'sha256-" + digest + "'", html)
            self.assertNotRegex(html, r'(?i)<(?:script|iframe|img)\b[^>]*\bsrc=|fetch\s*\(|sendBeacon|XMLHttpRequest|WebSocket|localStorage|indexedDB')

    def test_community_modules_only(self):
        names = {Path(n).stem for n in release.FILES if n.startswith('roz_runner/')}
        self.assertEqual(names, {'__init__', 'answer_sheet', 'peer_cli', 'peer_intake',
                                 'peer_profiles', 'peer_proposals', 'peer_readiness', 'peer_run_gate',
                                 'community_engine', 'community_example', 'community_store',
                                 'community_cli', 'community_report', 'studio', 'studio_fonts', 'fit', 'specialist_agents',
                                 'autonomy_supervisor', 'desktop', 'transfer', 'windows_gcm'})
        self.assertFalse(any(n.startswith('.github/') for n in release.FILES))

    def test_published_links(self):
        repo = "https://github.com/dharmadiving/ROZ"
        external = {repo + "/archive/refs/heads/main.zip", repo + "/issues/new",
                    "https://raw.githubusercontent.com/dharmadiving/ROZ/main/images/roz-demo.mp4"}
        for name in release.FILES:
            if name.endswith('.md'):
                for target in re.findall(r'\]\(([^)]+)\)', (ROOT / name).read_text(encoding='utf8')):
                    if target.startswith("https://"):
                        self.assertIn(target, external)
                    else:
                        self.assertIn(target.split('#')[0], release.FILES)

    def test_screenshot_metadata(self):
        for name in ('images/studio.png', 'images/form-check.png'):
            data = (ROOT / name).read_bytes()
            index = 8
            while index < len(data):
                length = int.from_bytes(data[index:index+4], 'big')
                self.assertNotIn(data[index+4:index+8], (b'eXIf', b'tEXt', b'iTXt', b'zTXt'))
                index += length + 12
            self.assertEqual(index, len(data))
