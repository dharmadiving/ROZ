"""Guided, single-user desktop workflow. No server or remote services."""
import argparse
import json
import os
from pathlib import Path
import uuid

from .community_cli import (ACTIONS, ERRORS, confirm_decision, default_folder, explain,
                            packet, prepare_decision, summary)
from .community_engine import evaluate
from .community_store import (Blocked, initialize, local, read_input, saved_jobs, snapshot,
                              transaction, workspace, write_output)
from .specialist_agents import local_review
from .studio import snapshot_html


STEPS = (
    ("roles", "Which roles are you looking for?", "One job title per line. Include variations you would consider."),
    ("locations", "Where can you work?", "One location per line. Include Remote if appropriate."),
    ("minimum_salary", "What is your annual pay floor?", "Enter whole dollars. Zero allows any known salary."),
    ("skills", "Which skills should ROZ look for?", "One skill per line. Use the wording you expect in job listings."),
    ("evidence", "What have you done with those skills?", "Paste verified résumé bullets, one per line. Include the skill names. Omit contact details."),
)
LABELS = ("Target roles", "Locations", "Minimum annual pay", "Skills", "Résumé evidence")


def lines(value):
    return [line.strip() for line in value.splitlines() if line.strip()]


def dollars(value):
    import re
    value = value.strip().removeprefix("$")
    if not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)", value):
        raise Blocked("Use digits or thousands separators, for example 75,000.")
    value = value.replace(",", "")
    if not value.isascii() or not value.isdecimal() or len(value) > 8:
        raise Blocked("Enter a whole dollar amount.")
    return int(value)


def profile_from(answers):
    profile = {key: dollars(answers[key]) if key == "minimum_salary" else lines(answers[key])
               for key, _, _ in STEPS}
    evaluate(profile, [])
    return profile


def encoded(value, limit):
    text = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    if len(text.encode()) > limit:
        raise Blocked("These entries exceed the workspace size limit.")
    return text


def profile_at(folder):
    return read_input(folder, "profile.json", 128 * 1024)


def save_profile(folder, profile, original):
    folder = workspace(folder)
    evaluate(profile, [])
    encoded(profile, 128 * 1024)
    if original is None:
        if len(json.dumps(profile, indent=2)) + 1 > 128 * 1024:
            raise Blocked("Profile too large.")
        initialize(folder, profile=profile, jobs=[])
        return
    with transaction(folder) as db:
        if original != profile_at(folder):
            raise Blocked("Profile changed in another window. Return home and reopen your profile.")
        evaluate(profile, saved_jobs(folder))
        write_output(folder, "profile.json", encoded(profile, 128 * 1024))
        snapshot(folder, db)


def save_job(folder, job, original=None):
    folder = workspace(folder)
    with transaction(folder) as db:
        if local(folder, "jobs.csv").exists():
            raise Blocked("This workspace uses CSV. Edit its source file and refresh.")
        jobs = saved_jobs(folder)
        profile = profile_at(folder)
        evaluate(profile, jobs)
        if original is None:
            if any(item["id"] == job["id"] for item in jobs):
                raise Blocked("Listing ID already exists.")
            jobs.append(job)
        else:
            matches = [i for i, item in enumerate(jobs) if item["id"] == job["id"]]
            if len(matches) != 1 or jobs[matches[0]] != original:
                raise Blocked("Listing changed or ID is ambiguous. Refresh and try again.")
            jobs[matches[0]] = job
        evaluate(profile, jobs)
        write_output(folder, "jobs.json", encoded(jobs, 2 * 1024 * 1024))
        snapshot(folder, db)


def refresh(folder):
    from .community_report import render
    with transaction(folder) as db:
        rows, _ = snapshot(folder, db)
        write_output(folder, "dashboard.html", render(rows, custom_workspace=folder != default_folder()))
        write_output(folder, "Roz-Studio.html", snapshot_html(rows))
    return rows


INK, TEAL, PAPER, GOLD = "#102832", "#185565", "#f5f3eb", "#ffbd72"


class Desktop:
    def __init__(self, root, folder):
        import tkinter as tk
        from tkinter import messagebox, scrolledtext
        self.tk, self.dialog, self.scroll = tk, messagebox, scrolledtext.ScrolledText
        self.root, self.folder = root, workspace(folder)
        root.title("Roz Studio")
        root.geometry("1000x720")
        root.minsize(760, 600)
        root.configure(bg=PAPER)
        self.rail = tk.Frame(root, bg=INK, width=182)
        self.rail.pack(side="left", fill="y")
        self.rail.pack_propagate(False)
        tk.Label(self.rail, text="roz.", bg=INK, fg="white", font=("Segoe UI", 27, "bold")).pack(anchor="w", padx=24, pady=26)
        self.body = tk.Frame(root, bg=PAPER)
        self.body.pack(fill="both", expand=True, padx=28, pady=22)
        self.bar = tk.Frame(root, bg=PAPER)
        self.bar.pack(side="bottom", fill="x", padx=24, pady=16, before=self.body)
        self.importing = False
        self.guarded(self.start)
        if not self.body.winfo_children():
            self.page("Workspace unavailable", "Could not load Roz", "Check your workspace and restart the app. No example profile was substituted.")
            self.button("Retry", self.start)

    def guarded(self, fn):
        try:
            fn()
        except ERRORS as error:
            self.dialog.showerror("Check your entries", explain(error) if type(error) is not ValueError else str(error))

    def button(self, text, fn, *, rail=False, primary=False):
        button = self.tk.Button(self.rail if rail else self.bar, text=text,
            command=lambda: self.guarded(fn), font=("Segoe UI", 10, "bold"),
            bg=TEAL if rail else GOLD if primary else "white", fg="white" if rail else INK,
            relief="flat", padx=12, pady=9, cursor="hand2")
        button.pack(side="top" if rail else "left", fill="x" if rail else "none",
                    padx=12 if rail else 4, pady=4)
        return button

    def page(self, tag, heading, hint):
        for frame in (self.body, self.bar):
            for child in frame.winfo_children():
                child.destroy()
        for text, size, color in [(tag.upper(), 10, TEAL), (heading, 20, INK), (hint, 11, TEAL)]:
            self.tk.Label(self.body, text=text, anchor="w", justify="left", wraplength=510,
                bg=PAPER, fg=color, font=("Segoe UI", size, "bold" if size != 11 else "normal")).pack(fill="x", pady=4)

    def editor(self, value="", height=4, expand=True):
        widget = self.scroll(self.body, height=height, wrap="word", font=("Segoe UI", 11),
            relief="flat", padx=12, pady=7, bg="white", fg=INK, undo=True)
        widget.insert("1.0", value)
        widget.pack(fill="both", expand=expand, pady=5)
        return widget

    def read_only(self, text):
        self.editor(text).configure(state="disabled")

    def start(self):
        if self.folder.exists():
            self.home()
        else:
            self.setup()

    def import_profile(self):
        from tkinter import filedialog, simpledialog
        from .transfer import suggest_source, unlock
        downloads = Path.home() / "Downloads"
        appdata = os.environ.get("LOCALAPPDATA")
        proposal = suggest_source(downloads, Path(appdata) if appdata else None)
        selected = None
        if proposal:
            accept = self.dialog.askyesnocancel("Found a local profile",
                f"Use {proposal}?\n\nChoose No to browse for another backup. Cancel leaves the current profile unchanged.")
            if accept is None:
                return
            if accept:
                selected = str(proposal)
        if not selected:
            selected = filedialog.askopenfilename(
                title="Select the latest encrypted Roz backup or the original personal HTML",
                initialdir=str(downloads),
                filetypes=[("Roz backup", "*.json"), ("Original Roz personal app", "*.html")])
        if not selected:
            return
        if selected.lower().endswith(".html") and not self.dialog.askyesno(
                "Original draft only", "The HTML contains the initial draft only. Use Backup in the old app for later edits. Continue with the original draft?"):
            return
        code = simpledialog.askstring("Unlock on this computer", "Enter your original Onboarding code", show="*", parent=self.root)
        if not code:
            return
        answers, rules = unlock(selected, code)
        self.begin_import(answers, rules)

    def begin_import(self, answers, rules):
        self.original = profile_at(self.folder) if self.folder.exists() else None
        self.answers = answers
        self.importing = True
        self.page("Onboarding 2.0   /   Private draft", "Confirm your work locations",
                  "Enter one location per line. Review your old rules below. Only the locations and one salary floor are used for screening.")
        field = self.editor("", height=3, expand=False)
        self.read_only((rules or "No location rules found.") +
                       "\n\nCheck the imported evidence for personal details. Contacts, permissions, jobs and old decisions are excluded. Desktop will save approved fields as plaintext.")
        def proceed():
            self.answers["locations"] = field.get("1.0", "end-1c").strip()
            if not self.answers["locations"]:
                raise Blocked("Enter a location such as Remote.")
            for i, (key, _, _) in enumerate(STEPS):
                if not self.answers[key]:
                    self.step(i)
                    return
            self.import_review()
        self.button("Discard draft", self.discard)
        self.button("Review import", proceed, primary=True)

    def discard(self):
        self.importing = False
        self.answers = {}
        self.start()

    def import_review(self):
        self.page("Imported profile   /   Review required", "Check every field",
                  "Edit any field below. Salary applies to all jobs. Remove unsupported claims, dates or identifiers. No changes are saved until approval.")
        inputs = {}
        for label, (key, _, _) in zip(LABELS, STEPS):
            self.tk.Label(self.body, text=label, bg=PAPER, fg=INK, anchor="w").pack(fill="x")
            inputs[key] = self.editor(self.answers[key], height=1 if key == "minimum_salary" else 2,
                                      expand=key != "minimum_salary")
        def review():
            self.answers = {k: f.get("1.0", "end-1c").strip() for k, f in inputs.items()}
            self.step(5)
        self.button("Discard draft", self.discard)
        self.button("Preview changes", review, primary=True)

    def setup(self):
        self.importing = False
        self.original = profile_at(self.folder) if self.folder.exists() else None
        self.answers = {key: "\n".join(value) if isinstance(value, list) else str(value)
                        for key, value in (self.original or {}).items()}
        self.step(0)

    def step(self, i):
        if i == len(STEPS):
            profile = profile_from(self.answers)
            self.page("Profile   /   6 of 6", "Review your profile", "Approval saves plaintext locally. Changing an existing profile can expire earlier packet approvals.")
            self.read_only("\n\n".join(f"{label}\n{self.answers[key]}" for label, (key, _, _) in zip(LABELS, STEPS))
                           + "\n\nSaved in\n" + str(self.folder))
            def approve():
                if self.importing and self.original is not None:
                    if not self.dialog.askyesno("Replace Desktop profile?", "Only continue for the same applicant. Replacing your Desktop profile can expire approvals. Existing listings and tracker remain. Continue?"):
                        return
                save_profile(self.folder, profile, self.original)
                self.importing = False
                self.home()
            if self.importing:
                self.button("Discard draft", self.discard)
            self.button("Back", self.import_review if self.importing else lambda: self.step(4))
            self.button("Approve profile", approve, primary=True)
            return
        key, title, hint = STEPS[i]
        self.page(f"Profile   /   {i+1} of 6", title, hint)
        field = self.editor(self.answers.get(key, ""))
        field.focus_set()
        def move(delta):
            self.answers[key] = field.get("1.0", "end-1c").strip()
            if delta > 0:
                if not self.answers[key]:
                    raise Blocked("Complete this step before continuing.")
                if key == "minimum_salary":
                    dollars(self.answers[key])
            if self.importing:
                self.import_review()
            else:
                self.step(i + delta)
        if i:
            self.button("Back", lambda: move(-1))
        if i == 0 and os.name == "nt" and not self.importing:
            self.button("Import Onboarding 2.0", self.import_profile)
        self.button("Continue" if i < 4 else "Review profile", lambda: move(1), primary=True)

    def home(self):
        rows = refresh(self.folder)
        if len(self.rail.winfo_children()) == 1:
            self.button("Dashboard", self.home, rail=True)
            self.button("Edit profile", self.setup, rail=True)
            self.button("Add listing", self.job, rail=True)
            self.button("Workspace", self.info, rail=True)
            if os.name == "nt":
                self.button("Open Studio", self.open_studio, rail=True)
                self.button("Import profile", self.import_profile, rail=True)
        self.page("Today   /   local only", "Your career, in focus.", summary(rows))
        if not rows:
            self.read_only("Your profile is ready.\n\nAdd a saved listing to see matching evidence, gaps and interview questions. No job board or account is connected.")
        else:
            card = self.tk.Frame(self.body, bg=TEAL, padx=18, pady=12)
            card.pack(fill="x", pady=(12, 4))
            heading = self.tk.Label(card, bg=TEAL, fg=GOLD, font=("Segoe UI", 10, "bold"))
            heading.pack(anchor="w")
            role = self.tk.Label(card, bg=TEAL, fg="white", font=("Segoe UI", 14, "bold"))
            role.pack(anchor="w")
            notes = self.tk.Label(card, bg=TEAL, fg="white", font=("Segoe UI", 10),
                                  wraplength=460, justify="left")
            notes.pack(anchor="w", pady=(4, 0))
            box = self.tk.Listbox(self.body, font=("Segoe UI", 11), selectbackground=TEAL,
                                  selectforeground="white", bg="white", fg=INK, selectborderwidth=4,
                                  activestyle="none", relief="flat", exportselection=False)
            scroll = self.tk.Scrollbar(self.body, command=box.yview)
            scroll.pack(side="right", fill="y")
            box.config(yscrollcommand=scroll.set)
            box.pack(fill="both", expand=True, pady=10)
            for row in rows:
                box.insert("end", f'  {row["score"]}%   ·   {row["status"].upper()}   ·   {row["company"]}   /   {row["title"]}')
            box.selection_set(0)
            def selected(_=None):
                if not box.curselection():
                    return
                item = rows[box.curselection()[0]]
                pay = f'${item["salary"]:,}' if item["salary"] is not None else "Pay unknown"
                heading.configure(text=f'{item["status"].upper()}    /    {item["location"][:32]}    /    {pay}')
                role.configure(text=f'{item["title"]}   ·   {item["company"]}'[:55])
                gap = ", ".join(item["gaps"])[:90]
                notes.configure(text=(item["reasons"] or local_review(item)["orchestrator"])[0]
                                + ("\nCheck evidence for " + gap if gap else "\nAll listed terms have textual support."))
            selected()
            box.bind("<<ListboxSelect>>", selected)
            def select():
                if box.curselection():
                    self.detail(rows[box.curselection()[0]])
            box.bind("<Double-Button-1>", lambda _: self.guarded(select))
            self.button("View findings", select, primary=True)
        self.button("Add listing", self.job, primary=not rows)
        self.button("Refresh", self.home)

    def open_studio(self):
        refresh(self.folder)
        os.startfile(str(local(self.folder, "Roz-Studio.html")))

    def info(self):
        self.page("Workspace", "Your local files", "Reports refresh when you return to the dashboard. Keep this folder private.")
        self.read_only(str(self.folder) + "\n\nRoz-Studio.html   ·   Career overview\ndashboard.html   ·   Searchable job list\npacket-*.txt   ·   Approved packets\n\nYour profile and tracker are stored in this folder. Never share the folder or commit it to Git.")
        self.button("Dashboard", self.home)

    def job(self, original=None):
        self.page("Listings", "Edit opportunity" if original else "Add an opportunity", "Use the original posting. Enter one requirement per line.")
        fields = {}
        for key, label in [("company","Company"), ("title","Job title"), ("location","Location"), ("salary","Annual pay, if known")]:
            line = self.tk.Frame(self.body, bg=PAPER)
            line.pack(fill="x", pady=3)
            self.tk.Label(line, text=label, font=("Segoe UI", 10), width=22, anchor="w", bg=PAPER, fg=INK).pack(side="left")
            field = self.tk.Entry(line, font=("Segoe UI", 11), relief="flat")
            field.pack(side="left", fill="x", expand=True, ipady=4)
            value = (original or {}).get(key)
            field.insert(0, "" if value is None else str(value))
            fields[key] = field
        def area(label, value):
            self.tk.Label(self.body, text=label, bg=PAPER, fg=INK).pack(anchor="w")
            return self.editor(value, height=2)
        description = area("Posting summary", (original or {}).get("description", ""))
        requirements = area("Requirements", "\n".join((original or {}).get("requirements", [])))
        def save():
            job = {key: field.get().strip() for key, field in fields.items()}
            job["salary"] = dollars(job["salary"]) if job["salary"] else None
            job["description"] = " ".join(lines(description.get("1.0","end")))
            job["requirements"] = lines(requirements.get("1.0","end"))
            job["id"] = original["id"] if original else "job-" + uuid.uuid4().hex[:10]
            save_job(self.folder, job, original)
            self.home()
        self.button("Cancel", self.home)
        self.button("Save and analyze", save, primary=True)

    def detail(self, row):
        self.page(row["status"], row["company"], row["title"] + "  ·  " + row["id"])
        evidence = [f"{i}. {line}" for i, line in enumerate(row["bullets"], 1)]
        sections = ["Selected evidence\n" + "\n".join(evidence)]
        for name, items in local_review(row).items():
            sections.append(name.replace("_", " ").title() + "\n" + "\n".join(items))
        output = self.editor()
        output.tag_configure("section", foreground=TEAL, font=("Segoe UI", 11, "bold"), spacing1=8, spacing3=3)
        for section in sections:
            title, _, body = section.partition("\n")
            output.insert("end", title + "\n", "section")
            output.insert("end", body + "\n", ())
        output.configure(state="disabled")
        self.button("Back", self.home)
        if row["status"] != "applied":
            self.button("Edit", lambda: self.job({k:row[k] for k in ("id","company","location","salary","title","requirements","description")}))
        for cmd, (_, allowed, _) in ACTIONS.items():
            if row["status"] in allowed:
                self.button({"review":"Preview packet", "applied":"Mark applied", "skip":"Skip", "reopen":"Reopen"}[cmd],
                            lambda c=cmd: self.decision(row["id"], c), primary=cmd=="review")

    def decision(self, job, command):
        pending = prepare_decision(self.folder, command, job)
        phrase = ACTIONS[command][0] + " " + job
        hint = {"review":"Approval saves this local packet only.", "applied":"Confirm only if you already applied. This closes the ID permanently."}.get(command, "Only your local tracker changes.")
        self.page("Human review", hint, "Nothing is sent. Type " + phrase + " to confirm.")
        entry = self.tk.Entry(self.body, font=("Segoe UI", 12))
        entry.pack(side="bottom", fill="x", ipady=7)
        self.read_only(packet(pending[0]))
        def confirm():
            filename = confirm_decision(self.folder, command, job, pending, entry.get())
            self.home()
            if filename:
                self.dialog.showinfo("Packet saved locally", str(self.folder / filename))
        self.button("Cancel", self.home)
        self.button("Confirm", confirm, primary=True)


def main(argv):
    parser = argparse.ArgumentParser(description="Open Roz Studio desktop")
    default = (default_folder().parent / "RozDesktop" if os.name == "nt" and os.environ.get("LOCALAPPDATA")
               else Path.home() / ".roz-desktop")
    parser.add_argument("--workspace", type=Path, default=default)
    args = parser.parse_args(argv)
    import tkinter as tk
    root = tk.Tk()
    Desktop(root, args.workspace)
    root.mainloop()
    return 0
