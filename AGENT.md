# Roz Agent 2.0 and Studio

## Local specialist review

Use `python -ES run_roz.py agent analyze` for all saved listings or append an ID for the ten checks on one posting. A fresh example workspace includes `grove`. Try `python -ES run_roz.py agent analyze grove`. The same checks appear in the generated dashboard and Studio. Evidence numbers refer to the selected bullets for that job. History comes from the workspace tracker. Employer information comes only from the saved listing. Follow-up prompts never send messages.

The separate autonomy commands below always use fictional inputs.

Open [the fictional Studio preview](Roz-Command-Center.html) directly. The Windows launcher now opens [Roz Desktop](DESKTOP.md). Filter for required gaps and expand a job to see supporting evidence. The score is the percentage of supplied requirements with evidence. A strong match can still be held for other reasons.

## Run the fictional exercise

```sh
python -ES run_roz.py autonomy plan
python -ES run_roz.py autonomy specialists
python -ES run_roz.py autonomy run
```

The first command shows blocked actions. The second lists the roles. The third uses the six bundled jobs and a fictional prior application to demonstrate duplicate and follow-up review. Screening checks title, location, salary and evidence. The specialist report is a separate literal comparison. It never changes a screening decision.

Discovery flags missing details. Qualification lists matches and gaps per job. Résumé tailoring and document checks summarize evidence across the batch. Application history flags possible repeats. Employer research lists supplied facts and unknowns. Interview preparation suggests topics. Follow-up flags submitted records without contact. The audit records the exercise boundaries. The orchestrator returns a packet for human review.

The supplementary priority review uses keyword coverage (70 points), freshness (15) and annual pay (15). Ages in the example are fictional. Missing age or pay leaves the score unset. This heuristic never changes the dashboard ranking or authorizes an application.

These roles use deterministic rules. There is no model service or external action. The specialist API requires explicitly synthetic examples. A mode flag cannot detect personal information. Use only fictional values.

To practice recovery, supply a new unsynced directory outside Git with `--data-root` and add `--max-steps 1` to the run command. Repeat with the same directory and omit the step limit. Only progress is saved. The supervisor recomputes results from the bundled inputs. Without a directory, the temporary checkpoint is removed on exit.

## Generate a Studio snapshot

After [initializing a workspace](COMMUNITY.md), run `python -ES run_roz.py agent studio`. For a custom workspace add the same `--workspace` path used at initialization. The scan reconciles changed inputs and can expire old approvals. It writes Roz-Studio.html in that workspace. Reserve this filename for the report. Regenerate it after changes. Keep it private and outside source control.

Studio summarizes current decisions by location. The agenda lists ready jobs for review on the report date. The report cannot approve or send anything. Use the existing review command to approve one exact local packet.
