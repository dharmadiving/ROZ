"""Single-user, offline state. Only an initialized workspace may be updated."""
from contextlib import closing, contextmanager
import csv
import io
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from tempfile import NamedTemporaryFile

from .community_engine import evaluate, identity
from .community_example import JOBS, PROFILE


class Blocked(ValueError):
    """Only fixed, local messages may be shown to the operator."""


def digest(value):
    encoded = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode()).hexdigest()


def workspace(folder):
    folder = Path(folder)
    if os.name == "nt" and str(folder).startswith(("//", "\\\\")):
        raise Blocked("Use a local workspace.")
    path = Path(os.path.abspath(folder))
    source = Path(__file__).resolve().parents[1]
    if str(path).startswith(("//", "\\\\")) or path.resolve() != path:
        raise Blocked("Choose a direct local path without links.")
    if path.is_relative_to(source) or any((p / ".git").exists() for p in [path, *path.parents]):
        raise Blocked("Keep the workspace outside the source folder and version control.")
    return path


def local(folder, name):
    path = folder / name
    if path.is_symlink() or path.resolve() != path or (
        path.exists() and (not path.is_file() or path.stat().st_nlink != 1)
    ):
        raise Blocked("Refusing a linked or redirected workspace file.")
    return path


def initialize(folder, *, profile=PROFILE, jobs=JOBS):
    if folder.exists():
        raise Blocked("Choose a new workspace. Existing files were left alone.")
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name, value in (("profile.json", profile), ("jobs.json", jobs)):
        with local(folder, name).open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(value, indent=2) + "\n")
    with closing(sqlite3.connect(local(folder, "tracker.sqlite3"))) as db:
        db.execute("""CREATE TABLE events (
            seq INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP,
            job TEXT NOT NULL, company_role TEXT NOT NULL, fingerprint TEXT NOT NULL,
            action TEXT NOT NULL CHECK(action IN
                ('approved','skipped','applied','reopened','expired'))
        ) STRICT""")
        db.commit()


def distinct_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise Blocked("A JSON object has repeated keys.")
    return result


def read_input(folder, name, limit):
    with local(folder, name).open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise Blocked("Input exceeds its size limit.")
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=distinct_keys)


def write_output(folder, name, text):
    """Publish complete UTF-8 files, keeping the previous snapshot on I/O failure."""
    path = local(folder, name)
    data = text.encode("utf-8")
    if path.exists() and path.stat().st_size == len(data) and path.read_bytes() == data:
        return
    stream = NamedTemporaryFile(dir=folder, delete=False)
    temp = Path(stream.name)
    try:
        with stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


@contextmanager
def transaction(folder):
    path = local(folder, "tracker.sqlite3")
    if not path.is_file():
        raise Blocked("Workspace unavailable. Start with agent init in a new directory.")
    for suffix in ("-journal", "-wal", "-shm"):
        local(folder, path.name + suffix)
    with closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA trusted_schema=OFF")
        with db:
            db.execute("BEGIN IMMEDIATE")
            yield db


def record(db, key, action):
    db.execute("INSERT INTO events(job, company_role, fingerprint, action) VALUES(?,?,?,?)",
               (*key, action))


def saved_jobs(folder):
    """Accept one explicit source only. Never merge or replace local files."""
    path = local(folder, "jobs.csv")
    if not path.exists():
        return read_input(folder, "jobs.json", 2 * 1024 * 1024)
    if local(folder, "jobs.json").exists():
        raise Blocked("Keep only one active listing file, jobs.csv or jobs.json.")
    with path.open("rb") as stream:
        raw = stream.read(2 * 1024 * 1024 + 1)
    if len(raw) > 2 * 1024 * 1024:
        raise Blocked("Listing file exceeds 2 MiB.")
    fields = ["id", "company", "title", "location", "salary", "description", "requirements"]
    rows = []
    try:
        reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        if next(reader, None) != fields:
            raise Blocked("Check the CSV header and column order in COMMUNITY.md.")
        for values in reader:
            if not values:
                continue
            if len(values) != len(fields) or len(rows) >= 500:
                raise Blocked("Check the CSV column count and 500 listing limit.")
            job = dict(zip(fields, values))
            pay = job["salary"].strip()
            if pay and (not pay.isascii() or not pay.isdecimal() or len(pay) > 8):
                raise Blocked("Use whole annual salary digits or leave salary empty.")
            job["salary"] = int(pay) if pay else None
            job["requirements"] = [v.strip() for v in job["requirements"].split("|")]
            rows.append(job)
    except csv.Error:
        raise Blocked("Check quoting and field sizes in jobs.csv.") from None
    return rows


def snapshot(folder, db):
    """Reconcile decisions against the current inputs, including removed jobs."""
    profile = read_input(folder, "profile.json", 128 * 1024)
    jobs = saved_jobs(folder)
    try:
        rows = evaluate(profile, jobs)
    except ValueError as error:
        raise Blocked(str(error)) from error
    keys = {}
    for row in rows:
        if row["status"] != "duplicate":
            keys[row["id"]] = (row["id"], digest(identity(row)), digest([profile, row]))

    latest = db.execute("""SELECT * FROM events WHERE seq IN
                        (SELECT MAX(seq) FROM events GROUP BY job)""")
    decisions, applied, dates = {}, set(), {}
    for event in latest:
        job = event["job"]
        action = event["action"]
        if action == "applied":
            applied.add(event["company_role"])
            dates[job] = event["at"]
            decisions[job] = action
        elif action in ("approved", "skipped"):
            key = (job, event["company_role"], event["fingerprint"])
            if keys.get(job) != key:
                record(db, key, "expired")
            else:
                decisions[job] = action

    for row in rows:
        if row["status"] == "duplicate":
            continue
        action = decisions.get(row["id"])
        if action == "applied":
            row["applied_at"] = dates[row["id"]]
            row["status"] = action
            row["reasons"].append("This ID was marked applied by you. Verify the original posting.")
        elif keys[row["id"]][1] in applied:
            row["status"] = "duplicate"
            row["reasons"].append("An application was recorded for this company, title and location.")
        elif action:
            row["status"] = action
    return rows, keys
