# ROZ

**1.0.0-rc.2 · Offline-first résumé and application practice · MIT licensed**

Build a résumé draft, compare it with one fictional job post, and check a simulated application form—all with fictional data on your device. ROZ gives job seekers a low-stakes practice run and lets recruiters explore two local form layouts. The included demos do not contact employers or submit applications.

**[Download the verified ROZ release ZIP](https://github.com/dharmadiving/ROZ/releases/download/v1.0.0-rc.2/ROZ-1.0.0-rc.2.zip)** · [SHA-256 checksum](https://github.com/dharmadiving/ROZ/releases/download/v1.0.0-rc.2/ROZ-1.0.0-rc.2.sha256)

**[Download the captioned 30-second demo (MP4)](https://raw.githubusercontent.com/dharmadiving/ROZ/main/images/roz-demo.mp4)** · [Read the captions](images/roz-demo-captions.srt)

The clip includes a manually staged field mismatch. ROZ did not create it; the follow-up local test resets the fictional form and checks the sample field mapping and résumé attachment.

<div align="center">
<img src="images/studio.png" alt="ROZ offline résumé studio with a fictional résumé draft" width="49%">
<img src="images/form-check.png" alt="ROZ local application form with fictional sample data and five passing checks" width="49%">
</div>

## Two-minute demo

1. Extract the ZIP and open [Roz-Offline.html](Roz-Offline.html) in a desktop browser. Select **Try fictional example**. Use the sample already provided, or enter this fictional job description: “Security analyst with incident response and analysis experience.” Select **Build and score** and review the phrase match and résumé checks.
2. Open [Roz-Local-Check.html](Roz-Local-Check.html), choose **Ashby style** or **Greenhouse style**, then select **Run local test**. Review the five checks and the generated fictional résumé attachment. Nothing is submitted or saved.

Job seekers and recruiters: please try the fictional examples and tell us what felt clear, confusing, missing, or useful. [Open a GitHub issue](https://github.com/dharmadiving/ROZ/issues/new) with the page, what you expected, what happened, and simple steps to reproduce it. Use fictional data only; do not post résumés, contact details, or other personal information.

## Optional Python demo

The optional profile wizard needs Python 3.12 or newer. No package installation is required. Open a terminal in the extracted folder and run:

```sh
python -ES run_roz.py peer-readiness check --mode local-demo
```

Continue only with `synthetic_only` and `safe_to_enable` set to false. Then run:

```sh
python -ES run_roz.py peer-readiness serve --mode local-demo --invite-email peer@example.test
```

Open the printed 127.0.0.1 login link once in a private window. Keep the link private. Choose **Continue**, expand **Build from answers**, select **Load sample**, then **Build draft**. Review preferences, choose simulated permissions, and confirm. Close the window and press Ctrl+C in the terminal to remove the temporary profile.

If the link expires, restart the command. If Python is unavailable, both HTML demos still work. See the [questionnaire](QUESTIONNAIRE.md) for the sample format and [review worksheet](RESUME-ATS.md) for an optional writing exercise. External chat services are outside the demo.

## Verify the download

The release ZIP's SHA-256 is `5846031dcd37aa2a1a11bd456a519dd8be3389e8c913d1519155496a51560948`. Compare it with the separately downloaded [published checksum](https://github.com/dharmadiving/ROZ/releases/download/v1.0.0-rc.2/ROZ-1.0.0-rc.2.sha256). In PowerShell use `Get-FileHash .\ROZ-1.0.0-rc.2.zip -Algorithm SHA256`. On Linux use `sha256sum`; on macOS use `shasum -a 256`.

From the extracted directory, run `python -ES tools/release.py --test`. This checks the included manifest, rebuilds the archive twice, and tests a fresh extraction. The manifest checks contents, not publisher identity.

[Security and reporting](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Release notes](CHANGELOG.md) · [License](LICENSE)
