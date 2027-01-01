# Release notes

## 2.4.0 · 2027-01-01

- Added a Windows [Onboarding transfer](TRANSFER.md) for encrypted backups and initial HTML drafts. Unlock and review take place on the local computer.
- Added Windows shortcut and profile compatibility tests with fictional inputs.

## 2.3.0 · 2027-01-01

- Connected a six-step profile questionnaire, local job editor, specialist findings and interactive packet review in [Roz Desktop](DESKTOP.md).
- Added a Windows launcher and a separate desktop shortcut. The older personal app and example shortcuts are preserved.
- Added stale-edit and approval tests. The public installer contains no applicant data.

## 2.2.0 · 2027-01-01

- Added local specialist review for saved listings, numbered evidence references, interview prompts and manual follow-up checks.
- Added CSV input and checks for conflicting sources, changed approvals and malformed rows.
- Published the [migration audit](MIGRATION.md).

## 2.1.1 · 2027-01-01

- Updated Studio with sidebar navigation, a next-step checklist and the application pipeline. The example and workspace reports use the same renderer.
- Bundled two local DM Sans fonts under the [SIL Open Font License](OFL.txt). The release check verifies both embedded fonts.

## 2.1.0 · 2027-01-01

- Added Roz Studio, a read-only agenda with evidence filters, job cards and local decision counts. The searchable dashboard remains available.
- Added the ten deterministic Roz Agent 2.0 roles and a resumable fictional exercise. Each listing has its own requirement results.
- Added release checks for preview consistency, recovery and approval boundaries.

## 2.0.0 · 2026-12-31

- Added an offline Community Agent that screens, ranks and deduplicates saved listings once or on a timer. Every hold includes a reason.
- Added a searchable review dashboard and six fictional examples. See which requirements have matching evidence and which need attention.
- Added per-posting approval for a local text packet, a persistent decision history and self-reported application tracking. Changes to an approved listing or profile require another review when detected.
- Kept the original studio, two practice forms and synthetic wizard separate. There is no live application submission, email access, browser automation or account connection.
- Start with the [agent guide](COMMUNITY.md). No migration is required. Keep the new workspace outside the project.

## 1.0.0-rc.2 · 2026-12-29

The public repository name is ROZ. This candidate updates the name, package and screenshots. Includes the offline résumé studio, two simulated application layouts, a sample answer sheet, and an optional local profile wizard. The source and screenshots are included under the MIT license.

There is no mailbox access, employer integration, live submission, background agent, or persistent application tracker. Use the built-in fictional examples. Text matching cannot assess qualifications. Complex document formatting may be lost on import. Browser features vary, especially for DOCX extraction and printing. Use a plain text example if import fails.

This build was tested on Windows with Python 3.12 and Chromium-based Edge. Other environments remain unverified.
