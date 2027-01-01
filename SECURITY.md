# Security and privacy

## Desktop

The desktop uses local plaintext files and the same per-job approval checks as the CLI. Keep both the application and its workspace on a trusted device. Use only a trusted extracted copy for a shortcut. The desktop regenerates reports on refresh and can import an explicitly selected encrypted backup on Windows after local unlock and review. Review the destination before saving.

## Community Agent

The agent reads saved listings from a local workspace. It has no remote provider, telemetry, browser control, credentials, submission transport or scheduled service. Use a dedicated, trusted folder for each person. Keep it outside source control, cloud sync, shared drives and backups you do not control. Check the folder printed at setup. Do not open a workspace supplied by someone else.

Inputs, generated dashboards, approved packets and the SQLite tracker are plaintext. The dashboard contains evidence and job details. The tracker stores IDs, fingerprints, timestamps and decisions. Keep them out of repositories, screenshots, public tickets and chat. The agent can replace its own output files. Do not edit those files or use their names for other documents. Local access, filesystem permissions and device protection remain your responsibility.

Inspect the exact role and all evidence before approval. Listings can be inaccurate or misleading. A local approval is permission to prepare a packet only. A changed profile or job requires renewed review once detected. Reopening a job does not recall older packets. An applied status records your own declaration. No employer receipt is fetched. The tracker is a convenience for a trusted single user, not an identity or tamper-proof audit system.

## Practice tools

The separate wizard and form exercises are single-user simulations. Only use fictional answers on a trusted, single-user computer. Never enter credentials, contact details, real resumes or sensitive data. Free text cannot reliably be classified. Use a private browser window without extensions or autofill.

The local server accepts IPv4 loopback only. Do not expose it through a tunnel, proxy, container port mapping or shared host. Local HTTP has no TLS. Other local processes, extensions and services on the same host may see session information. Cookies are not isolated by port. Avoid running other local web services during the demo. The temporary folder contains plaintext synthetic data. An abrupt exit may leave it behind. Browser history and terminal scrollback may retain a link.

The invitation is single-use and expires. The server checks the request host, form origin, session, anti-forgery token and confirmation version. The wizard has no production mode, remote provider or live submission. The studio can read a file you choose and save text or print a PDF. Saved copies persist after clearing the page. Use only trusted fictional files and a local destination. The demo does not defend against a compromised machine or resource exhaustion.

## Report a concern privately

Use the Security tab of the official ROZ repository and choose **Report a vulnerability** when available. If no private channel is available, withhold the details and request a private reporting channel without describing the issue. Do not open a public issue with security details.

Include the version, operating system, browser, impact, and the smallest fictional steps that reproduce the problem. Omit documents, login links, credentials, private paths and screenshots of personal data. Stop using the affected tool until reviewed.

## Maintainer checklist

Enable private vulnerability reporting before distribution. Confirm receipt privately, reproduce with synthetic inputs, and coordinate a fix before public disclosure. Rebuild the archive, check its digest and publish corrected versions only after review.

Use a patched browser and a maintained Python interpreter for the agent and wizard. The release includes no external runtime packages or hosted workflows.
