"""Verify or build only the reviewed community files. Never publish."""
import argparse
import ast
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FILES = """
roz_runner/transfer.py roz_runner/windows_gcm.py tests/test_transfer.py TRANSFER.md
roz_runner/desktop.py tests/test_desktop.py Start-Roz.cmd Install-Roz-Shortcut.cmd DESKTOP.md
OFL.txt roz_runner/studio_fonts.py roz_runner/fit.py roz_runner/specialist_agents.py roz_runner/autonomy_supervisor.py roz_runner/studio.py
MIGRATION.md tests/test_specialist_agents.py tests/test_studio.py Roz-Command-Center.html Start-Roz-Dashboard.cmd AGENT.md
.gitattributes .gitignore CHANGELOG.md CONTRIBUTING.md VERSION Roz-Offline.html Roz-Local-Check.html images/studio.png images/form-check.png images/roz-demo-captions.srt tests/test_community.py AGENTS.md LICENSE README.md SECURITY.md
run_roz.py roz_runner/__init__.py roz_runner/peer_cli.py roz_runner/peer_intake.py
roz_runner/peer_profiles.py roz_runner/peer_proposals.py roz_runner/peer_readiness.py
roz_runner/peer_run_gate.py tests/test_demo.py tests/test_peer_proposals.py tests/test_peer_run_gate.py
tools/release.py tests/test_release.py
Roz-Community.html COMMUNITY.md roz_runner/community_cli.py roz_runner/community_engine.py
roz_runner/community_example.py roz_runner/community_report.py roz_runner/community_store.py
tests/test_community_cli.py tests/test_community_engine.py tests/test_community_report.py
QUESTIONNAIRE.md RESUME-ATS.md roz_runner/answer_sheet.py tests/test_answers.py
""".split()
FORBIDDEN = re.compile(
    r"(?i)(?:[a-z]:[\\/]users[\\/]|/(?:home|users)/[a-z0-9_-]+/|"
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[a-z0-9]{24,}|github_pat_[a-z0-9_]{20,}|"
    r"(?:AKIA|ASIA)[A-Z0-9]{16}|sk-[a-z0-9_-]{25,}|"
    r"\b\d{3}-\d{2}-\d{4}\b|\b\d{3}[-. ]\d{3}[-. ]\d{4}\b)"
)


# Exact reviewed DM Sans CSS tokens include incidental key-like byte sequences.
FONT_HASHES = {
    "abdc5aaeaab292cb854a939bdad35f26564bda9676e2b9fa19030bffbbcb424d",
    "f973f98ce24e4b44f94696fcf49d5ea99282ded349ad227e2dbea4ab85805593",
}


def verified_font(match):
    if hashlib.sha256(match.group().encode()).hexdigest() not in FONT_HASHES:
        raise ValueError("Unreviewed embedded font")
    return ""


def check(name, text):
    scanned = text
    if name in {"Roz-Command-Center.html", "roz_runner/studio_fonts.py"}:
        scanned, count = re.subn(r"url\(data:font/ttf;base64,[A-Za-z0-9+/=]+\)", verified_font, text)
        if count != 2:
            raise ValueError("Expected the two reviewed fonts")
    if FORBIDDEN.search(scanned) or any(not address.lower().endswith("@example.test")
                                   for address in re.findall(r"[\w.+-]+@[\w.-]+\.\w+", scanned)):
        raise ValueError("Private data review required in " + name)
    if not name.endswith(".py"):
        return
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.ImportFrom):
            if name.startswith("roz_runner/community_") and node.level and (
                    node.level != 1 or node.module not in {
                        "community_engine", "community_store", "community_report", "community_example", "studio", "specialist_agents"}):
                raise ValueError("Unreviewed relative import in " + name)
            modules = [] if node.level else [node.module]
        elif isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        else:
            continue
        for module in modules:
            root = module.split(".")[0]
            if root not in sys.stdlib_module_names and root not in {"roz_runner", "tools"}:
                raise ValueError("Unexpected dependency in " + name)
            if name.startswith("roz_runner/community_") and root not in {
                "argparse", "base64", "collections", "contextlib", "csv", "io", "fractions", "hashlib",
                "html", "json", "os", "pathlib", "re", "sqlite3", "sys", "tempfile", "time",
                "unicodedata"
            }:
                raise ValueError("Unreviewed community import in " + name)
            if name.startswith("roz_runner/") and root in {
                "subprocess", "socket", "webbrowser", "ctypes", "ftplib", "smtplib", "pickle"
            }:
                if (root == "ctypes" and name == "roz_runner/windows_gcm.py" and
                        hashlib.sha256(text.encode()).hexdigest() ==
                        "2bc8ebc2f31eed69f8d18ffc4a8270f3243d036c959352f486efdf223ec5411a"):
                    continue
                raise ValueError("Review required in " + name)


def collect():
    data = {}
    for name in sorted(FILES):
        path = ROOT / name
        if path.resolve() != path or not path.is_file() or path.is_symlink():
            raise ValueError("Missing or redirected input " + name)
        if name.endswith(".png"):
            image = path.read_bytes()
            if not image.startswith(bytes.fromhex("89504e470d0a1a0a")):
                raise ValueError("Expected PNG")
            data[name] = image
            continue
        text = path.read_text(encoding="utf-8")
        check(name, text)
        data[name] = text.encode()
    return data


def digest(data):
    return hashlib.sha256(data).hexdigest()


def bundle(data):
    manifest = "".join(f"{digest(value)}  {key}\n" for key, value in data.items())
    entries = {**data, "SHA256SUMS": manifest.encode()}
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for name, content in entries.items():
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, content)
    with zipfile.ZipFile(stream) as archive:
        if archive.namelist() != list(entries) or archive.testzip() is not None:
            raise ValueError("ZIP integrity failure")
        for name, value in entries.items():
            if archive.read(name) != value:
                raise ValueError("Content mismatch " + name)
    return stream.getvalue()


def test_clean(blob):
    with tempfile.TemporaryDirectory() as directory:
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            archive.extractall(directory)
        cmd = [sys.executable, "-ESB"]
        report = subprocess.check_output(cmd + ["run_roz.py", "peer-readiness", "check",
                                                "--mode", "local-demo"], cwd=directory, timeout=15)
        result = json.loads(report)
        if result["status"] != "synthetic_only" or result["safe_to_enable"] is not False:
            raise ValueError("Readiness check failed")
        subprocess.run(cmd + ["-m", "unittest", "discover", "-s", "tests"],
                       check=True, cwd=directory, timeout=120)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    data = collect()
    blob = bundle(data)
    if bundle(collect()) != blob:
        raise ValueError("Rebuild mismatch")
    manifest = ROOT / "SHA256SUMS"
    if manifest.exists():
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            if manifest.read_bytes() != archive.read("SHA256SUMS"):
                raise ValueError("Extracted manifest mismatch")
    if args.test or args.build:
        test_clean(blob)
    if args.build:
        folder = ROOT / "dist"
        folder.mkdir(exist_ok=True)
        path = folder / "ROZ-2.4.0.zip"
        sidecar = path.with_suffix(".sha256")
        for target in (folder, path, sidecar):
            if target.resolve() != target or target.is_symlink():
                raise ValueError("Redirected output")
        path.write_bytes(blob)
        sidecar.write_bytes(f"{digest(blob)}  {path.name}\n".encode())
    print(len(data), "reviewed paths, SHA-256", digest(blob))


if __name__ == "__main__":
    main()
