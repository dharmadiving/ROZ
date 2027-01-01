# ROZ

**Community Agent 2.4.0 · Offline job screening and application preparation · MIT**

ROZ watches a folder of saved listings, ranks jobs against your preferences and selects relevant résumé bullets from evidence you supply. You review one posting at a time. Approval saves a text packet on your computer. **Only you can send an application.**

[Download ROZ from the public main branch](https://github.com/dharmadiving/ROZ/archive/refs/heads/main.zip) · [Agent guide](COMMUNITY.md) · [Release notes](CHANGELOG.md)

## Start with the desktop app

Already using Roz Personal on Windows? [Transfer your encrypted profile](TRANSFER.md) and review the draft before saving.

On Windows, extract the ZIP and open **Install-Roz-Shortcut.cmd**. Use **Roz Desktop** next time. You need Python 3.12 or newer with Tcl/Tk. To launch directly, open **Start-Roz.cmd** or run `python -ES run_roz.py desktop`.

[Follow the six guided steps](DESKTOP.md), approve your profile and select **Add listing**. No JSON editing is needed. A new desktop workspace starts empty and stays separate from the fictional examples.

## Review saved listings

Use [your saved CSV or JSON listings](COMMUNITY.md) with a local evidence profile. Open **Specialist review** on a job in the generated dashboard or Studio. Run `python -ES run_roz.py agent analyze` for a shortlist, then add a job ID for evidence, gaps and interview questions. Analysis cannot approve an application. See the [migration audit](MIGRATION.md).

## Roz Studio and Agent 2.0

After extracting the ZIP, open [Roz Studio](Roz-Command-Center.html) for a fictional report with evidence filters, an agenda and outcomes. Run `python -ES run_roz.py autonomy run` to try the ten specialist roles on the bundled examples. See the [specialist guide](AGENT.md) for checkpoints and workspace reports.

## Try the six fictional listings

Extract the ZIP and open [Roz-Community.html](Roz-Community.html) in your browser. Choose **Grove Transit** to see two supported requirements and one gap. Filter by **Held** to see why a perfect skill match can still fall below the salary floor. This example is read-only.

## Run the local agent

Use Python 3.12 or newer with SQLite. No package install, account, API key or hosted service is required. From the extracted folder, run

```sh
python -ES run_roz.py agent init
```

Open the printed **dashboard.html** path. The workspace starts with three ready roles, two held listings and one duplicate. To see the approval step, run

```sh
python -ES run_roz.py agent review harbor
```

Check the preview. Press Enter to cancel, or type `APPROVE harbor` to save that exact packet. Nothing goes to an employer. To keep screening changes while you work, run

```sh
python -ES run_roz.py agent watch
```

This terminal checks local files every 15 seconds. Refresh the dashboard after changes. Press Ctrl+C to stop. ROZ does not fetch job boards, sign in, attach documents or submit forms. The [agent guide](COMMUNITY.md) covers input formats, watch settings, approval expiry and application history.

Keep the workspace on a trusted device, outside Git and synced folders. Use fictional data first. Files are plaintext. Keep personal details, credentials and original documents out of the project and public issues. See [privacy and security](SECURITY.md).

## Other offline tools

- [Résumé studio](Roz-Offline.html) builds a draft and scores phrase overlap. Select **Try fictional example** to begin.
- [Practice forms](Roz-Local-Check.html) check two simulated layouts and a fictional attachment. The page never contacts an employer.
- [Questionnaire](QUESTIONNAIRE.md) and [writing worksheet](RESUME-ATS.md) are separate exercises. External chat services are outside ROZ.

[Watch the original practice tools demo](https://raw.githubusercontent.com/dharmadiving/ROZ/main/images/roz-demo.mp4) · [Captions](images/roz-demo-captions.srt)

The optional profile wizard remains synthetic-only and separate from the agent. Run the check first.

```sh
python -ES run_roz.py peer-readiness check --mode local-demo
```

Continue only with `synthetic_only` and `safe_to_enable` set to false.

```sh
python -ES run_roz.py peer-readiness serve --mode local-demo --invite-email peer@example.test
```

Open the printed 127.0.0.1 link once in a private window. Keep it private. Choose **Continue**, **Build from answers**, **Load sample** and **Build draft**. Review the simulated permissions. Close the window and press Ctrl+C in the terminal to remove the temporary profile.

## Verify a clean copy

Run `python -ES tools/release.py --test`. This checks the reviewed file list and offline dependencies, builds the archive twice and tests a clean extraction. Use `--build` to also create a local ZIP and SHA-256 file in `dist`. The GitHub source ZIP and the reproducible local bundle have different layouts and checksums.

[Report a bug with fictional steps](https://github.com/dharmadiving/ROZ/issues/new) · [Contributing](CONTRIBUTING.md) · [License](LICENSE)
