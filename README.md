# ROZ

**1.0.0-rc.2 · Offline practice · MIT licensed**

Try writing a résumé, compare it with a fictional job description, and see what happens when a form fills in the wrong field. ROZ runs on your computer without an account, subscription or API key. Use fictional data throughout.

## Two-minute demo

Extract the entire ZIP into a new folder. Open the HTML files from disk in a current desktop browser with JavaScript enabled. GitHub's file preview only shows the source.

1. Open [Roz-Offline.html](Roz-Offline.html) and select **Try fictional example**. Confirm the reset. Find Sample Peer in the editable draft.
2. Enter “Security analyst with incident response and analysis experience” in the job description. Select **Build and score**. Compare the highlighted terms with the draft. The match measures text overlap. It cannot predict a hiring decision.
3. Select **Clear session**. Saved files and printouts remain on your device.

![The offline studio populated with a fictional résumé](images/studio.png)

4. Open [Roz-Local-Check.html](Roz-Local-Check.html). Select **Ashby style**, then **Run local test**. Repeat with **Greenhouse style**. Each layout should show **5 of 5 checks passed**. The attachment is generated locally. Neither layout contacts an employer.

![A simulated form with five successful checks](images/form-check.png)

## Quick start

The optional profile wizard needs a patched Python 3.12 or newer. No package installation is required. Open a terminal in the extracted folder. Use python3 if needed.

```sh
python -ES run_roz.py peer-readiness check --mode local-demo
```

Continue only with `synthetic_only` and `safe_to_enable` set to false. Then run

```sh
python -ES run_roz.py peer-readiness serve --mode local-demo --invite-email peer@example.test
```

Open the printed 127.0.0.1 login link once in a private window. Keep the link private. Choose **Continue**, expand **Build from answers**, select **Load sample**, then **Build draft**. Review preferences, choose simulated permissions and confirm. Close the window and press Ctrl+C in the terminal to remove the temporary profile.

If the link has expired, restart the command. If Python is unavailable, both HTML demos still work. See the [questionnaire](QUESTIONNAIRE.md) for the sample format and [review worksheet](RESUME-ATS.md) for an optional writing exercise. External chat services are outside the demo.

## Verify the download

Compare the ZIP's SHA-256 with a separately trusted release digest. In PowerShell use `Get-FileHash .\ROZ-1.0.0-rc.2.zip -Algorithm SHA256`. On Linux use `sha256sum`. On macOS use `shasum -a 256`.

From the extracted directory, run `python -ES tools/release.py --test`. This checks the included manifest, rebuilds the archive twice and tests a fresh extraction. The manifest checks contents, not publisher identity.

[Security and reporting](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Release notes](CHANGELOG.md) · [License](LICENSE)
