# Roz Desktop

## Start on Windows

1. Extract the entire ZIP. Keep the extracted folder in a stable location.
2. Use Python 3.12 or later with Tcl/Tk and SQLite. The Windows installer offers Tcl/Tk as a component.
3. Double-click **Install-Roz-Shortcut.cmd** once. It creates **Roz Desktop** and opens the app. Keep the extracted folder in place. If shortcuts are blocked, double-click **Start-Roz.cmd** each time.

The new shortcut points to the launcher in this copy of ROZ. It leaves the older **Roz Studio** shortcut and its data alone. To upgrade, keep the same application path or rename your old Roz Desktop shortcut before installing a new one. The installer does not install Python or request administrator rights.

On other systems run `python -ES run_roz.py desktop` from the extracted folder with Python, SQLite, Tk and a graphical display. A missing Tk module requires a Python installation with Tk support.

## First session

1. Enter target titles, one per line.
2. Enter locations, including Remote if appropriate.
3. Set the minimum annual pay in whole dollars.
4. Enter skills, one per line, using terms from the listings.
5. Paste verified résumé evidence, one bullet per line. Keep out personal identifiers and contact information.
6. Review the profile and destination. **Back** lets you revise answers. **Approve profile** saves the profile and opens an empty job list. Closing before approval discards the draft.

Use **Add listing** to enter the employer, title, location, pay, summary and requirements. **Save and analyze** refreshes the dashboard. Choose a job and select **View findings** to see ten local checks. Correct a held listing with **Edit** when you have verified the source. A missing salary keeps the job on hold.

For a ready job, select **Preview packet**, read the exact text, type the phrase shown and choose **Confirm**. This saves one local packet. Approval of your profile alone never authorizes a packet. Only **Mark applied** records an application you already sent yourself. It closes the ID permanently.

## Returning to work

Open **Roz Desktop** again to load your saved profile and tracker. **Edit profile** starts with your current answers. Revisions can expire earlier approvals. **Refresh** checks for changes and regenerates both HTML reports. On Windows, **Open Studio** opens the refreshed overview in your browser. **Workspace** shows the folder path.

By default Windows uses `%LOCALAPPDATA%\ROZ\RozDesktop`. Other systems use `~/.roz-desktop`. Use one local folder per person and keep it outside Git and cloud sync. Files are plaintext. The desktop does not read conversations, recover the previous encrypted HTML app, or import another person's profile. Copy only the relevant evidence yourself.

To use an existing trusted ROZ Community workspace, launch `python -ES run_roz.py desktop --workspace "path-to-your-folder"`. This regenerates reports and reconciles decisions in that folder. For a CSV workspace, update the CSV externally and refresh. The desktop refuses to replace CSV input. The separate [practice wizard](README.md) remains fictional.
