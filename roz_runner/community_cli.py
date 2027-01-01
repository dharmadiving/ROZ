"""Local workflow. No providers, browser control, accounts or submission transport."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sqlite3
import sys
import time

from .community_report import render
from .specialist_agents import local_review
from .community_store import (Blocked, initialize, record, snapshot, transaction,
                              workspace, write_output)

ACTIONS = {
    "review": ("APPROVE", {"ready"}, "approved"),
    "applied": ("APPLIED", {"approved"}, "applied"),
    "skip": ("SKIP", {"ready", "held"}, "skipped"),
    "reopen": ("REOPEN", {"approved", "skipped"}, "reopened"),
}
ERRORS = (ValueError, RecursionError, OSError, sqlite3.Error)


def default_folder():
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "ROZ" / "Community"
    return Path.home() / ".roz-community"


def packet(row):
    """This exact preview becomes the manual handoff after approval."""
    salary = "$" + format(row["salary"], ",") if row["salary"] else "Unknown"
    lines = [
        f'{row["title"]} | {row["company"]}',
        f'{row["id"]} | {row["location"]} | {salary} per year',
        "", "Posting summary (supplied text)", row["description"],
        "", "Requirements", *["- " + item for item in row["requirements"]],
        "", "Selected resume evidence", *["- " + item for item in row["bullets"]],
        "", "Check before applying",
        *["- No matching evidence for " + item for item in row["gaps"]],
        "- Verify the posting, pay, eligibility and every claim against original records.",
        "- Review all answers and attachments on the employer site before submitting manually.",
        "", "Local snapshot only. ROZ has not sent an application.",
    ]
    return "\n".join(lines) + "\n"


def scan(folder):
    with transaction(folder) as db:
        rows, _ = snapshot(folder, db)
        write_output(folder, "dashboard.html", render(rows, custom_workspace=folder != default_folder()))
    return rows


def summary(rows):
    counts = Counter(row["status"] for row in rows)
    return ", ".join(f"{count} {name}" for name, count in sorted(counts.items())) or "No listings"


def select(db, rows, job, allowed):
    for row in rows:
        if row["id"] == job and row["status"] in allowed:
            return row
    # Persist expired decisions even when the requested action is denied.
    db.commit()
    raise Blocked("ID unavailable for this action. Refresh and review the dashboard.")


def decide(folder, command, job):
    verb, allowed, action = ACTIONS[command]
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise Blocked("Interactive review in a terminal is required.")
    pending = prepare_decision(folder, command, job)
    row = pending[0]
    preview = packet(row)
    print("Workspace:", folder)
    print(preview)
    if command == "review":
        print("Check the posting, evidence and gaps. Approval saves this text locally only.")
    elif command == "applied":
        print("Confirm only if you already applied outside ROZ. This closes the ID permanently.")
    else:
        print("This changes your local tracker only. Previously saved files are unchanged.")
    phrase = f"{verb} {job}"
    if input(f"Type {phrase} to confirm, or press Enter to cancel: ") != phrase:
        print("Cancelled. Nothing sent.")
        return

    confirm_decision(folder, command, job, pending, phrase)
    print("Recorded", action + ". No application was sent.")


def prepare_decision(folder, command, job):
    _, allowed, _ = ACTIONS[command]
    with transaction(folder) as db:
        rows, keys = snapshot(folder, db)
        row = select(db, rows, job, allowed)
        key = keys[job]
        version = db.execute("SELECT MAX(seq) FROM events").fetchone()[0]
    return row, key, version


def confirm_decision(folder, command, job, pending, phrase):
    verb, allowed, action = ACTIONS[command]
    if phrase != f"{verb} {job}":
        raise Blocked("Confirmation did not match. No decision recorded.")
    row, key, version = pending
    # Never hold the workspace lock during human review. Re-check under lock.
    with transaction(folder) as db:
        rows, keys = snapshot(folder, db)
        current = select(db, rows, job, allowed)
        if (keys[job] != key or current != row or
                db.execute("SELECT MAX(seq) FROM events").fetchone()[0] != version):
            db.commit()
            raise Blocked("Inputs or decisions changed. Start a new review.")
        record(db, key, action)
    filename = export_packet(folder, job) if command == "review" else None
    scan(folder)
    return filename


def export_packet(folder, job):
    with transaction(folder) as db:
        rows, keys = snapshot(folder, db)
        row = select(db, rows, job, {"approved"})
        filename = f"packet-{job}-{keys[job][2][:12]}.txt"
        write_output(folder, filename, packet(row))
    print("Local snapshot:", filename)
    return filename


def explain(error):
    if isinstance(error, Blocked):
        return str(error)
    if isinstance(error, json.JSONDecodeError):
        return f"Invalid JSON at line {error.lineno}, column {error.colno}."
    return "Check the local workspace, UTF-8 inputs, file permissions and tracker."


def watch(folder, interval):
    print("Monitoring saved inputs. Press Ctrl+C to stop.", flush=True)
    last = None
    while True:
        try:
            status = summary(scan(folder))
        except ERRORS as error:
            status = "Snapshot unavailable. Check inputs before using old results. " + explain(error)
        if status != last:
            print(status, flush=True)
            last = status
        time.sleep(interval)


def main(argv):
    parser = argparse.ArgumentParser(prog="run_roz.py agent", allow_abbrev=False,
                                     description="Screen saved jobs offline. No submission capability.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in {
        "init": "create an isolated workspace with fictional starter files",
        "analyze": "explain a job or list local next steps without approval",
        "studio": "generate a read-only Roz Studio report",
        "scan": "screen the profile and saved listings and update the dashboard",
        "watch": "repeat scans until stopped (default 15 seconds)",
        "review": "preview one ready role and approve a local text packet",
        "packet": "regenerate an already approved local packet",
        "applied": "record a manual application after approval",
        "skip": "set aside a ready or held listing",
        "reopen": "cancel approval or undo a skip",
        "history": "list local decisions in UTC",
    }.items():
        sub = commands.add_parser(name, help=help_text, allow_abbrev=False)
        sub.add_argument("--workspace", type=Path, default=default_folder(),
                         help="one unsynced directory outside any repository")
        if name == "analyze":
            sub.add_argument("id", nargs="?", help="optional saved job ID")
        if name in ACTIONS or name == "packet":
            sub.add_argument("id", help="job ID from the dashboard")
        if name == "watch":
            sub.add_argument("--interval", type=int, default=15, help="seconds from 2 to 3600")
    args = parser.parse_args(argv)
    try:
        folder = workspace(args.workspace)
        if args.command == "init":
            initialize(folder)
        if args.command in ("scan", "init"):
            print(summary(scan(folder)))
            print("Open", folder / "dashboard.html")
        elif args.command == "analyze":
            with transaction(folder) as db:
                rows, _ = snapshot(folder, db)
            if args.id:
                rows = [row for row in rows if row["id"] == args.id]
                if len(rows) != 1:
                    raise Blocked("Choose one unique listing ID from the dashboard.")
            for row in rows:
                findings = local_review(row)
                print(row["id"], row["company"], row["title"], row["status"], sep=" | ")
                if args.id:
                    for i, bullet in enumerate(row["bullets"], 1):
                        print(f"Evidence {i}. {bullet}")
                    for role, lines in findings.items():
                        print(role.replace("_", " ").title())
                        for line in lines:
                            print("  -", line)
                else:
                    print(" ", findings["orchestrator"][0])
            print(summary(rows))
        elif args.command == "studio":
            from .studio import snapshot_html
            with transaction(folder) as db:
                rows, _ = snapshot(folder, db)
                write_output(folder, "Roz-Studio.html", snapshot_html(rows))
            print("Open", folder / "Roz-Studio.html")
        elif args.command == "watch":
            if not 2 <= args.interval <= 3600:
                raise Blocked("Choose an interval from 2 to 3600 seconds.")
            if not (folder / "tracker.sqlite3").is_file():
                raise Blocked("Initialize a workspace before watching.")
            watch(folder, args.interval)
        elif args.command in ACTIONS:
            decide(folder, args.command, args.id)
        elif args.command == "packet":
            export_packet(folder, args.id)
        elif args.command == "history":
            with transaction(folder) as db:
                for event in db.execute("SELECT at, job, action FROM events ORDER BY seq"):
                    print(*event)
        return 0
    except (KeyboardInterrupt, EOFError):
        print("\nStopped. No application was sent.")
        return 130
    except ERRORS as error:
        print(explain(error), file=sys.stderr)
        return 2
