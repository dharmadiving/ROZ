# Contributing to ROZ

Keep the public repository name exactly **ROZ**. Use version numbers on tags and release files only.

Use a separate branch and fictional fixtures. Keep the package offline. Leave out integrations, credentials, applicant documents, logs, session links, local paths and generated outputs. Never attach real screenshots to an issue.

For a general bug report, include the version, browser or Python version, platform, minimal fictional steps, expected result and actual result. For security concerns follow [SECURITY.md](SECURITY.md).

Run `python -ES tools/release.py --test` in the source tree. Exercise both browser layouts and clear the studio. Keep the release allowlist explicit. Review each file added to it. Build with `python -ES tools/release.py --build`. The ZIP and digest stay in dist. No command publishes them.
