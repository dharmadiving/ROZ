# Using the Community Agent

ROZ is a local, rule-based assistant for saved postings. It does not use a language model or scrape websites. It screens the information you supply and shows its reasons. Check the original listing before making a decision.

## Set up a workspace

Run `python -ES run_roz.py agent init` from the project directory. The command creates a new folder containing fictional starter files, a SQLite tracker and an interactive HTML dashboard. It refuses to overwrite an existing folder.

Windows uses `%LOCALAPPDATA%\ROZ\Community` by default. Other systems use a hidden `.roz-community` directory in your home folder. To choose a different local directory, add `--workspace "path-to-new-folder"` at the end of **every** command, including review and history. Use one unsynced folder per person. Keep all workspaces outside projects and version control. The program rejects source directories, Git worktrees and linked input files. It cannot detect every sync service.

Try the example in its own workspace. For a new search, create another workspace and replace the fictional inputs before making any decisions. The sample dashboard in the source folder never changes. Open the generated `dashboard.html` in the workspace.

## Use saved listings

Replace the starter profile and listings with your own local inputs. ROZ cannot read your conversations or questionnaire automatically. Keep one person per folder. Use either jobs.json or jobs.csv alongside profile.json. Move the starter jobs.json aside before using CSV. ROZ never combines the two files.

Save a UTF-8 CSV with this exact header. Quote fields containing commas. Separate requirements with a vertical bar. Leave unknown salary empty. Use a stable unique ID and one line per posting. Both formats support up to 500 jobs and 2 MiB.

```csv
id,company,title,location,salary,description,requirements
example,Sample Workshop,Data Analyst,Remote,90000,"Build reports, verify totals",SQL|Statistics
```

Run `python -ES run_roz.py agent scan` and open the printed dashboard. Choose **Specialist review**. For terminal review use `python -ES run_roz.py agent analyze example` with your posting ID. Use `agent studio` to refresh the separate Studio snapshot. Analysis reconciles changed decisions and can expire old approvals. Use `agent review example` or the [desktop preview](DESKTOP.md) and the exact interactive confirmation to authorize one new local packet.

## Edit the profile and JSON listings

Save as UTF-8 JSON. Use distinct, single-line phrases. Keep sensitive records, contact details, documents, passwords and employer credentials out of both files. A job description is treated as plain text. Check the facts independently.

**profile.json** holds your criteria and evidence. The evidence lines should already be accurate, complete résumé bullets. ROZ never writes new claims.

```json
{
  "roles": ["Data Analyst"],
  "locations": ["Remote"],
  "minimum_salary": 70000,
  "skills": ["SQL", "Statistics"],
  "evidence": ["Used SQL to reconcile inventory reports."]
}
```

When using JSON, **jobs.json** is the full current list of saved postings. Keep a stable unique ID for each job. Enter the requirements as skill labels, using the same terminology as the skills in your profile.

```json
[
  {
    "id": "inventory-1",
    "company": "Example Supply",
    "title": "Data Analyst",
    "location": "Remote",
    "salary": 92000,
    "description": "Check weekly counts and explain changes.",
    "requirements": ["SQL", "Statistics"]
  }
]
```

Here SQL is supported. Statistics is listed as a skill but has no matching evidence. ROZ shows a 50% match and flags the gap. Phrase matching cannot detect negation, assess proficiency or verify a claim.

| Field | Limits |
| --- | --- |
| Profile | Up to 128 KiB. Include all five fields. |
| Roles and locations | 1–20 phrases each. A whole phrase must occur in the corresponding listing field. Check restrictions such as “no remote work” manually. |
| Skills and requirements | 1–100 skills and 1–40 required labels per posting. Each phrase can have up to 100 characters. |
| Evidence | 1–40 distinct lines of up to 400 characters each. |
| Listings | Up to 500 jobs and 2 MiB. Include all seven fields. An empty list is allowed. |
| Job ID | 1–40 lowercase letters, digits or hyphens, starting with a letter. Avoid personal identifiers. |
| Company, title, location | Up to 160 characters each. Description up to 4,000 characters. |
| Salary | Use whole annual US dollars, up to 10 million. Minimum can be zero. Listing pay must be positive or `null` if unknown. |

## Screen and monitor

```sh
python -ES run_roz.py agent scan
python -ES run_roz.py agent watch --interval 15
```

Scan once or leave watch running in its own terminal. The interval can be 2–3,600 seconds. Watch does not install a service or run after the process exits. On invalid input the last good snapshot stays in place. Correct the file and scan again. Refresh the browser to see updates.

- **Ready** means title, location and minimum pay passed, with at least one supported requirement. The match percentage counts requirements present in both the skills list and evidence, ignoring case. Rows rank by coverage, then pay, then ID. Gaps still need review.
- **Held** means a preference failed, pay is unknown or no requirement has evidence. The dashboard explains why. Correct the input only if the source justifies it.
- **Duplicate** means the normalized company, title and location repeat. The first occurrence wins. Verify separate openings manually. Two different postings with the same ID invalidate the input. Previously recorded applications also block matching IDs and reposts.

Select a row with the mouse or keyboard. Search by company, title, location or ID. Use the arrow keys within the list. The score estimates textual overlap only.

## Make a decision

Run these commands individually. Substitute your posting ID for `harbor`. Each CLI decision requires a terminal and the exact phrase shown. There is no unattended approval flag.

| Command after `python -ES run_roz.py agent` | Effect |
| --- | --- |
| `review harbor` | Preview one ready posting and its evidence. Press Enter to cancel or type `APPROVE harbor` to create a local text packet. |
| `packet harbor` | Rebuild the packet while approval is still valid. |
| `skip harbor` | Set aside a ready or held job. |
| `reopen harbor` | Undo a skip or withdraw approval. |
| `applied harbor` | After submitting yourself, attest that you applied. This permanently closes the approved ID in this workspace. |
| `history` | See UTC times, IDs and decisions, including expirations. |

The packet is a working document with the job summary, selected bullets, gaps and checks. **Do not send it as a résumé.** Review the original posting, every answer and the final document. You alone decide whether to submit on the employer site. Keep your own receipt. ROZ cannot verify submission.

ROZ rechecks the posting, profile and tracker after the preview. Changed or removed listings and profile edits expire earlier approvals or skips when detected. Stored applications remain in the tracker. Previously saved packets are historical copies and stay on disk. Delete stale copies yourself. The dashboard, inputs, tracker and packets are local plaintext. Keep the workspace private and remove it when no longer needed.
